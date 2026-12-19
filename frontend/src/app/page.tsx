"use client";

import React, { useEffect, useState } from "react";
import { Activity, Cpu, Gamepad2, Globe2, Shield, Users } from "lucide-react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiFetch } from "@/lib/api";
import {
  DataSourceBadge,
  ErrorBanner,
  GlassCard,
  LoadingState,
  PageHeader,
  StatCard,
  StatusPill,
} from "@/components/ui";

interface OverviewData {
  counts: {
    regions: number;
    players: number;
    guilds: number;
    managed_accounts: number;
    virtual_guest_pool: number;
    squads: number;
    match_simulations: number;
    like_simulations: number;
    active_workers: number;
  };
  aggregates: { total_guild_glory: number; total_simulated_exp_awarded: number };
  data_source_policy: { provider_mode: string; official_public_api_available: boolean };
  system: {
    uptime_seconds: number;
    process_cpu_percent: number;
    process_rss_mb: number;
    system_memory_used_pct: number;
  };
  recent_activity: Array<{ timestamp: string; category: string; level: string; message: string }>;
}

export default function OverviewPage() {
  const [data, setData] = useState<OverviewData | null>(null);
  const [error, setError] = useState("");

  async function load() {
    try {
      setData(await apiFetch<OverviewData>("/overview"));
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load overview");
    }
  }

  useEffect(() => {
    load();
    const id = setInterval(load, 8000);
    return () => clearInterval(id);
  }, []);

  if (error) return <ErrorBanner message={error} />;
  if (!data) return <LoadingState />;

  const chartData = [
    { name: "Regions", value: data.counts.regions },
    { name: "Players", value: data.counts.players },
    { name: "Accounts", value: data.counts.managed_accounts },
    { name: "Guilds", value: data.counts.guilds },
    { name: "Squads", value: data.counts.squads },
    { name: "Match Sims", value: data.counts.match_simulations },
    { name: "Like Sims", value: data.counts.like_simulations },
  ];

  return (
    <div>
      <PageHeader
        title="Platform Overview"
        subtitle="Centralized telemetry across regional analytics, guild progression, and isolated simulation engines."
        badge={<DataSourceBadge source={data.data_source_policy.provider_mode} />}
      />

      <div className="mb-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Tracked Regions"
          value={data.counts.regions}
          sublabel="Official public API: Unavailable"
          icon={<Globe2 className="h-5 w-5" />}
        />
        <StatCard
          label="Total Guild Glory"
          value={data.aggregates.total_guild_glory.toLocaleString()}
          sublabel={`${data.counts.guilds} guilds tracked`}
          icon={<Shield className="h-5 w-5" />}
        />
        <StatCard
          label="Managed Accounts"
          value={data.counts.managed_accounts}
          sublabel={`${data.counts.virtual_guest_pool} isolated virtual guests`}
          icon={<Users className="h-5 w-5" />}
        />
        <StatCard
          label="Match Simulations"
          value={data.counts.match_simulations}
          sublabel={`${data.aggregates.total_simulated_exp_awarded.toLocaleString()} EXP simulated`}
          icon={<Gamepad2 className="h-5 w-5" />}
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <GlassCard className="lg:col-span-2">
          <h2 className="mb-4 text-sm font-semibold uppercase tracking-wider text-slate-300">
            Platform Entity Distribution
          </h2>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} />
                <YAxis stroke="#94a3b8" fontSize={12} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    borderColor: "#1e293b",
                    borderRadius: "12px",
                  }}
                />
                <Bar dataKey="value" fill="#22d3ee" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </GlassCard>

        <GlassCard>
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
              Runtime Health
            </h2>
            <Cpu className="h-4 w-4 text-cyan-400" />
          </div>
          <div className="space-y-3 text-sm">
            <div className="flex justify-between">
              <span className="text-slate-400">Active Workers</span>
              <span className="font-semibold text-white">{data.counts.active_workers}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Process RSS</span>
              <span className="font-semibold text-white">{data.system.process_rss_mb} MB</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">System Memory</span>
              <span className="font-semibold text-white">{data.system.system_memory_used_pct}%</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Uptime</span>
              <span className="font-semibold text-white">{data.system.uptime_seconds}s</span>
            </div>
          </div>

          <h3 className="mb-2 mt-6 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
            <Activity className="h-3.5 w-3.5 text-cyan-400" /> Live Feed
          </h3>
          <div className="max-h-40 space-y-2 overflow-y-auto pr-1 text-xs">
            {data.recent_activity.length === 0 ? (
              <p className="text-slate-500">No recent runtime events.</p>
            ) : (
              data.recent_activity.slice(0, 8).map((ev, i) => (
                <div key={i} className="rounded-lg border border-slate-800 bg-slate-900/50 p-2">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-cyan-300">{ev.category}</span>
                    <StatusPill status={ev.level} />
                  </div>
                  <p className="mt-1 text-slate-300">{ev.message}</p>
                </div>
              ))
            )}
          </div>
        </GlassCard>
      </div>
    </div>
  );
}
