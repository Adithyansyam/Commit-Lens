"use client";

import { useEffect, useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from "@/components/ui/dialog";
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
  CheckCircle2,
  Code2,
} from "lucide-react";
import Link from "next/link";
import { GithubIcon } from "@/components/icons/GithubIcon";

// ── Types ────────────────────────────────────────────────────────────────────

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

// ── Language catalogue ────────────────────────────────────────────────────────

const LANGUAGES = [
  { value: "TypeScript",  label: "TypeScript",   color: "bg-blue-500",    emoji: "🔷" },
  { value: "JavaScript",  label: "JavaScript",   color: "bg-yellow-400",  emoji: "🟨" },
  { value: "Python",      label: "Python",       color: "bg-green-500",   emoji: "🐍" },
  { value: "Go",          label: "Go",           color: "bg-cyan-400",    emoji: "🐹" },
  { value: "Rust",        label: "Rust",         color: "bg-orange-500",  emoji: "🦀" },
  { value: "Java",        label: "Java",         color: "bg-red-500",     emoji: "☕" },
  { value: "C#",          label: "C#",           color: "bg-purple-500",  emoji: "🔵" },
  { value: "C++",         label: "C++",          color: "bg-pink-500",    emoji: "⚡" },
  { value: "Ruby",        label: "Ruby",         color: "bg-red-400",     emoji: "💎" },
  { value: "PHP",         label: "PHP",          color: "bg-indigo-400",  emoji: "🐘" },
  { value: "Swift",       label: "Swift",        color: "bg-orange-400",  emoji: "🦅" },
  { value: "Kotlin",      label: "Kotlin",       color: "bg-violet-500",  emoji: "🎯" },
  { value: "Scala",       label: "Scala",        color: "bg-red-600",     emoji: "⚙️" },
  { value: "Dart",        label: "Dart",         color: "bg-teal-400",    emoji: "🎯" },
  { value: "Shell",       label: "Shell / Bash", color: "bg-gray-500",    emoji: "🐚" },
  { value: "HTML",        label: "HTML",         color: "bg-orange-600",  emoji: "🌐" },
  { value: "CSS",         label: "CSS",          color: "bg-blue-400",    emoji: "🎨" },
  { value: "SQL",         label: "SQL",          color: "bg-blue-700",    emoji: "🗄️" },
  { value: "Other",       label: "Other / Mixed","color": "bg-gray-400",  emoji: "📦" },
];

const LANG_COLOR_MAP: Record<string, string> = Object.fromEntries(
  LANGUAGES.map((l) => [l.value, l.color]),
);

// ── Helpers ───────────────────────────────────────────────────────────────────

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

function matchLang(raw: string | null | undefined): string {
  if (!raw) return "Other";
  const known = LANGUAGES.find(
    (l) => l.value.toLowerCase() === raw.toLowerCase(),
  );
  return known ? known.value : "Other";
}

// ── Language picker dialog ────────────────────────────────────────────────────

