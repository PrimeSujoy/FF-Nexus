"use client";

import React, { useEffect, useState } from "react";
import { Search } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { DataSourceBadge, ErrorBanner, GlassCard, PageHeader } from "@/components/ui";

interface PlayerItem {
  found?: boolean;
  uid: string;
  region: string;
  nickname: string;
  level: number;
  exp: number;
  progress: {
    next_level: number;
    remaining_exp: number;
    progress_pct: number;
  };
  current_likes: number;
  previous_likes: number;
  likes_delta: number;
  guild_uid?: string | null;
  guild_name?: string | null;
  data_source: string;
  cache_hit?: boolean;
  message?: string;
}

const REGIONS = ["SG", "IND", "BD", "PK", "ID", "TH", "VN", "TW", "BR", "MY", "NA", "US", "LATAM", "ME", "EU", "CIS"];

export default function PlayersPage() {
  const [uid, setUid] = useState("9001000001");
  const [region, setRegion] = useState("SG");
  const [selected, setSelected] = useState<PlayerItem | null>(null);
  const [players, setPlayers] = useState<PlayerItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function loadTracked() {
    try {
      const res = await apiFetch<{ players: PlayerItem[] }>("/players");
      setPlayers(res.players);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load players");
    }
  }

  useEffect(() => {
    loadTracked();
  }, []);

  async function handleLookup(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await apiFetch<PlayerItem>(`/players/lookup?uid=${encodeURIComponent(uid)}&region=${region}`);
      setSelected(res);
      await loadTracked();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Lookup failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="Player Lookup & EXP Analytics"
        subtitle="Inspect player level progression, EXP remaining, and likes via configured provider."
        badge={<DataSourceBadge source={selected?.data_source || "simulated"} />}
      />

      <GlassCard className="mb-6">
        <form onSubmit={handleLookup} className="flex flex-wrap items-end gap-3">
          <div className="min-w-[200px] flex-1">
            <label className="mb-1 block text-xs text-slate-400">Player UID (6–16 digits)</label>
            <input
              value={uid}
              onChange={(e) => setUid(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-900/80 px-3.5 py-2 text-sm text-white outline-none focus:border-cyan-400"
            />
          </div>
          <div className="w-36">
            <label className="mb-1 block text-xs text-slate-400">Region</label>
            <select
              value={region}
              onChange={(e) => setRegion(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-900/80 px-3 py-2 text-sm text-white outline-none focus:border-cyan-400"
            >
              {REGIONS.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
          </div>
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-xl bg-cyan-500 px-5 py-2 text-sm font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-60"
          >
            <Search className="h-4 w-4" />
            {loading ? "Querying..." : "Lookup Player"}
          </button>
        </form>
      </GlassCard>

      {error && <div className="mb-4"><ErrorBanner message={error} /></div>}

      {selected && selected.found !== false && (
        <GlassCard className="mb-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-xl font-bold text-white">{selected.nickname}</h2>
              <p className="text-xs text-slate-400">
                UID: {selected.uid} · Region: {selected.region} · {selected.cache_hit ? "Cached" : "Fresh"}
              </p>
            </div>
            <DataSourceBadge source={selected.data_source} />
          </div>
          <div className="mt-5 grid gap-4 sm:grid-cols-4">
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-3">
              <p className="text-xs text-slate-400">Level</p>
              <p className="text-lg font-bold text-white">{selected.level}</p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-3">
              <p className="text-xs text-slate-400">Cumulative EXP</p>
              <p className="text-lg font-bold text-white">{selected.exp.toLocaleString()}</p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-3">
              <p className="text-xs text-slate-400">Profile Likes</p>
              <p className="text-lg font-bold text-cyan-300">{selected.current_likes.toLocaleString()}</p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-3">
              <p className="text-xs text-slate-400">Guild</p>
              <p className="text-lg font-bold text-white">{selected.guild_name || "None"}</p>
            </div>
          </div>
          <div className="mt-4">
            <div className="mb-1 flex justify-between text-xs text-slate-400">
              <span>Progress to Level {selected.progress.next_level}</span>
              <span>
                {selected.progress.progress_pct}% ({selected.progress.remaining_exp.toLocaleString()} EXP left)
              </span>
            </div>
            <div className="h-2.5 overflow-hidden rounded-full bg-slate-800">
              <div
                className="h-full rounded-full bg-gradient-to-r from-cyan-400 to-blue-500"
                style={{ width: `${selected.progress.progress_pct}%` }}
              />
            </div>
          </div>
        </GlassCard>
      )}

      <GlassCard>
        <h3 className="mb-4 text-sm font-semibold uppercase tracking-wider text-slate-300">
          Tracked Players Directory
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
              <tr>
                <th className="py-2 pr-4">UID</th>
                <th className="py-2 pr-4">Nickname</th>
                <th className="py-2 pr-4">Region</th>
                <th className="py-2 pr-4">Level</th>
                <th className="py-2 pr-4">Likes</th>
                <th className="py-2 pr-4">Source</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {players.map((p) => (
                <tr key={`${p.region}-${p.uid}`} className="hover:bg-slate-900/50">
                  <td className="py-2.5 pr-4 font-mono text-xs text-cyan-300">{p.uid}</td>
                  <td className="py-2.5 pr-4 font-medium text-white">{p.nickname}</td>
                  <td className="py-2.5 pr-4">{p.region}</td>
                  <td className="py-2.5 pr-4">{p.level}</td>
                  <td className="py-2.5 pr-4">{p.current_likes.toLocaleString()}</td>
                  <td className="py-2.5 pr-4"><DataSourceBadge source={p.data_source} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </GlassCard>
    </div>
  );
}
