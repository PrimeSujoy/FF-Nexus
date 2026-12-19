# Source Code Analysis Report (`GUILD-GLORY-SRC.zip`)

> **Scope & Preservation**: Analysis of the unmodified archive `D:/New folder/GUILD-GLORY-SRC.zip`. All credentials, passwords, tokens, and personal device identifiers discovered in the source archive have been redacted.

---

## 1. Executive Summary

Despite the archive filename (`GUILD-GLORY-SRC.zip`), **no guild management, guild lookup, or guild glory calculation code exists in the source repository**. Through complete inspection, the repository is actually a **Python `asyncio` headless Garena Free Fire (`com.dts.freefireth`) Battle Royale squad automation bot** ("TEAM RBC — Squad Bot") paired with an incomplete `aiohttp` monitoring web backend ("TAZHINI Bot Dashboard").

Its indirect relationship to guild progression comes from running **4 accounts simultaneously in a Battle Royale squad**, assuming those accounts belong to the same in-game guild so match completions passively generate guild activity/glory on the game server.

---

## 2. Directory Structure

```text
GUILD-GLORY-SRC/
├── app.py                   # 2,408 lines — Newer modified bot entrypoint (SquadMatchSync, purge, circular walk)
├── main.py                  # 2,483 lines — Earlier bot entrypoint (multi-region rotation, state-machine movement)
├── dashboard_server.py      #   727 lines — Global BotState + aiohttp REST API & HTML host (port 20333)
├── message_ids.py           # 1,885 lines — Dict mapping 1,883 UDP/RUDP command IDs (0..3586) to names
├── thunderFF_pb2.py         #    53 lines — Compiled protobuf descriptors (MajorLoginReq/Res, GetLoginDataRes, StartMatch)
├── RbcFF_pb2.py             #    53 lines — Byte-for-byte identical copy of thunderFF_pb2.py
├── RbcTeam_pb2.py           #    53 lines — Byte-for-byte identical copy of thunderFF_pb2.py
├── StartMatch_pb2.py        #    45 lines — Compiled protobuf descriptor for StartUDPMatch (unused)
├── accounts.json            #   470 bytes — 4 plaintext guest UID + password entries [REDACTED]
├── devices.json             # 2,941 bytes — 7 persisted spoofed Android device profiles keyed by UID [REDACTED]
├── requirements.txt         #    81 bytes — 7 third-party Python packages
└── __pycache__/             # Precompiled .pyc files (Python 3.13 & 3.14), including orphaned CguFF_pb2 / CguTeam_pb2
```

### Missing / Orphaned Artifacts Verified
- `templates/index.html` — Referenced by `dashboard_server.py:15` (`TEMPLATE_PATH`), **missing from archive**. Requests to `/` receive `FALLBACK_INDEX_HTML`.
- `CguFF_pb2.py` — Referenced by `start_game_battle_royale()` in both `app.py:881` and `main.py:832`, **missing from archive** (only `CguFF_pb2.cpython-314.pyc` exists in `__pycache__/`, whose embedded descriptor strings match `thunderFF.proto`).

---

## 3. Programming Languages & Dependencies

- **Language**: Python 3.11+ (`asyncio` single-process event loop; bytecode cache indicates development on Python 3.13 / 3.14).
- **Dependencies (`requirements.txt`)**:
  - `httpx` — Async HTTP client (`verify=False`) for auth, version check, and social/ping endpoints.
  - `google-play-scraper` — Scrapes Google Play (`com.dts.freefireth`, `lang='hi'`, `country='id'`) for the current APK version.
  - `pycryptodome` — `AES.MODE_CBC` encryption with PKCS7 padding (`Crypto.Cipher.AES`, `Crypto.Util.Padding.pad`).
  - `protobuf` (compiled descriptors claim Protobuf Python `7.35.1`) — Deserializes `MajorLoginRes` and `GetLoginDataRes`.
  - `protobuf-decoder` — Generic schemaless wire-format parser (`Parser().parse(...)`) for match-found, team-invite, and social packets.
  - `requests` — Blocking HTTP client used inside `asyncio.to_thread` in `process_account_token()` only.
  - `aiohttp` — Embedded async HTTP server (`web.Application`) on `0.0.0.0:20333`.

> **Dependency Risk**: `requirements.txt` contains **zero version pins**, making builds non-reproducible and exposed to breaking API changes (e.g., protobuf 7.x vs 4.x/5.x runtime validation).

---

## 4. Architecture & Execution Lifecycle

