"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import {
  DataSourceBadge,
  ErrorBanner,
  GlassCard,
  LoadingState,
  PageHeader,
  StatusPill,
} from "@/components/ui";

interface RegionRow {
  code: string;
  name: string;
  cluster: string;
  status: string;
  supported_editions: string[];
  shared_infra_with: string;
  isolation_policy: string;
  notes: string;
  tracked_players: number;
  tracked_guilds: number;
}

export default function RegionsPage() {
  const [regions, setRegions] = useState<RegionRow[]>([]);
  const [clusterFilter, setClusterFilter] = useState("ALL");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    apiFetch<{ regions: RegionRow[] }>("/regions")
      .then((res) => setRegions(res.regions))
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load regions"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} />;

  const clusters = ["ALL", ...Array.from(new Set(regions.map((r) => r.cluster)))];
  const filtered =
    clusterFilter === "ALL" ? regions : regions.filter((r) => r.cluster === clusterFilter);

  return (
    <div>
      <PageHeader
        title="Regional Servers"
        subtitle="Verified Free Fire regional clusters, edition compatibility (FF / FF MAX / FF India), and isolation rules."
        badge={<DataSourceBadge source="unavailable" />}
      />

      <div className="mb-5 flex flex-wrap gap-2">
        {clusters.map((c) => (
          <button
            key={c}
            onClick={() => setClusterFilter(c)}
            className={`rounded-xl px-3.5 py-1.5 text-xs font-semibold transition ${
              clusterFilter === c
                ? "bg-cyan-500 text-slate-950"
                : "border border-slate-700 bg-slate-900/60 text-slate-300 hover:border-cyan-400/40"
            }`}
          >
            {c}
          </button>
        ))}
      </div>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {filtered.map((reg) => (
          <GlassCard key={reg.code}>
            <div className="flex items-start justify-between gap-2">
              <div>
                <div className="flex items-center gap-2">
                  <span className="rounded-lg bg-cyan-500/20 px-2.5 py-1 text-sm font-bold text-cyan-300">
                    {reg.code}
                  </span>
                  <h3 className="text-base font-semibold text-white">{reg.name}</h3>
                </div>
                <p className="mt-1 text-xs text-slate-400">{reg.cluster}</p>
              </div>
              <StatusPill status={reg.status} />
            </div>

            <div className="mt-4 flex flex-wrap gap-1.5">
              {reg.supported_editions.map((ed) => (
                <span
                  key={ed}
                  className="rounded-md border border-slate-700 bg-slate-900/70 px-2 py-0.5 text-[11px] text-slate-300"
                >
                  {ed}
                </span>
              ))}
            </div>

            <div className="mt-4 space-y-1.5 text-xs text-slate-300">
              <p>
                <span className="text-slate-500">Shared Infra:</span> {reg.shared_infra_with}
              </p>
              <p>
                <span className="text-slate-500">Isolation:</span> {reg.isolation_policy}
              </p>
              <p className="text-slate-400">{reg.notes}</p>
            </div>

            <div className="mt-4 flex justify-between border-t border-slate-800 pt-3 text-xs text-slate-400">
              <span>Players: {reg.tracked_players}</span>
              <span>Guilds: {reg.tracked_guilds}</span>
            </div>
          </GlassCard>
        ))}
      </div>
    </div>
  );
}
