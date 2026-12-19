"use client";

import React, { useEffect, useState } from "react";
import { Download, Pause, Play, Plus, RefreshCw, Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { DataSourceBadge, ErrorBanner, GlassCard, PageHeader, StatusPill } from "@/components/ui";

interface ManagedAccount {
  id: number;
  account_uid: string;
  region: string;
  account_kind: string;
  label: string;
  nickname: string;
  level: number;
  exp: number;
  status: string;
  health_score: number;
  has_encrypted_secret: boolean;
  group_tag: string;
}

export default function AccountsPage() {
  const [accounts, setAccounts] = useState<ManagedAccount[]>([]);
  const [kindFilter, setKindFilter] = useState<"all" | "simulated" | "authorized">("all");
  const [uid, setUid] = useState("");
  const [region, setRegion] = useState("SG");
  const [kind, setKind] = useState<"simulated" | "authorized">("simulated");
  const [secret, setSecret] = useState("");
  const [groupTag, setGroupTag] = useState("vanguard-alpha");
  const [error, setError] = useState("");

  async function load() {
    try {
      const q = kindFilter === "all" ? "" : `?account_kind=${kindFilter}`;
      const res = await apiFetch<{ accounts: ManagedAccount[] }>(`/accounts${q}`);
      setAccounts(res.accounts);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load accounts");
    }
  }

  useEffect(() => {
    load();
  }, [kindFilter]);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    try {
      await apiFetch("/accounts", {
        method: "POST",
        body: JSON.stringify({
          account_uid: uid,
          region,
          account_kind: kind,
          secret,
          group_tag: groupTag,
        }),
      });
      setUid("");
      setSecret("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Create failed");
    }
  }

  async function toggleStatus(acc: ManagedAccount) {
    const next = acc.status === "active" ? "paused" : "active";
    await apiFetch(`/accounts/${acc.id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status: next }),
    });
    await load();
  }

  async function refreshSession(id: number) {
    await apiFetch(`/accounts/${id}/refresh-session`, { method: "POST" });
    await load();
  }

  async function deleteAccount(id: number) {
    await apiFetch(`/accounts/${id}`, { method: "DELETE" });
    await load();
  }

  async function exportSafe() {
    const data = await apiFetch("/accounts/export");
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "ff_nexus_accounts_redacted.json";
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div>
      <PageHeader
        title="Account Manager"
        subtitle="Encrypted credential vault, simulated vs authorized record isolation, and session health tracking."
        actions={
          <button
            onClick={exportSafe}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900/80 px-4 py-2 text-xs font-semibold text-slate-200 hover:border-cyan-400/50"
          >
            <Download className="h-3.5 w-3.5" /> Export Redacted JSON
          </button>
        }
      />

      {error && <div className="mb-4"><ErrorBanner message={error} /></div>}

      <GlassCard className="mb-6">
        <form onSubmit={handleCreate} className="grid gap-3 md:grid-cols-5">
          <input
            value={uid}
            onChange={(e) => setUid(e.target.value)}
            placeholder="UID (6-16 digits)"
            required
            className="rounded-xl border border-slate-700 bg-slate-900/80 px-3 py-2 text-sm text-white"
          />
          <select
            value={region}
            onChange={(e) => setRegion(e.target.value)}
            className="rounded-xl border border-slate-700 bg-slate-900/80 px-3 py-2 text-sm text-white"
          >
            {["SG", "IND", "BD", "PK", "ID", "TH", "VN", "BR", "NA", "EU", "ME"].map((r) => (
              <option key={r} value={r}>{r}</option>
            ))}
          </select>
          <select
            value={kind}
            onChange={(e) => setKind(e.target.value as "simulated" | "authorized")}
            className="rounded-xl border border-slate-700 bg-slate-900/80 px-3 py-2 text-sm text-white"
          >
            <option value="simulated">Simulated Identity</option>
            <option value="authorized">Authorized Account</option>
          </select>
          <input
            type="password"
            value={secret}
            onChange={(e) => setSecret(e.target.value)}
            placeholder="Secret (stored Fernet encrypted)"
            required
            className="rounded-xl border border-slate-700 bg-slate-900/80 px-3 py-2 text-sm text-white"
          />
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-cyan-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-cyan-400"
          >
            <Plus className="h-4 w-4" /> Add Account
          </button>
        </form>
      </GlassCard>

      <div className="mb-4 flex gap-2">
        {(["all", "simulated", "authorized"] as const).map((k) => (
          <button
            key={k}
            onClick={() => setKindFilter(k)}
            className={`rounded-xl px-3.5 py-1.5 text-xs font-semibold uppercase ${
              kindFilter === k ? "bg-cyan-500 text-slate-950" : "border border-slate-700 text-slate-300"
            }`}
          >
            {k}
          </button>
        ))}
      </div>

      <GlassCard>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
              <tr>
                <th className="py-2 pr-4">UID</th>
                <th className="py-2 pr-4">Kind</th>
                <th className="py-2 pr-4">Region</th>
                <th className="py-2 pr-4">Lvl / EXP</th>
                <th className="py-2 pr-4">Health</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2 pr-4">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {accounts.map((acc) => (
                <tr key={acc.id}>
                  <td className="py-3 pr-4">
                    <div className="font-mono text-xs text-cyan-300">{acc.account_uid}</div>
                    <div className="text-xs text-slate-400">{acc.nickname} · {acc.group_tag}</div>
                  </td>
                  <td className="py-3 pr-4">
                    <DataSourceBadge
                      source={acc.account_kind === "authorized" ? "live_authorized" : "simulated"}
                    />
                  </td>
                  <td className="py-3 pr-4">{acc.region}</td>
                  <td className="py-3 pr-4 text-xs">
                    Lvl {acc.level} ({acc.exp.toLocaleString()} EXP)
                  </td>
                  <td className="py-3 pr-4">{acc.health_score}%</td>
                  <td className="py-3 pr-4"><StatusPill status={acc.status} /></td>
                  <td className="py-3 pr-4">
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => toggleStatus(acc)}
                        title="Pause / Resume"
                        className="rounded-lg border border-slate-700 p-1.5 text-slate-300 hover:border-cyan-400"
                      >
                        {acc.status === "active" ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
                      </button>
                      <button
                        onClick={() => refreshSession(acc.id)}
                        title="Renew Session"
                        className="rounded-lg border border-slate-700 p-1.5 text-slate-300 hover:border-emerald-400"
                      >
                        <RefreshCw className="h-3.5 w-3.5" />
                      </button>
                      <button
                        onClick={() => deleteAccount(acc.id)}
                        title="Delete"
                        className="rounded-lg border border-slate-700 p-1.5 text-rose-300 hover:border-rose-400"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </GlassCard>
    </div>
  );
}
