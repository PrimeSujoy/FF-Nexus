"use client";

import React, { useEffect, useState } from "react";
import { Heart, Play } from "lucide-react";
import { Area, AreaChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiFetch } from "@/lib/api";
import { DataSourceBadge, ErrorBanner, GlassCard, PageHeader, StatCard } from "@/components/ui";

interface LikesAnalytics {
  found: boolean;
  uid: string;
  region: string;
  nickname?: string;
  current_likes?: number;
  previous_likes?: number;
  growth_total?: number;
  data_source: string;
  daily_stats: Array<{ date: string; delta: number; max_likes: number; events: number }>;
}

interface SimRun {
  id: number;
  target_uid: string;
  region: string;
  requested_likes: number;
  accepted_likes: number;
  duplicate_blocked: number;
  rate_limited_count: number;
  failed_count: number;
  duration_ms: number;
}

export default function LikesPage() {
  const [uid, setUid] = useState("9001000001");
  const [region, setRegion] = useState("SG");
  const [requestedLikes, setRequestedLikes] = useState(25);
  const [concurrency, setConcurrency] = useState(10);
  const [dupAttempts, setDupAttempts] = useState(3);
  const [analytics, setAnalytics] = useState<LikesAnalytics | null>(null);
  const [runs, setRuns] = useState<SimRun[]>([]);
  const [guestPool, setGuestPool] = useState(0);
  const [error, setError] = useState("");
  const [running, setRunning] = useState(false);

  async function refresh() {
    try {
      const [a, r] = await Promise.all([
        apiFetch<LikesAnalytics>(`/likes/analytics?uid=${uid}&region=${region}`),
        apiFetch<{ virtual_guest_pool_size: number; runs: SimRun[] }>("/likes/simulations"),
      ]);
      setAnalytics(a);
      setRuns(r.runs);
      setGuestPool(r.virtual_guest_pool_size);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load likes analytics");
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  async function handleRunSimulation(e: React.FormEvent) {
    e.preventDefault();
    setRunning(true);
    setError("");
    try {
      await apiFetch("/likes/simulate", {
        method: "POST",
        body: JSON.stringify({
          target_uid: uid,
          region,
          requested_likes: requestedLikes,
          concurrency,
          rate_limit_per_sec: 100,
          failure_rate: 0.02,
          allow_duplicate_attempts: dupAttempts,
        }),
      });
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Simulation failed");
    } finally {
      setRunning(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="Profile Likes Analytics & Sandbox Simulator"
        subtitle="Track daily profile likes growth and run isolated virtual-guest concurrency & duplicate-detection tests."
        badge={<DataSourceBadge source={analytics?.data_source || "simulated"} />}
      />

      {error && <div className="mb-4"><ErrorBanner message={error} /></div>}

      <div className="mb-6 grid gap-4 sm:grid-cols-4">
        <StatCard label="Current Likes" value={(analytics?.current_likes ?? 0).toLocaleString()} icon={<Heart className="h-5 w-5" />} />
        <StatCard label="Previous Likes" value={(analytics?.previous_likes ?? 0).toLocaleString()} />
        <StatCard label="Tracked Growth" value={`+${(analytics?.growth_total ?? 0).toLocaleString()}`} />
        <StatCard label="Virtual Guest Pool" value={guestPool} sublabel="Isolated local sandbox" />
      </div>

      <div className="mb-6 grid gap-6 lg:grid-cols-3">
        <GlassCard className="lg:col-span-2">
          <h2 className="mb-4 text-sm font-semibold uppercase tracking-wider text-slate-300">
            Daily Likes Trajectory ({analytics?.nickname || uid})
          </h2>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={analytics?.daily_stats || []}>
                <XAxis dataKey="date" stroke="#94a3b8" fontSize={12} />
                <YAxis stroke="#94a3b8" fontSize={12} />
                <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#1e293b" }} />
                <Area type="monotone" dataKey="max_likes" stroke="#22d3ee" fill="#22d3ee33" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>

        <GlassCard>
          <h2 className="mb-4 text-sm font-semibold uppercase tracking-wider text-slate-300">
            Isolated Sandbox Runner
          </h2>
          <form onSubmit={handleRunSimulation} className="space-y-3 text-sm">
            <div>
              <label className="mb-1 block text-xs text-slate-400">Target UID</label>
              <input
                value={uid}
                onChange={(e) => setUid(e.target.value)}
                className="w-full rounded-xl border border-slate-700 bg-slate-900/80 px-3 py-2 text-white"
              />
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="mb-1 block text-xs text-slate-400">Likes</label>
                <input
                  type="number"
                  min={1}
                  max={500}
                  value={requestedLikes}
                  onChange={(e) => setRequestedLikes(Number(e.target.value))}
                  className="w-full rounded-xl border border-slate-700 bg-slate-900/80 px-3 py-2 text-white"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs text-slate-400">Concurrency</label>
                <input
                  type="number"
                  min={1}
                  max={50}
                  value={concurrency}
                  onChange={(e) => setConcurrency(Number(e.target.value))}
                  className="w-full rounded-xl border border-slate-700 bg-slate-900/80 px-3 py-2 text-white"
                />
              </div>
            </div>
            <div>
              <label className="mb-1 block text-xs text-slate-400">Duplicate Test Replays</label>
              <input
                type="number"
                min={0}
                max={50}
                value={dupAttempts}
                onChange={(e) => setDupAttempts(Number(e.target.value))}
                className="w-full rounded-xl border border-slate-700 bg-slate-900/80 px-3 py-2 text-white"
              />
            </div>
            <div className="flex gap-2 pt-2">
              <button
                type="button"
                onClick={refresh}
                className="flex-1 rounded-xl border border-slate-700 py-2 text-xs font-semibold text-slate-200 hover:border-cyan-400/50"
              >
                Refresh Chart
              </button>
              <button
                type="submit"
                disabled={running}
                className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-xl bg-cyan-500 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-60"
              >
                <Play className="h-3.5 w-3.5" />
                {running ? "Running..." : "Run Sim"}
              </button>
            </div>
          </form>
        </GlassCard>
      </div>

      <GlassCard>
        <h3 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-300">
          Simulation Run History
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 uppercase text-slate-400">
              <tr>
                <th className="py-2 pr-4">Run</th>
                <th className="py-2 pr-4">Target UID</th>
                <th className="py-2 pr-4">Accepted</th>
                <th className="py-2 pr-4">Duplicates Blocked</th>
                <th className="py-2 pr-4">Rate Limited</th>
                <th className="py-2 pr-4">Failed</th>
                <th className="py-2 pr-4">Duration</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {runs.map((r) => (
                <tr key={r.id}>
                  <td className="py-2.5 pr-4 font-mono">#{r.id}</td>
                  <td className="py-2.5 pr-4">{r.target_uid} ({r.region})</td>
                  <td className="py-2.5 pr-4 text-emerald-300">{r.accepted_likes}</td>
                  <td className="py-2.5 pr-4 text-amber-300">{r.duplicate_blocked}</td>
                  <td className="py-2.5 pr-4">{r.rate_limited_count}</td>
                  <td className="py-2.5 pr-4 text-rose-300">{r.failed_count}</td>
                  <td className="py-2.5 pr-4">{r.duration_ms} ms</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </GlassCard>
    </div>
  );
}
