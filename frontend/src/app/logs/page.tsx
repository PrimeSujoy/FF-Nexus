"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { ErrorBanner, GlassCard, LoadingState, PageHeader, StatusPill } from "@/components/ui";

interface ActivityEntry {
  id: number;
  category: string;
  level: string;
  message: string;
  created_at: string;
}

export default function LogsPage() {
  const [logs, setLogs] = useState<ActivityEntry[]>([]);
  const [category, setCategory] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load() {
    try {
      const q = category ? `?category=${encodeURIComponent(category)}` : "";
      const res = await apiFetch<{ logs: ActivityEntry[] }>(`/logs/activity${q}`);
      setLogs(res.logs);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load activity logs");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, [category]);

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} />;

  return (
    <div>
      <PageHeader
        title="Activity & Audit Logs"
        subtitle="Immutable system, simulation, and security audit trail."
      />
      <div className="mb-4 flex flex-wrap gap-2">
        {["", "audit", "simulator", "likes_sim", "players"].map((cat) => (
          <button
            key={cat || "all"}
            onClick={() => setCategory(cat)}
            className={`rounded-xl px-3.5 py-1.5 text-xs font-semibold uppercase ${
              category === cat ? "bg-cyan-500 text-slate-950" : "border border-slate-700 text-slate-300"
            }`}
          >
            {cat || "ALL"}
          </button>
        ))}
      </div>
      <GlassCard>
        <div className="space-y-2">
          {logs.length === 0 ? (
            <p className="text-sm text-slate-500">No log entries recorded yet.</p>
          ) : (
            logs.map((entry) => (
              <div
                key={entry.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-900/50 px-4 py-2.5 text-xs"
              >
                <div className="flex items-center gap-3">
                  <StatusPill status={entry.level} />
                  <span className="font-semibold uppercase text-cyan-300">{entry.category}</span>
                  <span className="text-slate-200">{entry.message}</span>
                </div>
                <span className="font-mono text-slate-500">
                  {new Date(entry.created_at).toLocaleString()}
                </span>
              </div>
            ))
          )}
        </div>
      </GlassCard>
    </div>
  );
}
