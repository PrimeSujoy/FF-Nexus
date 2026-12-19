import type { Metadata } from "next";
import "./globals.css";
import { AppShell } from "@/components/AppShell";

export const metadata: Metadata = {
  title: "FF Nexus — Multi-Region Analytics & Simulation Console",
  description:
    "Centralized Free Fire analytics, regional server intelligence, guild tracking, and isolated squad simulation platform.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body>
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}
