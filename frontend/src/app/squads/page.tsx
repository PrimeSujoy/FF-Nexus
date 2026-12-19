"use client";

import React, { useEffect, useState } from "react";
import { UsersRound } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { DataSourceBadge, ErrorBanner, GlassCard, LoadingState, PageHeader, StatusPill } from "@/components/ui";

interface Squad {
  id: number;
  name: string;
  guild_id: number;
  region: string;
  status: string;
  member_count: number;
  members: Array<{
    slot_number: number;
    role: string;
    is_ready: boolean;
    is_connected: boolean;
    account_id: number;
    account_uid: string;
    nickname: string;
    level: number;
    status: string;
    account_kind: string;
  }>;
}

export default function SquadsPage() {
  const [squads, setSquads] = useState<Squad[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load() {
    try {
      const res = await apiFetch<{ squads: Squad[] }>("/squads");
      setSquads(res.squads);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load squads");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function toggleReady(squadId: number, slot: number, currentReady: boolean) {
    await apiFetch(`/squads/${squadId}/slots/${slot}`, {
      method: "PATCH",
      body: JSON.stringify({ is_ready: !currentReady }),
    });
    await load();
  }

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} />;

  return (
    <div>
      <PageHeader
        title="Four-Player Squad Manager"
        subtitle="Manage guild-linked 4-account squads (1 Leader + 3 Members) and slot readiness."
        badge={<DataSourceBadge source="simulated" />}
      />

      <div className="grid gap-6">
        {squads.map((sq) => (
          <GlassCard key={sq.id}>
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-3">
                <UsersRound className="h-5 w-5 text-cyan-400" />
                <div>
                  <h2 className="text-lg font-bold text-white">{sq.name}</h2>
                  <p className="text-xs text-slate-400">
                    Squad #{sq.id} · Guild #{sq.guild_id} · Region {sq.region} · {sq.member_count}/4 Slots
                  </p>
                </div>
              </div>
              <StatusPill status={sq.status} />
            </div>

            <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
              {sq.members.map((m) => (
                <div
                  key={m.slot_number}
                  className="rounded-xl border border-slate-800 bg-slate-900/60 p-4"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold uppercase text-cyan-300">
                      Slot {m.slot_number} · {m.role}
                    </span>
                    <StatusPill status={m.status} />
                  </div>
                  <p className="mt-2 font-semibold text-white">{m.nickname}</p>
                  <p className="font-mono text-xs text-slate-400">{m.account_uid} · Lvl {m.level}</p>
                  <div className="mt-3 flex items-center justify-between text-xs">
                    <span className={m.is_ready ? "text-emerald-300" : "text-amber-300"}>
                      {m.is_ready ? "Ready" : "Not Ready"}
                    </span>
                    <button
                      onClick={() => toggleReady(sq.id, m.slot_number, m.is_ready)}
                      className="rounded-lg border border-slate-700 px-2.5 py-1 text-[11px] text-slate-200 hover:border-cyan-400"
                    >
                      Toggle Ready
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </GlassCard>
        ))}
      </div>
    </div>
  );
}
