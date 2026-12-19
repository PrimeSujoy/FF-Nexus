"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  Cpu,
  Gamepad2,
  Globe2,
  Heart,
  LayoutDashboard,
  ListTodo,
  Lock,
  LogOut,
  Menu,
  Search,
  Settings,
  Shield,
  Users,
  UsersRound,
  X,
} from "lucide-react";
import {
  AuthUser,
  WS_URL,
  clearAuthSession,
  getStoredToken,
  getStoredUser,
  loginRequest,
} from "@/lib/api";

const NAV_ITEMS = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/regions", label: "Regional Servers", icon: Globe2 },
  { href: "/players", label: "Player Lookup", icon: Search },
  { href: "/likes", label: "Profile Likes Analytics", icon: Heart },
  { href: "/accounts", label: "Account Manager", icon: Users },
  { href: "/guilds", label: "Guild Manager", icon: Shield },
  { href: "/squads", label: "Squad Manager", icon: UsersRound },
  { href: "/simulator", label: "Match Simulator", icon: Gamepad2 },
  { href: "/tasks", label: "Task Manager", icon: ListTodo },
  { href: "/logs", label: "Activity Logs", icon: Activity },
  { href: "/health", label: "System Health", icon: Cpu },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [user, setUser] = useState<AuthUser | null>(null);
  const [ready, setReady] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [wsConnected, setWsConnected] = useState(false);

  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("");
  const [loginError, setLoginError] = useState("");
  const [loggingIn, setLoggingIn] = useState(false);

  useEffect(() => {
    const tok = getStoredToken();
    const u = getStoredUser();
    if (tok && u) {
      setUser(u);
    }
    setReady(true);
  }, []);

  useEffect(() => {
    if (!user) return;
    let ws: WebSocket | null = null;
    try {
      ws = new WebSocket(WS_URL);
      ws.onopen = () => setWsConnected(true);
      ws.onclose = () => setWsConnected(false);
      ws.onerror = () => setWsConnected(false);
    } catch {
      setWsConnected(false);
    }
    return () => {
      ws?.close();
    };
  }, [user]);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setLoginError("");
    setLoggingIn(true);
    try {
      const res = await loginRequest(username, password);
      setUser(res.user);
      setPassword("");
    } catch (err) {
      setLoginError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setLoggingIn(false);
    }
  }

  function handleLogout() {
    clearAuthSession();
    setUser(null);
  }

  if (!ready) {
    return <div className="min-h-screen bg-[#070a12]" />;
  }

  if (!user) {
    return (
      <div className="flex min-h-screen items-center justify-center p-4">
        <div className="glass-panel w-full max-w-md rounded-2xl p-8">
          <div className="mb-6 flex items-center gap-3">
            <div className="rounded-xl border border-cyan-400/30 bg-cyan-500/15 p-3 text-cyan-300">
              <Lock className="h-6 w-6" />
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-tight text-white">FF NEXUS</h1>
              <p className="text-xs text-slate-400">
                Multi-Region Analytics &amp; Isolated Simulation Control
              </p>
            </div>
          </div>
          <form onSubmit={handleLogin} className="space-y-4">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300">Username</label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                className="w-full rounded-xl border border-slate-700 bg-slate-900/80 px-3.5 py-2.5 text-sm text-white outline-none focus:border-cyan-400"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300">Password</label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter admin/operator password"
                required
                className="w-full rounded-xl border border-slate-700 bg-slate-900/80 px-3.5 py-2.5 text-sm text-white outline-none focus:border-cyan-400"
              />
            </div>
            {loginError && (
              <p className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
                {loginError}
              </p>
            )}
            <button
              type="submit"
              disabled={loggingIn}
              className="w-full rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 py-2.5 text-sm font-semibold text-white shadow-lg shadow-cyan-500/20 hover:opacity-95 disabled:opacity-60"
            >
              {loggingIn ? "Signing In..." : "Sign In to Console"}
            </button>
          </form>
        </div>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen">
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 transform border-r border-slate-800/80 bg-[#080c17]/95 backdrop-blur-xl transition-transform duration-200 lg:static lg:translate-x-0 ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-800/80 px-5">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-cyan-400 to-blue-600 text-xs font-black text-slate-950">
              FF
            </div>
            <div>
              <span className="block text-sm font-bold tracking-wider text-white">FF NEXUS</span>
              <span className="block text-[10px] uppercase tracking-widest text-cyan-400">
                Command Deck
              </span>
            </div>
          </Link>
          <button
            onClick={() => setMobileOpen(false)}
            className="text-slate-400 hover:text-white lg:hidden"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="space-y-1 p-3">
          {NAV_ITEMS.map((item) => {
            const active = pathname === item.href;
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className={`flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors ${
                  active
                    ? "border border-cyan-500/35 bg-cyan-500/15 text-cyan-300"
                    : "text-slate-400 hover:bg-slate-800/60 hover:text-slate-100"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="absolute bottom-0 left-0 right-0 border-t border-slate-800/80 p-4">
          <div className="mb-3 flex items-center justify-between text-xs">
            <span className="text-slate-400">
              {user.username} ({user.role})
            </span>
            <span
              className={`inline-flex items-center gap-1.5 ${
                wsConnected ? "text-emerald-400" : "text-slate-500"
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  wsConnected ? "bg-emerald-400 animate-pulse" : "bg-slate-600"
                }`}
              />
              {wsConnected ? "LIVE" : "REST"}
            </span>
          </div>
          <button
            onClick={handleLogout}
            className="flex w-full items-center justify-center gap-2 rounded-xl border border-slate-700/80 bg-slate-900/70 py-2 text-xs font-medium text-slate-300 hover:border-rose-500/40 hover:text-rose-300"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main content */}
      <div className="flex flex-1 flex-col">
        <header className="flex h-16 items-center justify-between border-b border-slate-800/80 bg-[#080c17]/70 px-4 backdrop-blur-md lg:hidden">
          <button
            onClick={() => setMobileOpen(true)}
            className="rounded-lg border border-slate-700 p-2 text-slate-300"
          >
            <Menu className="h-5 w-5" />
          </button>
          <span className="text-sm font-bold tracking-wider text-white">FF NEXUS</span>
          <div className="w-9" />
        </header>
        <main className="flex-1 p-5 md:p-8">{children}</main>
      </div>
    </div>
  );
}