function LanguagePickerDialog({
  repo,
  open,
  onClose,
  onConfirm,
  connecting,
}: {
  repo: GithubRepo | null;
  open: boolean;
  onClose: () => void;
  onConfirm: (repo: GithubRepo, language: string) => void;
  connecting: boolean;
}) {
  const [selected, setSelected] = useState("Other");

  // Pre-select GitHub's detected language when the dialog opens
  useEffect(() => {
    if (repo) setSelected(matchLang(repo.language));
  }, [repo]);

  if (!repo) return null;

  return (
    <Dialog open={open} onOpenChange={(o) => { if (!o && !connecting) onClose(); }}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Code2 className="h-5 w-5 text-primary" />
            Confirm primary language
          </DialogTitle>
          <DialogDescription>
            CommitLens uses the primary language to tune its static analysis rules
            and risk scoring for{" "}
            <span className="font-medium text-foreground">{repo.full_name}</span>.
            GitHub detected{" "}
            <span className="font-medium text-foreground">
              {repo.language || "no language"}
            </span>
            . Confirm or change it below.
          </DialogDescription>
        </DialogHeader>

        {/* Language grid */}
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 max-h-72 overflow-y-auto pr-1 py-1">
          {LANGUAGES.map((lang) => {
            const isSelected = selected === lang.value;
            return (
              <button
                key={lang.value}
                onClick={() => setSelected(lang.value)}
                className={`
                  relative flex items-center gap-2.5 rounded-lg border px-3 py-2.5 text-sm
                  transition-all cursor-pointer text-left
                  ${isSelected
                    ? "border-primary bg-primary/10 text-foreground ring-1 ring-primary"
                    : "border-border bg-muted/20 text-muted-foreground hover:border-muted-foreground/40 hover:bg-muted/40 hover:text-foreground"
                  }
                `}
                aria-pressed={isSelected}
              >
                <span
                  className={`h-2.5 w-2.5 rounded-full shrink-0 ${lang.color}`}
                  aria-hidden="true"
                />
                <span className="font-medium truncate">{lang.label}</span>
                {isSelected && (
                  <CheckCircle2
                    className="ml-auto h-4 w-4 shrink-0 text-primary"
                    aria-hidden="true"
                  />
                )}
              </button>
            );
          })}
        </div>

        {/* Selected preview */}
        <div className="flex items-center gap-2 rounded-md border border-primary/20 bg-primary/5 px-3 py-2 text-sm">
          <span className="text-muted-foreground">Selected:</span>
          <span
            className={`h-2.5 w-2.5 rounded-full ${LANG_COLOR_MAP[selected] ?? "bg-gray-400"}`}
          />
          <span className="font-semibold text-foreground">{selected}</span>
        </div>

        <DialogFooter>
          <Button
            variant="outline"
            onClick={onClose}
            disabled={connecting}
          >
            Cancel
          </Button>
          <Button
            onClick={() => onConfirm(repo, selected)}
            disabled={connecting}
          >
            {connecting ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Connecting…
              </>
            ) : (
              <>
                <CheckCircle2 className="mr-2 h-4 w-4" />
                Start analysis
              </>
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ── Main page ─────────────────────────────────────────────────────────────────

export default function ConnectPage() {
  const router = useRouter();
  const [repos, setRepos] = useState<GithubRepo[]>([]);
  const [filtered, setFiltered] = useState<GithubRepo[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Dialog state
  const [dialogRepo, setDialogRepo] = useState<GithubRepo | null>(null);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [connecting, setConnecting] = useState(false);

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

  useEffect(() => { fetchRepos(); }, [fetchRepos]);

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

  // Opens the language dialog
  const handleCardClick = (repo: GithubRepo) => {
    setDialogRepo(repo);
    setDialogOpen(true);
  };

  // Called when the user confirms the language in the dialog
  const handleConfirm = async (repo: GithubRepo, language: string) => {
    setConnecting(true);
    try {
      const { data } = await api.post("/repositories/connect", {
        owner: repo.owner,
        name: repo.name,
        branch: repo.default_branch,
        language,                       // passed to the backend for analysis tuning
      });
      router.push(`/dashboard/${data.repository.id}/risk`);
    } catch (err: unknown) {
      const detail =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
        "Failed to connect repository.";
      alert(detail);
      setConnecting(false);
    }
  };

  const closeDialog = () => {
    setDialogOpen(false);
    setDialogRepo(null);
  };

  // ── Error states ──────────────────────────────────────────────────────────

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

  // ── Main view ─────────────────────────────────────────────────────────────

  return (
    <>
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
              Choose a GitHub repository to analyze. You'll confirm the primary language
              before the scan starts.
            </p>
          </div>
        </div>

        {/* Search */}
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search by name, language or description…"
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
            No repositories match{" "}
            <span className="font-medium">"{search}"</span>.
          </div>
        )}

        {/* Repo grid */}
        {!loading && filtered.length > 0 && (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {filtered.map((repo) => {
              const langColor = LANG_COLOR_MAP[repo.language] ?? "bg-gray-400";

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

                    <Button
                      className="w-full"
                      size="sm"
                      onClick={() => handleCardClick(repo)}
                      aria-label={`Select ${repo.full_name}`}
                    >
                      Select &amp; configure
                    </Button>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        )}
      </div>

      {/* Language picker dialog — rendered outside the grid so it's never clipped */}
      <LanguagePickerDialog
        repo={dialogRepo}
        open={dialogOpen}
        onClose={closeDialog}
        onConfirm={handleConfirm}
        connecting={connecting}
      />
    </>
  );
}