```mermaid
flowchart TD
    Entry["app.py / main.py: main()"] --> Dash["start_web_dashboard(0.0.0.0:20333)"]
    Entry --> Load["load_accounts() from accounts.json"]
    Load --> GuestLoop["account_loop_guest(uid, pwd)"]
    Load --> TokenLoop["account_loop_token(token)"]

    GuestLoop --> Auth["version_config() -> get_access_token() -> MajorLogin -> GetLoginData"]
    TokenLoop --> AuthT["version_config() -> token/inspect -> MajorLogin -> GetLoginData"]

    Auth --> Cache["token_cache.json (TTL 4500s)"]
    Auth --> Worker["run_account_worker()"]
    AuthT --> Worker

    Worker --> InfoTCP["informational() TCP ChaT (9219/9214/9215)"]
    Worker --> ExpLoop["exp_refresher() every ~30s -> GetLoginData"]
    Worker --> FuncTCP["functional_battle_royale() TCP OnLine (7119/7114/7115)"]

    FuncTCP --> TeamState["_team_state (leader + 3 members)"]
    TeamState -->|0515 / 0519| SquadMatch["Match Found (0300, >=300B)"]
    SquadMatch --> UDP["play_game() UDP Socket (TEA-CBC + CRC7 + RUDP)"]
    UDP --> Move["movement_worker (cmd=2001)"]
    UDP --> AFK["anti_afk_worker (cmd=104/105)"]
    UDP --> KA["keepalive_ping (cmd=3)"]
    UDP -->|cmd=103/107 or idle| Refresh["refresh_account_profile()"]
```

### Verified Execution Flow
1. `main()` starts the `aiohttp` dashboard (`WEB_PORT = 20333`), binds `on_account_added` and `on_refresh_account` callbacks on the global `bot_state` singleton, loads `accounts.json`, and spawns one `asyncio.Task` per account (`account_loop_guest` or `account_loop_token`).
2. `process_account_uid_pass` checks `token_cache.json`. On miss, it scrapes Play Store version, queries `https://version.ggwhitehawk.com/live/ver.php`, posts guest credentials to `https://100067.connect.garena.com/oauth/guest/token/grant`, constructs a spoofed device protobuf (`build_majorlogin_payload`), AES-CBC encrypts it, posts to `<server_url>/MajorLogin`, and posts to `<url>/GetLoginData`.
3. `run_account_worker` spawns:
   - `informational()`: Persistent TCP connection to `informational_addrs` (`ChaT` header + 2-byte keepalives).
   - `exp_refresher()`: Polls `/GetLoginData` every ~30s to update `bot_state` level/EXP/likes.
   - `ping_worker()`: Optional HTTP `/Ping` (enabled in `main.py`, disabled in `app.py`).
   - `functional_battle_royale()`: Persistent TCP connection to `functional_addrs` (`OnLine` header) managing squad formation, matchmaking, and UDP match execution.

---

## 5. Module-by-Module Technical Analysis

### A. Authentication & Session Management (Verified)
- **Guest Grant**: Hardcoded OAuth `client_id="100067"` and `client_secret` posted with `uid` + `password`.
- **Token Inspect**: Calls `oauth/token/inspect?token=...` via blocking `requests.get` inside `asyncio.to_thread`.
- **Device Spoofing**: `get_device_for_account()` generates random brand/model/GPU/OS/screen/memory/CPU/IP fingerprints (`Samsung`, `Xiaomi`, `Realme`, `OnePlus`, `OPPO`) and persists them in `devices.json`.
- **Session Payload**: `build_majorlogin_payload()` hardcodes APK paths, hashes, graphics API strings, and static AES-CBC key/IV (`AES_KEY`, `AES_IV`) to obtain per-session `aes_ak`, `iv_i`, and JWT `token`.

### B. Network & Serialization Architecture (Verified)
- **HTTP**: `httpx.AsyncClient(verify=False, timeout=10.0)` with spoofed `UnityPlayer/2018.4.12f1` / `ReleaseVersion: OB55` headers.
- **TCP Gateways**: Custom binary framing with region prefixes (`7119`/`7114`/`7115` for `OnLine`, `9219`/`9214`/`9215` for `ChaT`, `0219`/`0214`/`0215` keepalive, `0515`/`0519` squad control, `0600` social/friend packets, `0300` matchmaking). Payloads are AES-CBC encrypted with session `aes_ak`/`iv_i`.
- **UDP Match Protocol**:
  - Uses **16-round TEA-CBC** (`_DELTA = 0x9E3779B9`) with OICQ-style zero-padding (`build_padded` / `oicq_unpad`), **CRC7** (`CRC7_TABLE`) header checksum at byte `1`, and dynamic header field permutation derived from `match_code` (`_FIELD_SIZES` / `_FIELD_NAMES`).
  - Manual varint/zigzag encoders (`has_ssan_zig`, `uleb_encode`, `zigzag_encode_signed`) and duplicate manual protobuf builders (`build_proto` and `create_proto`).

