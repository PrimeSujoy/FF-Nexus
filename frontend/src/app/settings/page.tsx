"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { DataSourceBadge, ErrorBanner, GlassCard, LoadingState, PageHeader } from "@/components/ui";

interface SettingsData {
  app_name: string;
  app_env: string;
  data_provider_mode: string;
  authorized_api_configured: boolean;
  cache_mode: string;
  rate_limit: { requests: number; window_sec: number };
  telegram_bot_configured: boolean;
  security: {
    vault_encryption: string;
    jwt_algorithm: string;
    jwt_expire_minutes: number;
    tls_verify_for_external: boolean;
  };
}

export default function SettingsPage() {
  const [data, setData] = useState<SettingsData | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    apiFetch<SettingsData>("/settings")
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Admin/Operator permissions required"));
  }, []);

  if (error) return <ErrorBanner message={error} />;
  if (!data) return <LoadingState />;

  return (
    <div>
      <PageHeader
        title="Platform Settings & Security Posture"
        subtitle="Read-only inspection of environment configuration, provider mode, and cryptographic protections."
        badge={<DataSourceBadge source={data.data_provider_mode} />}
      />

      <div className="grid gap-6 md:grid-cols-2">
        <GlassCard>
          <h2 className="mb-4 text-sm font-semibold uppercase tracking-wider text-slate-300">
            Runtime &amp; Provider Configuration
          </h2>
          <div className="space-y-3 text-sm">
            <div className="flex justify-between"><span className="text-slate-400">Environment</span><span className="text-white">{data.app_env}</span></div>
            <div className="flex justify-between"><span className="text-slate-400">Provider Mode</span><span className="text-cyan-300">{data.data_provider_mode}</span></div>
            <div className="flex justify-between"><span className="text-slate-400">Authorized API Set</span><span className="text-white">{data.authorized_api_configured ? "Yes" : "No (Sandbox Only)"}</span></div>
            <div className="flex justify-between"><span className="text-slate-400">Cache Backend</span><span className="text-white">{data.cache_mode}</span></div>
            <div className="flex justify-between"><span className="text-slate-400">Telegram Bot Token</span><span className="text-white">{data.telegram_bot_configured ? "Configured" : "Not Set"}</span></div>
          </div>
        </GlassCard>

        <GlassCard>
          <h2 className="mb-4 text-sm font-semibold uppercase tracking-wider text-slate-300">
            Security &amp; Rate Limiting
          </h2>
          <div className="space-y-3 text-sm">
            <div className="flex justify-between"><span className="text-slate-400">Credential Vault</span><span className="text-emerald-300">{data.security.vault_encryption}</span></div>
            <div className="flex justify-between"><span className="text-slate-400">JWT Signing</span><span className="text-white">{data.security.jwt_algorithm} ({data.security.jwt_expire_minutes}m)</span></div>
            <div className="flex justify-between"><span className="text-slate-400">External TLS Verify</span><span className="text-emerald-300">{data.security.tls_verify_for_external ? "Enforced" : "Disabled"}</span></div>
            <div className="flex justify-between"><span className="text-slate-400">API Rate Limit</span><span className="text-white">{data.rate_limit.requests} req / {data.rate_limit.window_sec}s</span></div>
          </div>
        </GlassCard>
      </div>
    </div>
  );
}
