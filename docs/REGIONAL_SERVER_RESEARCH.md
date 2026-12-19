# Free Fire Regional Server & Guild Mechanics Research

> **Research Policy**: No private endpoints, server IPs, or compatibility claims have been invented. Garena does **not** publish an official public open developer REST API for Free Fire player profiles, likes, or guild queries. All live-server integrations in FF Nexus are therefore designed behind an explicit **Provider Interface** that defaults to isolated local simulation/mock data unless an authorized data source is configured.

---

## 1. Regional Identifiers Evaluation

The table below evaluates the 16 preliminary regional identifiers against documented Free Fire regional server environments:

| Code | Region / Territory | Status | Infrastructure & Grouping Notes |
| :--- | :--- | :--- | :--- |
| `IND` | India | **Valid (Isolated)** | Dedicated domestic servers for **Free Fire India** (launched Oct 28, 2026) and **Free Fire MAX** in India. Subject to local compliance (playtime limits, parental verification) and strict cross-region isolation. |
| `BD` | Bangladesh | **Valid** | Dedicated South Asia server; separated from `IND` and `PK` matchmaking/account pools. |
| `PK` | Pakistan | **Valid** | Dedicated South Asia server; isolated database and matchmaking pool. |
| `SG` | Singapore | **Valid (SEA Hub)** | Primary Southeast Asia hub managed by Sea Limited/Garena; serves Singapore and often serves as the broader SEA routing hub. |
| `MY` | Malaysia | **Valid (SEA Shared Infrastructure)** | Shares close SEA network backbone proximity/infrastructure routing with `SG` (Singapore). |
| `ID` | Indonesia | **Valid** | High-volume standalone Southeast Asia server (`ID`). |
| `TH` | Thailand | **Valid** | Standalone Southeast Asia server (`TH`). |
| `VN` | Vietnam | **Valid** | Standalone Southeast Asia server (`VN`). |
| `TW` | Taiwan | **Valid** | Standalone East Asia server (`TW`). |
| `BR` | Brazil | **Valid** | Standalone Americas server (`BR`), one of the largest single-region environments. |
| `NA` | North America | **Valid (Overlaps with `US`)** | Covers USA, Canada, and parts of Mexico (North American nodes such as Virginia/US-West). |
| `US` | United States | **Alias / Overlapping** | Frequently used interchangeably with `NA` in community tools for the North America server rather than a separate isolated player pool. |
| `LATAM` | Latin America | **Valid (Regional Grouping)** | Covers Spanish-speaking Central and South America (often labelled `SAC` / `LATAM` in client communities; distinct from `BR`). |
| `ME` | Middle East | **Valid** | Dedicated Middle East & North Africa (`ME` / `MEA`) server. |
| `EU` | Europe | **Valid** | Dedicated European server (`EU`). |
| `CIS` | Commonwealth of Independent States | **Valid** | Dedicated Eastern Europe / Northern & Central Asia (`CIS`) server. |

---

## 2. Game Editions & Compatibility

| Edition | Platform Availability | Key Technical & Compliance Differences |
| :--- | :--- | :--- |
| **Free Fire (Global)** | Android / iOS (Regional Stores) | Standard client outside restricted jurisdictions; shares patch cadence (OB updates). |
| **Free Fire MAX** | Android / iOS | Enhanced graphics, higher resolution assets, Firelink cross-play/account sync within the **same** authorized server region. |
| **Free Fire India** | Android / iOS (India, launched Oct 28, 2026) | Standalone localized client optimized for entry-level devices; domestic Indian data hosting; built-in daily playtime limits and parental verification controls for minors. |

### Cross-Region & Account Restrictions
- **Strict Database Isolation**: Accounts, diamond balances, skins, friends lists, guilds, and matchmaking queues are bound to the region selected at account creation.
- **No Cross-Region Play/Transfer**: A `BR`, `SG`, or `EU` account cannot matchmake or interact natively with `IND` or `NA` pools under normal public servers (custom global esports tournament realms like FFWS are special exceptions).
- **Edition Interoperability**: Free Fire and Free Fire MAX interoperate within the same region, whereas **Free Fire India** enforces regional compliance lock for Indian server jurisdictions.

---

## 3. Officially Documented Interfaces vs Community Ecosystem

- **Official Public REST API**: **None exists.** Garena does not offer public OAuth developer keys or REST endpoints for player UID lookup, profile likes, or guild statistics.
- **Unofficial Community Ecosystem**: Third-party lookup tools typically wrap reverse-engineered protobuf client endpoints (`region` + `uid`), which break on OB game updates and carry Terms-of-Service risks if used against production servers.
- **FF Nexus Architecture Decision**:
  - Implement a strict `GameDataProvider` abstraction (`backend/providers/`).
  - Default to `SimulatedDataProvider` (local database + deterministic simulation engine) so all features, dashboards, and load tests operate safely and reliably offline.
  - Clearly label every response and UI widget with `data_source`: `"simulated"`, `"live_authorized"`, or `"unavailable"`.

---

## 4. Guild System 2.0 Mechanics Distinction

FF Nexus models each progression metric independently rather than conflating them:

| Metric | Scope | Reset / Evaluation Cadence | Purpose & Rules |
| :--- | :--- | :--- | :--- |
| **Guild Activity Points** | Guild-wide (from member matches & daily guild missions) | Evaluated **weekly** (Monday 4:00 AM maintenance) | Determines whether the guild **upgrades** or **downgrades** its Guild Level for the week. Playing with veteran guildmates grants bonus activity. |
| **Guild Level** | Dynamic Guild Tier | Recalculated **weekly** | Unlocks higher daily gold limits, bonus EXP perks, and Guild Store tiers. **Can downgrade** if weekly Activity Points fall below tier minimums. |
| **Guild Glory** | Long-term Guild Prestige | Cumulative (with daily generation cap proportional to max guild capacity) | Reflects overall guild standing and qualifies guilds for regional **Guild Glory Titles**. |
| **Guild Wars Points** | Competitive Guild-vs-Guild Battles | Weekly rankings & seasonal cycles | Head-to-head guild competition ranked on regional Guild Wars leaderboards for seasonal rewards. |
| **Dog Tags** | Weekly Guild Tournament Milestones | Weekly tournament window (e.g., Fridays) | Split into **Personal Dog Tags** (individual exchange, e.g., Custom Room Cards) and **Guild Dog Tags** (collective milestones e.g., 400 / 800 / 1800). Leaving a guild mid-tournament **wipes** personal contributed dog tags. |
| **Player EXP** | Individual Account Level (1–100) | Cumulative | Advances individual player level; boosted slightly by higher Guild Level perks, but independent of Guild Level upgrades/downgrades. |
| **Daily / Weekly Rewards** | Individual & Guild Milestones | Daily / Weekly | Claimable milestone rewards tied to daily participation, weekly Activity thresholds, and Tournament Dog Tags. |