### C. Squad Management Architecture (Verified)
```mermaid
sequenceDiagram
    participant L as Leader Peer (1st in _team_state.peers)
    participant GW as TCP Gateway (0515/0519)
    participant M as Member Peers (2..4)

    L->>GW: create_team (cmd=1, 0515)
    loop Every 2-3s
        L->>GW: team_fresh heartbeat (cmd=72, 0515)
    end
    loop Until 4/4 members joined
        L->>GW: invite_player_in_team (cmd=2, 0515)
        GW-->>M: 05... invite packet
        M->>GW: accept_team_invite (cmd=4, 0515)
    end
    par Leader & Members every 5s
        L->>GW: ready_for_game (0519) + start_match_team (0515)
        M->>GW: ready_for_game (0519) + start_match_team (0515)
    end
    GW-->>L: 0300 Match Found (>=300B)
    GW-->>M: 0300 Match Found (>=300B)
```
- **Leader Election**: First peer to enter `_team_state["peers"]` becomes `leader_uid`.
- **Invite Parsing**: `_handle_team_invite()` scans 10 byte offsets (`[10, 8, 6, ...]`) with both `protobuf_decoder` and `_decode_proto_manual`, then guesses `group_id` as any string of length 20–40 and `inviter` as any 6–15 digit integer != self.
- **Squad Match Sync (`app.py` only)**: Adds `SquadMatchSync` so bots wait on `all_dead_event` (`timeout=360s`) until all 4 bots report death/end (`cmd=103`/`107`) or timeout.

### D. Guild Management & Match Mechanics
- **Verified**: **Zero** guild lookup, guild API, guild glory tracking, or clan storage exists anywhere in Python files. Only `3058: 'RUDP_SYNC_CLANWARACE_MATCHEND_INFO'` appears in `message_ids.py`.
- **Assumed (Not Verified in Runtime)**: The protocol packet hex blobs (`BR_HEX`, `create_team`, `accept_team_invite`, `build_movement_packet_2001` tails) are captured binary templates from a specific Free Fire client build (`1.130.x`–`1.132.x` / `OB55`); whether Garena's live servers currently accept these exact templates cannot be verified without connecting to live servers (which is out of scope / unauthorized).

### E. Storage, Concurrency & Error Handling
- **Storage**: Plaintext JSON files (`accounts.json`, `devices.json`, `token_cache.json`) with relative paths (`os.getcwd()`).
- **Concurrency**: Single `asyncio` event loop; blocking `play_scraper` and `requests.get` pushed to executor/thread; file I/O (`json.load`/`json.dump`) runs synchronously on the event loop without locks.
- **Error Handling**: Broad `except Exception: pass` blocks swallow errors silently in protobuf parsing, profile refresh, packet sending, and socket cleanup.

---

## 6. Critical Bugs, Security Concerns & Technical Limitations

### Security Concerns
1. **Plaintext Secrets**: `accounts.json` stores guest `uid` and `password` in plaintext; `token_cache.json` stores live JWTs and AES keys in plaintext.
2. **Hardcoded Secrets & Spoofing**: Static Garena `client_secret`, static `AES_KEY`/`AES_IV`, and random device fingerprint generation (`devices.json`).
3. **Unauthenticated Dashboard**: `0.0.0.0:20333` has no login, CSRF protection, rate limiting, or CORS policy—any LAN/host client can read account state or delete accounts.
4. **Disabled TLS Verification**: `httpx.AsyncClient(verify=False)` disables certificate validation globally.
5. **No Hidden Malware Found**: Static AST and regex audit confirmed no `eval`/`exec`/`subprocess`/`os.system` or third-party exfiltration webhooks; all outbound URLs target Garena/Play Store/`ggwhitehawk.com` endpoints.

