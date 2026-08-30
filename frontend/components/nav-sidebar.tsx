"use client";

import {
  BarChart3,
  Compass,
  Flame,
  LayoutDashboard,
  LineChart,
  Scale,
  Settings,
  Sparkles,
  Users,
  Wallet,
  FileDown,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard },
  { href: "/niches", label: "Niche Finder", icon: Sparkles },
  { href: "/explore", label: "Explore", icon: Compass },
  { href: "/creators", label: "Creators", icon: Users },
  { href: "/case-studies", label: "Case Studies", icon: Flame },
  { href: "/compare", label: "Compare", icon: Scale },
  { href: "/monetization", label: "Monetization", icon: Wallet },
  { href: "/trends", label: "Trends", icon: LineChart },
  { href: "/reports", label: "Reports", icon: FileDown },
  { href: "/watchlist", label: "Watchlist", icon: BarChart3 },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function NavSidebar() {
  const pathname = usePathname();

  return (
    <aside className="fixed inset-y-0 left-0 z-40 hidden w-60 flex-col border-r border-base-border bg-base-panel/80 backdrop-blur lg:flex">
      <div className="flex items-center gap-2 px-5 py-5">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent/15 text-accent">
          <Flame size={18} />
        </div>
        <div>
          <div className="text-sm font-bold leading-none text-base-text">Viral Niches</div>
          <div className="text-[11px] leading-none text-base-muted">Intelligence</div>
        </div>
      </div>

      <nav className="flex-1 space-y-0.5 px-3 py-2">
        {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
          const active = href === "/" ? pathname === "/" : pathname?.startsWith(href);
          return (
            <Link
              key={href}
              href={href}
              className={cn(
                "flex items-center gap-3 rounded-xl px-3 py-2 text-sm transition-colors",
                active
                  ? "bg-accent/10 text-accent font-medium"
                  : "text-base-muted hover:bg-white/5 hover:text-base-text"
              )}
            >
              <Icon size={16} />
              {label}
            </Link>
          );
        })}
      </nav>

      <div className="px-5 py-4 text-[11px] text-base-muted">
        Data → Statistics → Pattern Detection → Monetization Intelligence
      </div>
    </aside>
  );
}
