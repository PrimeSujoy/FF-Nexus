"use client";

import React, { useEffect, useState } from "react";
import { Gamepad2, Play } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { DataSourceBadge, ErrorBanner, GlassCard, PageHeader, StatusPill } from "@/components/ui";

interface SimRun {
  id: number;
  squad_id: number;
  guild_id: number;
  state: string;
  cycle_number: number;
  cycles_target: number;
  exp_awarded: number;
  activity_awarded: number;
  glory_awarded: number;
  dog_tags_awarded: number;
  failure_reason: string;
  recovered: boolean;
  started_at: string;
}

const STATES = [
  "IDLE",
  "SQUAD_CREATED",
  "MEMBERS_READY",
  "MATCHMAKING",
  "MATCH_STARTED",
  "MATCH_COMPLETED",
  "REWARDS_CALCULATED",
];

export default function SimulatorPage() {
  const [squads, setSquads] = useState<Array<{ id: number; name: string }>>([]);
  const [squadId, setSquadId] = useState(1);
  const [cycles, setCycles] = useState(2);
  const [duration, setDuration] = useState(0.5);
  const [simDisconnect, setSimDisconnect] = useState(false);
  const [simInactivity, setSimInactivity] = useState(false);
  const [runs, setRuns] = useState<SimRun[]>([]);
  const [error, setError] = useState("");
  const [running, setRunning] = useState(false);

  async function load() {
    try {
      const [s, r] = await Promise.all([
        apiFetch<{ squads: Array<{ id: number; name: string }> }>("/squads"),
        apiFetch<{ runs: SimRun[] }>("/simulator/runs"),
      ]);
      setSquads(s.squads);
      if (s.squads.length > 0 && !s.squads.some((x) => x.id === squadId)) {
        setSquadId(s.squads[0].id);
      }
      setRuns(r.runs);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load simulator");
    }
  }

  useEffect(() => {
    load();
    const id = setInterval(load, 4000);
    return () => clearInterval(id);
  }, []);

  async function startSimulation(e: React.FormEvent) {
    e.preventDefault();
    setRunning(true);
    setError("");
    try {
      await apiFetch("/simulator/start", {
        method: "POST",
        body: JSON.stringify({
          squad_id: squadId,
          cycles,
          match_duration_sec: duration,
          continuous: false,
          simulate_disconnect: simDisconnect,
          simulate_inactivity: simInactivity,
          background: true,
        }),
      });
      setTimeout(load, 400);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Simulation launch failed");
    } finally {
      setRunning(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="Match Simulation Engine"
        subtitle="Isolated 4-player guild squad state machine (IDLE -> SQUAD_CREATED -> ... -> REWARDS_CALCULATED -> IDLE)."
        badge={<DataSourceBadge source="simulated" />}
      />

      {error && <div className="mb-4"><ErrorBanner message={error} /></div>}

      <GlassCard className="mb-6">
        <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
          State Machine Pipeline
        </p>
        <div className="flex flex-wrap items-center gap-2">
          {STATES.map((st, idx) => (
            <React.Fragment key={st}>
              <span className="rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-1 text-[11px] font-semibold text-cyan-300">
                {st}
              </span>
              {idx < STATES.length - 1 && <span className="text-slate-600">-&gt;</span>}
            </React.Fragment>
          ))}
        </div>
      </GlassCard>

      <GlassCard className="mb-6">
        <form onSubmit={startSimulation} className="grid gap-4 md:grid-cols-5">
          <div>
            <label className="mb-1 block text-xs text-slate-400">Squad</label>
            <select
              value={squadId}
              onChange={(e) => setSquadId(Number(e.target.value))}
              className="w-full rounded-xl border border-slate-700 bg-slate-900/80 px-3 py-2 text-sm text-white"
            >
              {squads.map((s) => (
                <option key={s.id} value={s.id}>{s.name} (#{s.id})</option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">Cycles</label>
            <input
              type="number"
              min={1}
              max={100}
              value={cycles}
              onChange={(e) => setCycles(Number(e.target.value))}
              className="w-full rounded-xl border border-slate-700 bg-slate-900/80 px-3 py-2 text-sm text-white"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">Match Duration (sec)</label>
            <input
              type="number"
              step="0.1"
              min={0.1}
              max={30}
              value={duration}
              onChange={(e) => setDuration(Number(e.target.value))}
              className="w-full rounded-xl border border-slate-700 bg-slate-900/80 px-3 py-2 text-sm text-white"
            />
          </div>
          <div className="flex flex-col justify-center gap-1.5 text-xs text-slate-300">
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={simDisconnect}
                onChange={(e) => setSimDisconnect(e.target.checked)}
              />
              Simulate Disconnect
            </label>
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={simInactivity}
                onChange={(e) => setSimInactivity(e.target.checked)}
              />
              Simulate Inactivity
            </label>
          </div>
          <div className="flex items-end">
            <button
              type="submit"
              disabled={running || squads.length === 0}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-60"
            >
              <Play className="h-4 w-4" /> Launch Simulation
            </button>
          </div>
        </form>
      </GlassCard>

      <GlassCard>
        <div className="mb-3 flex items-center gap-2">
          <Gamepad2 className="h-4 w-4 text-cyan-400" />
          <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
            Simulation Cycle History
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 uppercase text-slate-400">
              <tr>
                <th className="py-2 pr-4">Sim ID</th>
                <th className="py-2 pr-4">Cycle</th>
                <th className="py-2 pr-4">State</th>
                <th className="py-2 pr-4">EXP</th>
                <th className="py-2 pr-4">Activity</th>
                <th className="py-2 pr-4">Glory</th>
                <th className="py-2 pr-4">Dog Tags</th>
                <th className="py-2 pr-4">Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {runs.map((r) => (
                <tr key={r.id}>
                  <td className="py-2.5 pr-4 font-mono">#{r.id}</td>
                  <td className="py-2.5 pr-4">{r.cycle_number}/{r.cycles_target}</td>
                  <td className="py-2.5 pr-4"><StatusPill status={r.state} /></td>
                  <td className="py-2.5 pr-4 text-cyan-300">+{r.exp_awarded}</td>
                  <td className="py-2.5 pr-4">+{r.activity_awarded}</td>
                  <td className="py-2.5 pr-4 text-emerald-300">+{r.glory_awarded}</td>
                  <td className="py-2.5 pr-4">+{r.dog_tags_awarded}</td>
                  <td className="py-2.5 pr-4 text-slate-400">{r.failure_reason || "Clean cycle"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </GlassCard>
    </div>
  );
}
