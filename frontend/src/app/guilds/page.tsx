"use client";

import React, { useEffect, useState } from "react";
import { Shield } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { DataSourceBadge, ErrorBanner, GlassCard, LoadingState, PageHeader, StatCard } from "@/components/ui";

interface Guild {
  id: number;
  guild_uid: string;
  name: string;
  region: string;
  level: number;
  activity_points: number;
  weekly_activity_target: number;
  glory_points: number;
  daily_glory_cap: number;
  daily_glory_earned: number;
  guild_wars_points: number;
  dog_tags_total: number;
  data_source: string;
}

interface GuildDetail {
  guild: Guild;
  members: Array<{
    id: number;
    player_uid: string;
    nickname: string;
    role: string;
    is_veteran: boolean;
    daily_activity: number;
    weekly_activity: number;
    glory_contributed: number;
    personal_dog_tags: number;
  }>;
}

export default function GuildsPage() {
  const [guilds, setGuilds] = useState<Guild[]>([]);
  const [detail, setDetail] = useState<GuildDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load() {
    try {
      const res = await apiFetch<{ guilds: Guild[] }>("/guilds");
      setGuilds(res.guilds);
      if (res.guilds.length > 0) {
        setDetail(await apiFetch<GuildDetail>(`/guilds/${res.guilds[0].id}`));
      }
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load guilds");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function selectGuild(id: number) {
    setDetail(await apiFetch<GuildDetail>(`/guilds/${id}`));
  }

  async function runWeeklyEval(id: number) {
    await apiFetch(`/guilds/${id}/weekly-evaluation`, { method: "POST" });
    await load();
  }

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} />;

  return (
    <div>
      <PageHeader
        title="Guild Manager & Glory Analytics"
        subtitle="Distinguishes Activity Points (weekly dynamic level), Guild Glory (daily cap), Guild Wars, and Tournament Dog Tags."
        badge={<DataSourceBadge source={detail?.guild.data_source || "simulated"} />}
      />

      <div className="mb-5 flex flex-wrap gap-2">
        {guilds.map((g) => (
          <button
            key={g.id}
            onClick={() => selectGuild(g.id)}
            className={`rounded-xl px-4 py-2 text-xs font-semibold ${
              detail?.guild.id === g.id
                ? "bg-cyan-500 text-slate-950"
                : "border border-slate-700 text-slate-300"
            }`}
          >
            {g.name} ({g.region})
          </button>
        ))}
      </div>

      {detail && (
        <>
          <div className="mb-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
            <StatCard label="Dynamic Level" value={`Lvl ${detail.guild.level}`} icon={<Shield className="h-5 w-5" />} />
            <StatCard label="Activity Points" value={detail.guild.activity_points.toLocaleString()} sublabel={`Next tier: ${detail.guild.weekly_activity_target.toLocaleString()}`} />
            <StatCard label="Guild Glory" value={detail.guild.glory_points.toLocaleString()} sublabel={`Today: ${detail.guild.daily_glory_earned}/${detail.guild.daily_glory_cap}`} />
            <StatCard label="Guild Wars" value={detail.guild.guild_wars_points.toLocaleString()} />
            <StatCard label="Dog Tags" value={detail.guild.dog_tags_total.toLocaleString()} />
          </div>

          <GlassCard>
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
                Guild Member Roster ({detail.members.length})
              </h2>
              <button
                onClick={() => runWeeklyEval(detail.guild.id)}
                className="rounded-xl border border-cyan-500/40 bg-cyan-500/15 px-3.5 py-1.5 text-xs font-semibold text-cyan-300 hover:bg-cyan-500/25"
              >
                Run Weekly Level Evaluation
              </button>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
                  <tr>
                    <th className="py-2 pr-4">Player</th>
                    <th className="py-2 pr-4">Role</th>
                    <th className="py-2 pr-4">Daily Activity</th>
                    <th className="py-2 pr-4">Weekly Activity</th>
                    <th className="py-2 pr-4">Glory</th>
                    <th className="py-2 pr-4">Personal Dog Tags</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {detail.members.map((m) => (
                    <tr key={m.id}>
                      <td className="py-2.5 pr-4">
                        <span className="font-medium text-white">{m.nickname}</span>{" "}
                        <span className="font-mono text-xs text-slate-400">({m.player_uid})</span>
                      </td>
                      <td className="py-2.5 pr-4 uppercase text-xs text-cyan-300">
                        {m.role}{m.is_veteran ? " · Veteran" : ""}
                      </td>
                      <td className="py-2.5 pr-4">{m.daily_activity}</td>
                      <td className="py-2.5 pr-4">{m.weekly_activity}</td>
                      <td className="py-2.5 pr-4">{m.glory_contributed.toLocaleString()}</td>
                      <td className="py-2.5 pr-4">{m.personal_dog_tags}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </GlassCard>
        </>
      )}
    </div>
  );
}
