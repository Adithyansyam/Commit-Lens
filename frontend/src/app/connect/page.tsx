"use client";

import { useEffect, useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  GitFork,
  Lock,
  Search,
  Star,
  AlertTriangle,
  RefreshCw,
  ArrowLeft,
  GitBranch,
  Loader2,
} from "lucide-react";
import Link from "next/link";
import { GithubIcon } from "@/components/icons/GithubIcon";

interface GithubRepo {
  id: number;
  name: string;
  full_name: string;
  owner: string;
  description: string;
  language: string;
  stars: number;
  forks: number;
  is_private: boolean;
  default_branch: string;
  updated_at: string;
  open_issues: number;
  html_url: string;
}

function timeAgo(iso: string): string {
  const diff = Date.now() - new Date(iso).getTime();
  const days = Math.floor(diff / 86_400_000);
  if (days === 0) return "today";
  if (days === 1) return "yesterday";
  if (days < 30) return `${days} days ago`;
  const months = Math.floor(days / 30);
  if (months < 12) return `${months} month${months > 1 ? "s" : ""} ago`;
  return `${Math.floor(months / 12)} year${Math.floor(months / 12) > 1 ? "s" : ""} ago`;
}

const LANG_COLORS: Record<string, string> = {
  TypeScript: "bg-blue-500",
  JavaScript: "bg-yellow-400",
  Python: "bg-green-500",
  Go: "bg-cyan-400",
  Rust: "bg-orange-500",
  Java: "bg-red-500",
  "C#": "bg-purple-500",
  "C++": "bg-pink-500",
  Ruby: "bg-red-400",
  PHP: "bg-indigo-400",
};

