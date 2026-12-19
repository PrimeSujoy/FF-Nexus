"use client";

import React, { useEffect, useState } from "react";
import { XCircle } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { ErrorBanner, GlassCard, LoadingState, PageHeader, StatCard, StatusPill } from "@/components/ui";

interface TaskItem {
  id: string;
  task_type: string;
  name: string;
  status: string;
  progress_pct: number;
  error_message: string;
  started_at: string;
  finished_at: string | null;
}

export default function TasksPage() {
  const [tasks, setTasks] = useState<TaskItem[]>([]);
  const [activeWorkers, setActiveWorkers] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load() {
    try {
      const res = await apiFetch<{ active_workers: number; tasks: TaskItem[] }>("/tasks");
      setActiveWorkers(res.active_workers);
      setTasks(res.tasks);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load tasks");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
    const id = setInterval(load, 4000);
    return () => clearInterval(id);
  }, []);

  async function cancel(id: string) {
    await apiFetch(`/tasks/${id}/cancel`, { method: "POST" });
    await load();
  }

  if (loading) return <LoadingState />;
  if (error) return <ErrorBanner message={error} />;

  return (
    <div>
      <PageHeader
        title="Background Task Manager"
        subtitle="Inspect running asyncio worker pools, progress, cancellation, and automatic recovery states."
      />
      <div className="mb-6 grid gap-4 sm:grid-cols-3">
        <StatCard label="Active Workers" value={activeWorkers} />
        <StatCard label="Total Tracked Tasks" value={tasks.length} />
        <StatCard label="Completed Tasks" value={tasks.filter((t) => t.status === "completed").length} />
      </div>
      <GlassCard>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
              <tr>
                <th className="py-2 pr-4">Task ID</th>
                <th className="py-2 pr-4">Name</th>
                <th className="py-2 pr-4">Type</th>
                <th className="py-2 pr-4">Progress</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2 pr-4">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {tasks.map((t) => (
                <tr key={t.id}>
                  <td className="py-2.5 pr-4 font-mono text-xs text-cyan-300">{t.id}</td>
                  <td className="py-2.5 pr-4 font-medium text-white">{t.name}</td>
                  <td className="py-2.5 pr-4 text-xs text-slate-400">{t.task_type}</td>
                  <td className="py-2.5 pr-4">{t.progress_pct}%</td>
                  <td className="py-2.5 pr-4"><StatusPill status={t.status} /></td>
                  <td className="py-2.5 pr-4">
                    {t.status === "running" && (
                      <button
                        onClick={() => cancel(t.id)}
                        className="inline-flex items-center gap-1 rounded-lg border border-rose-500/40 px-2.5 py-1 text-xs text-rose-300 hover:bg-rose-500/15"
                      >
                        <XCircle className="h-3.5 w-3.5" /> Cancel
                      </button>
                    )}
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
