"use client";

import React, { useEffect, useState } from "react";
import { Cpu } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { ErrorBanner, GlassCard, LoadingState, PageHeader, StatCard, StatusPill } from "@/components/ui";

interface HealthData {
  status: string;
  database_ok: boolean;
  database_latency_ms: number;
  cache_mode: string;
  active_workers: number;
  metrics: {
    uptime_seconds: number;
    process_cpu_percent: number;
    system_cpu_percent: number;
    process_rss_mb: number;
    system_memory_used_pct: number;
    system_memory_total_mb: number;
    python_version: string;
    platform: string;
    threads: number;
  };
}

export default function HealthPage() {
  const [data, setData] = useState<HealthData | null>(null);
  const [error, setError] = useState("");

  async function load() {
    try {
      setData(await apiFetch<HealthData>("/system/health"));
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load system health");
    }
  }

  useEffect(() => {
    load();
    const id = setInterval(load, 5000);
    return () => clearInterval(id);
  }, []);

  if (error) return <ErrorBanner message={error} />;
  if (!data) return <LoadingState />;

  return (
    <div>
      <PageHeader
        title="System Health"
        subtitle="Real-time CPU, RSS memory, database latency, and cache adapter telemetry."
        badge={<StatusPill status={data.status} />}
      />

      <div className="mb-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Process CPU" value={`${data.metrics.process_cpu_percent}%`} icon={<Cpu className="h-5 w-5" />} />
        <StatCard label="Process RSS" value={`${data.metrics.process_rss_mb} MB`} />
        <StatCard label="DB Latency" value={`${data.database_latency_ms} ms`} sublabel={data.database_ok ? "Database connected" : "Degraded"} />
        <StatCard label="Cache Mode" value={data.cache_mode.toUpperCase()} sublabel={`${data.active_workers} active workers`} />
      </div>

      <GlassCard>
        <h2 className="mb-4 text-sm font-semibold uppercase tracking-wider text-slate-300">
          Host Environment
        </h2>
        <div className="grid gap-3 text-sm sm:grid-cols-2">
          <div className="flex justify-between rounded-xl border border-slate-800 p-3">
            <span className="text-slate-400">Python Runtime</span>
            <span className="font-mono text-white">{data.metrics.python_version}</span>
          </div>
          <div className="flex justify-between rounded-xl border border-slate-800 p-3">
            <span className="text-slate-400">Threads</span>
            <span className="font-mono text-white">{data.metrics.threads}</span>
          </div>
          <div className="flex justify-between rounded-xl border border-slate-800 p-3">
            <span className="text-slate-400">System Memory Used</span>
            <span className="font-mono text-white">
              {data.metrics.system_memory_used_pct}% / {data.metrics.system_memory_total_mb} MB
            </span>
          </div>
          <div className="flex justify-between rounded-xl border border-slate-800 p-3">
            <span className="text-slate-400">Platform</span>
            <span className="truncate pl-4 font-mono text-xs text-white">{data.metrics.platform}</span>
          </div>
        </div>
      </GlassCard>
    </div>
  );
}
