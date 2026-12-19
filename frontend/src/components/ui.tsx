"use client";

import React from "react";
import { motion } from "framer-motion";
import { AlertTriangle, Loader2 } from "lucide-react";

export function GlassCard({
  children,
  className = "",
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.22 }}
      className={`glass-panel glass-panel-hover rounded-2xl p-5 ${className}`}
    >
      {children}
    </motion.div>
  );
}

export function DataSourceBadge({ source }: { source?: string }) {
  const normalized = (source || "simulated").toLowerCase();
  if (normalized === "live_authorized") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/40 bg-emerald-500/15 px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wider text-emerald-300">
        <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
        Live Authorized
      </span>
    );
  }
  if (normalized === "unavailable") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-rose-500/40 bg-rose-500/15 px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wider text-rose-300">
        <span className="h-1.5 w-1.5 rounded-full bg-rose-400" />
        Unavailable
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-500/40 bg-amber-500/15 px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wider text-amber-300">
      <span className="h-1.5 w-1.5 rounded-full bg-amber-400" />
      Simulated Data
    </span>
  );
}

export function StatusPill({ status }: { status: string }) {
  const s = status.toLowerCase();
  const styles =
    s.includes("active") || s.includes("healthy") || s.includes("completed") || s.includes("ready")
      ? "border-emerald-500/35 bg-emerald-500/15 text-emerald-300"
      : s.includes("running") || s.includes("match") || s.includes("online")
      ? "border-cyan-500/35 bg-cyan-500/15 text-cyan-300"
      : s.includes("paused") || s.includes("cooldown") || s.includes("alias")
      ? "border-amber-500/35 bg-amber-500/15 text-amber-300"
      : "border-rose-500/35 bg-rose-500/15 text-rose-300";
  return (
    <span className={`inline-flex rounded-md border px-2 py-0.5 text-xs font-medium uppercase ${styles}`}>
      {status}
    </span>
  );
}

export function StatCard({
  label,
  value,
  sublabel,
  icon,
}: {
  label: string;
  value: string | number;
  sublabel?: string;
  icon?: React.ReactNode;
}) {
  return (
    <GlassCard className="flex items-start justify-between gap-3">
      <div>
        <p className="text-xs font-medium uppercase tracking-wider text-slate-400">{label}</p>
        <p className="mt-1.5 text-2xl font-bold tracking-tight text-white">{value}</p>
        {sublabel && <p className="mt-1 text-xs text-slate-400">{sublabel}</p>}
      </div>
      {icon && (
        <div className="rounded-xl border border-cyan-400/20 bg-cyan-500/10 p-2.5 text-cyan-300">
          {icon}
        </div>
      )}
    </GlassCard>
  );
}

export function LoadingState({ label = "Loading telemetry..." }: { label?: string }) {
  return (
    <div className="glass-panel flex items-center justify-center gap-3 rounded-2xl p-10 text-slate-300">
      <Loader2 className="h-5 w-5 animate-spin text-cyan-400" />
      <span className="text-sm">{label}</span>
    </div>
  );
}

export function ErrorBanner({ message }: { message: string }) {
  return (
    <div className="flex items-center gap-3 rounded-xl border border-rose-500/40 bg-rose-500/15 px-4 py-3 text-sm text-rose-200">
      <AlertTriangle className="h-4 w-4 shrink-0 text-rose-400" />
      <span>{message}</span>
    </div>
  );
}

export function PageHeader({
  title,
  subtitle,
  badge,
  actions,
}: {
  title: string;
  subtitle: string;
  badge?: React.ReactNode;
  actions?: React.ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
      <div>
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-bold tracking-tight text-white">{title}</h1>
          {badge}
        </div>
        <p className="mt-1 text-sm text-slate-400">{subtitle}</p>
      </div>
      {actions && <div className="flex items-center gap-2">{actions}</div>}
    </div>
  );
}
