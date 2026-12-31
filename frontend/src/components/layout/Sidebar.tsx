"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { 
  LayoutDashboard, 
  GitCommit, 
  GitPullRequest, 
  AlertTriangle, 
  Users, 
  MessageSquare, 
  Settings,
  FileCode2,
  ShieldAlert,
  CalendarDays,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";

export function Sidebar({ repoId }: { repoId?: string }) {
  const pathname = usePathname();

  const routes = repoId ? [
    { name: "Overview",     path: `/dashboard/${repoId}`,               icon: LayoutDashboard },
    { name: "Risk Report",  path: `/dashboard/${repoId}/risk`,           icon: ShieldAlert },
    { name: "Work Done",    path: `/dashboard/${repoId}/workdone`,       icon: CalendarDays },
    { name: "Commits",      path: `/dashboard/${repoId}/commits`,        icon: GitCommit },
    { name: "Pull Requests",path: `/dashboard/${repoId}/pull-requests`,  icon: GitPullRequest },
    { name: "Hotspots",     path: `/dashboard/${repoId}/hotspots`,       icon: AlertTriangle },
    { name: "Developers",   path: `/dashboard/${repoId}/developers`,     icon: Users },
    { name: "AI Agent",     path: `/dashboard/${repoId}/agent`,          icon: MessageSquare },
  ] : [
    { name: "Repositories", path: "/dashboard", icon: LayoutDashboard },
    { name: "Code Analyzer", path: "/analyze", icon: FileCode2 },
    { name: "Settings", path: "/settings", icon: Settings },
  ];

  return (
    <div className="flex h-full w-64 flex-col border-r bg-muted/40">
      <div className="flex h-14 items-center border-b px-6">
        <Link href="/" className="flex items-center gap-2 font-semibold">
          <span className="text-xl">🔍 CommitLens</span>
        </Link>
      </div>
      <div className="flex-1 overflow-auto py-4">
        <nav className="grid items-start px-4 text-sm font-medium">
          {routes.map((route) => (
            <Link
              key={route.path}
              href={route.path}
              className={cn(
                "flex items-center gap-3 rounded-lg px-3 py-2 text-muted-foreground transition-all hover:text-primary",
                pathname === route.path ? "bg-muted text-primary" : ""
              )}
            >
              <route.icon className="h-4 w-4" />
              {route.name}
            </Link>
          ))}
        </nav>
      </div>
      <div className="mt-auto border-t p-4">
        <Button variant="outline" className="w-full justify-start" asChild>
          <Link href="/connect">
            + Connect Repository
          </Link>
        </Button>
      </div>
    </div>
  );
}