### Broken / Incomplete Functionality
1. **Missing UI & Protobuf Source**: `templates/index.html` and `CguFF_pb2.py` are missing. `start_game_battle_royale()` references undefined `CguFF_pb2`.
2. **Destructive File Purge (`app.py:131-146, 1776`)**: `purge_extra_accounts_from_file()` compares in-game `account_id` values in `_team_state["members"]` against `accounts.json` `uid` fields—which differ for guest accounts and do not exist for token accounts—risking total deletion of `accounts.json`.
3. **Broken Dashboard Controls**: `on_pause_toggle`, `on_account_deleted`, and `on_restart_account` callbacks are never registered by `app.py`/`main.py`; `bot_state.register_writer()` and `bot_state.increment_match_started()` are never called; `register_account()` omits `token` and `auth_uid`.
4. **Token Cache Expiry Loop (`app.py:1858-1862`)**: Unlike `main.py`, `app.py` reuses expired JWT credentials indefinitely when `cache_get()` returns `None` after 4500s.
5. **SquadSync Race Condition (`app.py:1977`)**: All 4 bots call `squad_sync.reset_match()`, allowing a slower bot to wipe `dead_squad_uids` after an earlier bot already died.
6. **Raw TCP Stream Reads (`reader.read(8192)`)**: No length-prefix packet framing; fragmented or coalesced packets break `hex_data.startswith(...)` / `pl >= 300`.
7. **Concurrent File Write Races**: `cache_set` and `get_device_for_account` perform unlocked read-modify-write on shared JSON files.
8. **Dead/Broken Logic**: `search_attempts` is never incremented (`main.py:1910`); `MovementTracker` in `app.py` performs an unbounded random walk ignoring `radius`; `main.py:2200` reads `bot_state.accounts[acc_id].get('exp')` instead of `'current_exp'`; `decode_protobuf_dict_safe(inner)` passes `bytes` instead of hex string.

### Compatibility Concerns
- Hardcoded client versions (`1.132.6`, `1.132.8`, `1.132.9`, `1.130.22`, `2019121229`, `OB55`) and static APK paths/hashes break whenever Free Fire releases a new OB patch.
- `app.py` locks `REGION_ROTATION_LIST = ["ID"]` and hardcodes `"IDC3"`/`"ID"` in squad/BR packets.

---

## 7. Reusable Components vs Replacement Plan

| Original Component | Reusable in FF Nexus? | Adaptation Strategy |
| :--- | :--- | :--- |
| `EXP_TABLE` & `calculate_level_progress()` (`dashboard_server.py:17-55`) | **Yes (Concept & Table)** | Migrate into `backend/players/progression.py` with unit tests (note: mark exact thresholds as derived from legacy source, configurable per dataset). |
| `BotState` lifecycle tracking concepts (`dashboard_server.py`) | **Design Pattern Only** | Replace in-memory dict with PostgreSQL/SQLite persistence + Redis/async event bus + RBAC. |
| `message_ids.py` | **Reference Only** | Preserve as protocol reference documentation; do not connect to unauthorized live game servers. |
| Auth/Device spoofing/UDP packet emitters (`app.py`, `main.py`) | **Do Not Reuse for Live Automation** | Replace with clean, isolated local simulation engines (`likes`, `guilds`, `squads`, `simulator`) and a pluggable `providers` interface. |

---

## 8. Implementation Roadmap for FF Nexus

1. **Phase 1**: Complete Free Fire Regional Server Research (`docs/REGIONAL_SERVER_RESEARCH.md`).
2. **Phase 2**: Design modular architecture, SQLAlchemy database schema, and API contracts (`docs/ARCHITECTURE.md`, `docs/DATABASE_SCHEMA.md`, `docs/IMPLEMENTATION_PLAN.md`).
3. **Phase 3**: Implement FastAPI core, encrypted credential vault (Fernet/AES-GCM), JWT/RBAC admin auth, audit logging, and rate limiting.
4. **Phase 4**: Implement Player UID Lookup, Provider abstraction, and Profile Likes Analytics + Isolated Guest Likes Simulator.
5. **Phase 5**: Implement Guild Glory / Activity / Level / Guild Wars analytics and 4-Player Squad Match Simulation Engine (`IDLE` → `REWARDS_CALCULATED` → `IDLE`).
6. **Phase 6**: Build 12-page Next.js + TypeScript + Tailwind + Framer Motion + Recharts dark gaming dashboard.
7. **Phase 7**: Build Python Telegram Bot with inline keyboards, RBAC, and backend API integration.
8. **Phase 8 & 9**: Execute automated unit, integration, security, and local performance tests; finalize Docker Compose, Windows/Linux setup scripts, and all docs.