export default function ConnectPage() {
  const router = useRouter();
  const [repos, setRepos] = useState<GithubRepo[]>([]);
  const [filtered, setFiltered] = useState<GithubRepo[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [connecting, setConnecting] = useState<string | null>(null);

  const fetchRepos = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get<GithubRepo[]>("/github/repos");
      setRepos(data);
      setFiltered(data);
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ?? "";
      if (msg.includes("No GitHub token")) {
        setError("no_token");
      } else if (msg.includes("invalid or expired")) {
        setError("token_expired");
      } else {
        setError("unknown");
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchRepos();
  }, [fetchRepos]);

  useEffect(() => {
    const q = search.toLowerCase();
    setFiltered(
      q
        ? repos.filter(
            (r) =>
              r.full_name.toLowerCase().includes(q) ||
              r.description?.toLowerCase().includes(q) ||
              r.language?.toLowerCase().includes(q),
          )
        : repos,
    );
  }, [search, repos]);

  const handleAnalyze = async (repo: GithubRepo) => {
    setConnecting(repo.full_name);
    try {
      const { data } = await api.post("/repositories/connect", {
        owner: repo.owner,
        name: repo.name,
        branch: repo.default_branch,
      });
      router.push(`/dashboard/${data.repository.id}`);
    } catch (err: unknown) {
      const detail =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
        "Failed to connect repository.";
      alert(detail);
    } finally {
      setConnecting(null);
    }
  };

  // ── Error states ────────────────────────────────────────────────────────────
  if (!loading && (error === "no_token" || error === "token_expired")) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh] gap-6 text-center px-4">
        <div className="h-16 w-16 rounded-full bg-yellow-500/10 flex items-center justify-center">
          <AlertTriangle className="h-8 w-8 text-yellow-500" />
        </div>
        <div className="space-y-2 max-w-md">
          <h2 className="text-2xl font-bold">GitHub not connected</h2>
          <p className="text-muted-foreground">
            {error === "token_expired"
              ? "Your GitHub token has expired. Sign out and sign back in with GitHub to refresh it."
              : "CommitLens needs access to your GitHub account to list your repositories. Sign in with GitHub to continue."}
          </p>
        </div>
        <div className="flex gap-3">
          <Button variant="outline" asChild>
            <Link href="/dashboard">
              <ArrowLeft className="mr-2 h-4 w-4" />
              Back to dashboard
            </Link>
          </Button>
          <Button asChild>
            <Link href="/login">
              <GithubIcon className="mr-2 h-4 w-4" />
              Sign in with GitHub
            </Link>
          </Button>
        </div>
      </div>
    );
  }

  if (!loading && error === "unknown") {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh] gap-6 text-center px-4">
        <div className="h-16 w-16 rounded-full bg-destructive/10 flex items-center justify-center">
          <AlertTriangle className="h-8 w-8 text-destructive" />
        </div>
        <div className="space-y-2 max-w-md">
          <h2 className="text-2xl font-bold">Could not load repositories</h2>
          <p className="text-muted-foreground">
            Something went wrong while contacting GitHub. Check your connection and try again.
          </p>
        </div>
        <Button onClick={fetchRepos}>
          <RefreshCw className="mr-2 h-4 w-4" />
          Try again
        </Button>
      </div>
    );
  }

  // ── Main view ───────────────────────────────────────────────────────────────
  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Button variant="outline" size="sm" asChild>
          <Link href="/dashboard">
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back
          </Link>
        </Button>
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Select a Repository</h1>
          <p className="text-muted-foreground">
            Choose a GitHub repository to analyze with CommitLens.
          </p>
        </div>
      </div>

      {/* Search */}
      <div className="relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
        <Input
          placeholder="Search repositories by name, language or description…"
          className="pl-9"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          disabled={loading}
        />
      </div>

      {/* Count */}
      {!loading && (
        <p className="text-sm text-muted-foreground">
          {filtered.length === repos.length
            ? `${repos.length} repositories`
            : `${filtered.length} of ${repos.length} repositories`}
        </p>
      )}

      {/* Skeleton */}
      {loading && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 9 }).map((_, i) => (
            <Card key={i} className="animate-pulse">
              <CardHeader className="pb-2">
                <div className="h-4 bg-muted rounded w-3/4" />
                <div className="h-3 bg-muted rounded w-full mt-2" />
              </CardHeader>
              <CardContent>
                <div className="h-8 bg-muted rounded mt-4" />
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Empty search */}
      {!loading && filtered.length === 0 && repos.length > 0 && (
        <div className="text-center py-16 text-muted-foreground">
          No repositories match <span className="font-medium">"{search}"</span>.
        </div>
      )}

      {/* Repo grid */}
      {!loading && filtered.length > 0 && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {filtered.map((repo) => {
            const isConnecting = connecting === repo.full_name;
            const langColor = LANG_COLORS[repo.language] ?? "bg-gray-400";

            return (
              <Card
                key={repo.id}
                className="flex flex-col hover:border-primary/50 transition-colors"
              >
                <CardHeader className="pb-3">
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <div className="flex items-center gap-1.5 flex-wrap">
                        {repo.is_private ? (
                          <Lock className="h-3.5 w-3.5 text-muted-foreground shrink-0" />
                        ) : (
                          <GithubIcon className="h-3.5 w-3.5 text-muted-foreground shrink-0" />
                        )}
                        <CardTitle className="text-sm font-semibold truncate">
                          {repo.full_name}
                        </CardTitle>
                      </div>
                      {repo.description && (
                        <CardDescription className="line-clamp-2 mt-1 text-xs">
                          {repo.description}
                        </CardDescription>
                      )}
                    </div>
                    {repo.is_private && (
                      <Badge variant="secondary" className="text-xs shrink-0">
                        Private
                      </Badge>
                    )}
                  </div>
                </CardHeader>

                <CardContent className="mt-auto space-y-3">
                  {/* Metadata row */}
                  <div className="flex items-center gap-3 text-xs text-muted-foreground flex-wrap">
                    {repo.language && repo.language !== "Unknown" && (
                      <span className="flex items-center gap-1">
                        <span className={`h-2.5 w-2.5 rounded-full ${langColor}`} />
                        {repo.language}
                      </span>
                    )}
                    {repo.stars > 0 && (
                      <span className="flex items-center gap-1">
                        <Star className="h-3 w-3" />
                        {repo.stars.toLocaleString()}
                      </span>
                    )}
                    {repo.forks > 0 && (
                      <span className="flex items-center gap-1">
                        <GitFork className="h-3 w-3" />
                        {repo.forks.toLocaleString()}
                      </span>
                    )}
                    <span className="flex items-center gap-1 ml-auto">
                      <GitBranch className="h-3 w-3" />
                      {repo.default_branch}
                    </span>
                  </div>

                  <div className="text-xs text-muted-foreground">
                    Updated {timeAgo(repo.updated_at)}
                  </div>

                  {/* Analyze button */}
                  <Button
                    className="w-full"
                    size="sm"
                    disabled={!!connecting}
                    onClick={() => handleAnalyze(repo)}
                    aria-label={`Analyze ${repo.full_name}`}
                  >
                    {isConnecting ? (
                      <>
                        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                        Connecting…
                      </>
                    ) : (
                      "Analyze this repository"
                    )}
                  </Button>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
