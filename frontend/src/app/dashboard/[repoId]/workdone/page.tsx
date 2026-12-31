"use client";

import { useEffect, useState, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import {
  Dialog, DialogContent, DialogHeader, DialogTitle,
  DialogDescription, DialogFooter,
} from "@/components/ui/dialog";
import {
  GitCommit, GitPullRequest, GitMerge, Users, Code2,
  TrendingUp, AlertTriangle, Bug, RefreshCw, Loader2,
  ChevronLeft, ChevronRight, CalendarDays, Sparkles,
  Plus, Minus, FileCode2, ShieldAlert, CheckCircle2,
  Mail, Send, Copy, Check, Eye, FileText,
} from "lucide-react";

// ── Types ────────────────────────────────────────────────────────────────────

interface WorkStats {
  total_commits: number;
  total_lines_added: number;
  total_lines_removed: number;
  total_files_changed: number;
  prs_opened_today: number;
  prs_merged_today: number;
  avg_risk_score: number | null;
  max_risk_score: number | null;
  high_risk_commits: number;
  bug_inducing_commits: number;
  active_authors: number;
}

interface CommitItem {
  id: string;
  short_sha: string;
  message: string;
  message_summary: string;
  author_name: string;
  author_login: string;
  author_avatar: string;
  committed_at: string;
  files_changed: number;
  lines_added: number;
  lines_removed: number;
  risk_score: number | null;
  risk_level: string;
  is_bug_inducing: boolean;
  ai_summary: string;
}

interface PRItem {
  id: string;
  github_pr_number: number;
  title: string;
  author_login: string;
  author_avatar: string;
  state: string;
  is_merged: boolean;
  source_branch: string;
  target_branch: string;
  files_changed: number;
  lines_added: number;
  lines_removed: number;
  risk_score: number | null;
  risk_level: string;
}

interface AuthorItem {
  login: string | null;
  name: string;
  avatar: string | null;
  commits: number;
  lines_added: number;
  lines_removed: number;
  files_changed: number;
  risky_commits: number;
  avg_risk_score: number | null;
}

interface WorkDoneData {
  repository: string;
  language: string | null;
  date: string;
  is_today: boolean;
  stats: WorkStats;
  commits: CommitItem[];
  prs_opened: PRItem[];
  prs_merged: PRItem[];
  authors: AuthorItem[];
  bug_inducing: CommitItem[];
  digest: string;
}

// ── Risk helpers ──────────────────────────────────────────────────────────────

const RISK_COLORS: Record<string, { text: string; bg: string; bar: string }> = {
  critical: { text: "text-red-400",    bg: "bg-red-500/10 border-red-500/30",    bar: "#ef4444" },
  high:     { text: "text-orange-400", bg: "bg-orange-500/10 border-orange-500/30", bar: "#f97316" },
  medium:   { text: "text-yellow-400", bg: "bg-yellow-500/10 border-yellow-500/30", bar: "#eab308" },
  low:      { text: "text-blue-400",   bg: "bg-blue-500/10 border-blue-500/30",   bar: "#3b82f6" },
  very_low: { text: "text-green-400",  bg: "bg-green-500/10 border-green-500/30", bar: "#22c55e" },
  unknown:  { text: "text-muted-foreground", bg: "bg-muted/30 border-border",    bar: "#6b7280" },
};

function riskLevel(score: number | null): string {
  if (score === null) return "unknown";
  if (score >= 81) return "critical";
  if (score >= 61) return "high";
  if (score >= 41) return "medium";
  if (score >= 21) return "low";
  return "very_low";
}

function RiskPill({ score }: { score: number | null }) {
  const lvl = riskLevel(score);
  const { text } = RISK_COLORS[lvl];
  if (score === null) return null;
  return (
    <span className={`text-xs font-bold ${text}`}>
      {Math.round(score)}/100
    </span>
  );
}

function RiskBar({ score }: { score: number | null }) {
  const lvl = riskLevel(score);
  const { bar } = RISK_COLORS[lvl];
  return (
    <div className="h-1 w-full rounded-full bg-muted overflow-hidden">
      <div
        className="h-full rounded-full transition-all"
        style={{ width: `${score ?? 0}%`, backgroundColor: bar }}
      />
    </div>
  );
}

// ── Date navigation ───────────────────────────────────────────────────────────

function dateStr(d: Date) {
  return d.toISOString().slice(0, 10);
}

function formatDate(iso: string): string {
  const d = new Date(iso + "T00:00:00Z");
  return d.toLocaleDateString(undefined, { weekday: "long", year: "numeric", month: "long", day: "numeric" });
}

function formatTime(iso: string): string {
  return new Date(iso).toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
}

// ── Stat card ─────────────────────────────────────────────────────────────────

function StatCard({
  icon: Icon, label, value, sub, color = "text-foreground",
}: {
  icon: React.ElementType; label: string; value: string | number; sub?: string; color?: string;
}) {
  return (
    <Card>
      <CardContent className="pt-5 pb-4">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-xs text-muted-foreground font-medium">{label}</p>
            <p className={`text-2xl font-black mt-1 ${color}`}>{value}</p>
            {sub && <p className="text-xs text-muted-foreground mt-0.5">{sub}</p>}
          </div>
          <Icon className={`h-5 w-5 mt-1 ${color} opacity-80`} />
        </div>
      </CardContent>
    </Card>
  );
}

// ── Commit card ───────────────────────────────────────────────────────────────

function CommitCard({ c }: { c: CommitItem }) {
  const lvl = riskLevel(c.risk_score);
  const { bg } = RISK_COLORS[lvl];
  return (
    <div className={`rounded-lg border p-4 space-y-2 ${bg}`}>
      <div className="flex items-start gap-3">
        <Avatar className="h-7 w-7 shrink-0 mt-0.5">
          <AvatarImage src={c.author_avatar} alt={c.author_name} />
          <AvatarFallback>{c.author_name?.charAt(0)}</AvatarFallback>
        </Avatar>
        <div className="flex-1 min-w-0">
          <div className="flex flex-wrap items-center gap-2 mb-1">
            <code className="text-xs bg-background/70 px-1.5 py-0.5 rounded font-mono">
              {c.short_sha}
            </code>
            {c.is_bug_inducing && (
              <Badge variant="destructive" className="text-[10px] px-1.5 py-0 gap-1">
                <Bug className="h-2.5 w-2.5" /> Bug risk
              </Badge>
            )}
            <span className="text-xs text-muted-foreground ml-auto">{formatTime(c.committed_at)}</span>
          </div>
          <p className="text-sm font-medium line-clamp-2">
            {c.message_summary || c.message.split("\n")[0]}
          </p>
          <div className="flex flex-wrap items-center gap-3 mt-1.5 text-xs text-muted-foreground">
            <span>{c.author_name}</span>
            <span className="flex items-center gap-1">
              <FileCode2 className="h-3 w-3" /> {c.files_changed} files
            </span>
            <span className="flex items-center gap-1 text-green-400">
              <Plus className="h-3 w-3" />{c.lines_added}
            </span>
            <span className="flex items-center gap-1 text-red-400">
              <Minus className="h-3 w-3" />{c.lines_removed}
            </span>
            <RiskPill score={c.risk_score} />
          </div>
          {c.ai_summary && (
            <p className="text-xs text-muted-foreground mt-1.5 italic line-clamp-2">
              {c.ai_summary}
            </p>
          )}
        </div>
      </div>
      <RiskBar score={c.risk_score} />
    </div>
  );
}

// ── PR card ───────────────────────────────────────────────────────────────────

function PRCard({ p, variant }: { p: PRItem; variant: "opened" | "merged" }) {
  return (
    <div className="rounded-lg border border-border/60 p-3 flex items-start gap-3">
      <div className={`mt-0.5 rounded-full p-1 ${variant === "merged" ? "bg-purple-500/15" : "bg-green-500/15"}`}>
        {variant === "merged"
          ? <GitMerge className="h-3.5 w-3.5 text-purple-400" />
          : <GitPullRequest className="h-3.5 w-3.5 text-green-400" />
        }
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 flex-wrap">
          <span className="text-xs font-mono text-muted-foreground">#{p.github_pr_number}</span>
          <p className="text-sm font-medium truncate">{p.title}</p>
          <RiskPill score={p.risk_score} />
        </div>
        <div className="flex items-center gap-2 mt-1 text-xs text-muted-foreground">
          <span>{p.author_login}</span>
          <span>·</span>
          <code className="font-mono">{p.source_branch}</code>
          <span>→</span>
          <code className="font-mono">{p.target_branch}</code>
        </div>
      </div>
    </div>
  );
}

// ── Email types ────────────────────────────────────────────────────────────

interface EmailResult {
  subject: string;
  body_text: string;
  body_html: string;
  sent: boolean;
  send_error: string | null;
}

// ── Email dialog ────────────────────────────────────────────────────────────

function EmailDialog({
  open,
  onClose,
  repoId,
  date,
}: {
  open: boolean;
  onClose: () => void;
  repoId: string;
  date: string;
}) {
  const [recipientEmail, setRecipientEmail] = useState("");
  const [recipientName,  setRecipientName]  = useState("");
  const [generating, setGenerating] = useState(false);
  const [result,     setResult]     = useState<EmailResult | null>(null);
  const [tab,        setTab]        = useState<"preview" | "html" | "plain">("preview");
  const [copied,     setCopied]     = useState(false);
  const [error,      setError]      = useState("");

  // Reset when dialog opens
  useEffect(() => {
    if (open) { setResult(null); setError(""); setTab("preview"); }
  }, [open]);

  const handleGenerate = async () => {
    setGenerating(true);
    setError("");
    setResult(null);
    try {
      const { data } = await api.post<EmailResult>(
        `/workdone/${repoId}/email`,
        {
          date,
          recipient_email: recipientEmail.trim() || undefined,
          recipient_name:  recipientName.trim()  || undefined,
        },
      );
      setResult(data);
    } catch (err: unknown) {
      const detail =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setError(detail ?? "Failed to generate email. Please try again.");
    } finally {
      setGenerating(false);
    }
  };

  const copyText = async (text: string) => {
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <Dialog open={open} onOpenChange={(o) => { if (!o) onClose(); }}>
      <DialogContent className="sm:max-w-2xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Mail className="h-5 w-5 text-primary" />
            Generate Work Done Email
          </DialogTitle>
          <DialogDescription>
            CommitLens will analyze today's activity and compose a professional
            update email. Add a recipient to send it directly (requires SMTP config),
            or copy it manually.
          </DialogDescription>
        </DialogHeader>

        {!result ? (
          /* ── Input form ───────────────────────────────────────── */
          <div className="space-y-4 py-2">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="email-to">Recipient email</Label>
                <Input
                  id="email-to"
                  type="email"
                  placeholder="manager@company.com (optional)"
                  value={recipientEmail}
                  onChange={(e) => setRecipientEmail(e.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="email-name">Recipient name</Label>
                <Input
                  id="email-name"
                  placeholder="Alex (optional)"
                  value={recipientName}
                  onChange={(e) => setRecipientName(e.target.value)}
                />
              </div>
            </div>

            <div className="rounded-lg border border-primary/20 bg-primary/5 p-3 text-xs text-muted-foreground space-y-1">
              <p className="font-medium text-foreground">What CommitLens will generate:</p>
              <ul className="list-disc list-inside space-y-0.5 ml-1">
                <li>AI-written subject line and email body based on today's commits & PRs</li>
                <li>Risk score highlights and bug-risk warnings</li>
                <li>Styled HTML version + plain-text version</li>
                <li>Author activity breakdown</li>
              </ul>
            </div>

            {error && (
              <div className="rounded-md border border-red-500/30 bg-red-500/10 p-3 text-sm text-red-400 flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 shrink-0" />
                {error}
              </div>
            )}

            <DialogFooter>
              <Button variant="outline" onClick={onClose}>Cancel</Button>
              <Button onClick={handleGenerate} disabled={generating}>
                {generating ? (
                  <><Loader2 className="mr-2 h-4 w-4 animate-spin" />Generating…</>
                ) : (
                  <><Sparkles className="mr-2 h-4 w-4" />Generate email</>
                )}
              </Button>
            </DialogFooter>
          </div>
        ) : (
          /* ── Result view ──────────────────────────────────────── */
          <div className="space-y-4 py-2">

            {/* Subject line */}
            <div className="rounded-lg border border-border bg-muted/20 p-3">
              <p className="text-xs text-muted-foreground mb-1 font-medium">Subject</p>
              <p className="text-sm font-semibold">{result.subject}</p>
            </div>

            {/* Send status */}
            {result.sent ? (
              <div className="rounded-md border border-green-500/30 bg-green-500/10 p-3 text-sm text-green-400 flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 shrink-0" />
                Email sent successfully to {recipientEmail}
              </div>
            ) : result.send_error ? (
              <div className="rounded-md border border-yellow-500/30 bg-yellow-500/10 p-3 text-xs text-yellow-400 flex items-start gap-2">
                <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
                <span>{result.send_error}</span>
              </div>
            ) : null}

            {/* Tab switcher */}
            <div className="flex gap-1 p-1 rounded-lg bg-muted/30 border border-border w-fit">
              {(["preview", "plain", "html"] as const).map((t) => (
                <button
                  key={t}
                  onClick={() => setTab(t)}
                  className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors capitalize cursor-pointer
                    ${tab === t ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:text-foreground"}`}
                >
                  {t === "preview" && <Eye className="inline h-3 w-3 mr-1" />}
                  {t === "plain"   && <FileText className="inline h-3 w-3 mr-1" />}
                  {t === "html"    && <Code2 className="inline h-3 w-3 mr-1" />}
                  {t}
                </button>
              ))}
            </div>

            {/* Content panel */}
            <div className="rounded-lg border border-border overflow-hidden">
              {tab === "preview" && (
                <iframe
                  srcDoc={result.body_html}
                  title="Email preview"
                  className="w-full h-96 bg-white"
                  sandbox="allow-same-origin"
                />
              )}
              {tab === "plain" && (
                <textarea
                  readOnly
                  value={result.body_text}
                  className="w-full h-72 p-4 font-mono text-xs bg-muted/20 text-foreground resize-none focus:outline-none"
                />
              )}
              {tab === "html" && (
                <textarea
                  readOnly
                  value={result.body_html}
                  className="w-full h-72 p-4 font-mono text-xs bg-muted/20 text-foreground resize-none focus:outline-none"
                />
              )}
            </div>

            <DialogFooter className="gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => copyText(tab === "html" ? result.body_html : result.body_text)}
              >
                {copied ? (
                  <><Check className="mr-2 h-3.5 w-3.5" />Copied!</>
                ) : (
                  <><Copy className="mr-2 h-3.5 w-3.5" />Copy {tab === "html" ? "HTML" : "text"}</>
                )}
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setResult(null)}
              >
                ← Edit
              </Button>
              {!result.sent && recipientEmail && (
                <Button size="sm" onClick={handleGenerate} disabled={generating}>
                  <Send className="mr-2 h-3.5 w-3.5" />
                  Resend
                </Button>
              )}
            </DialogFooter>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}

// ── Main page ─────────────────────────────────────────────────────────────────

export default function WorkDonePage() {
  const params  = useParams();
  const router  = useRouter();
  const repoId  = params.repoId as string;

  const todayStr = dateStr(new Date());
  const [selectedDate, setSelectedDate] = useState(todayStr);
  const [data,    setData]    = useState<WorkDoneData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState("");
  const [emailOpen, setEmailOpen] = useState(false);

  const fetchData = useCallback(async (date: string) => {
    setLoading(true);
    setError("");
    try {
      const { data: res } = await api.get<WorkDoneData>(
        `/workdone/${repoId}?date=${date}`,
      );
      setData(res);
    } catch (err: unknown) {
      const status = (err as { response?: { status?: number } })?.response?.status;
      if (status === 401) { router.push("/login"); return; }
      setError("Could not load activity. Please try again.");
    } finally {
      setLoading(false);
    }
  }, [repoId, router]);

  useEffect(() => { fetchData(selectedDate); }, [fetchData, selectedDate]);

  function shiftDate(delta: number) {
    const d = new Date(selectedDate + "T00:00:00Z");
    d.setUTCDate(d.getUTCDate() + delta);
    const next = dateStr(d);
    if (next <= todayStr) setSelectedDate(next);
  }

  const isToday = selectedDate === todayStr;

  // ── Loading skeleton ──────────────────────────────────────────────────────
  if (loading) {
    return (
      <div className="space-y-6 max-w-4xl">
        <div className="h-9 w-72 bg-muted rounded animate-pulse" />
        <div className="grid gap-3 grid-cols-2 sm:grid-cols-4">
          {[1,2,3,4].map(i => <div key={i} className="h-24 bg-muted rounded-xl animate-pulse" />)}
        </div>
        <div className="h-28 bg-muted rounded-xl animate-pulse" />
        {[1,2,3].map(i => <div key={i} className="h-24 bg-muted rounded-xl animate-pulse" />)}
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[40vh] gap-4 text-center">
        <AlertTriangle className="h-10 w-10 text-muted-foreground" />
        <p className="text-muted-foreground">{error}</p>
        <Button variant="outline" onClick={() => fetchData(selectedDate)}>
          <RefreshCw className="h-4 w-4 mr-2" /> Retry
        </Button>
      </div>
    );
  }

  if (!data) return null;

  const { stats, commits, prs_opened, prs_merged, authors, bug_inducing, digest } = data;
  const hasActivity = stats.total_commits > 0 || stats.prs_opened_today > 0 || stats.prs_merged_today > 0;

  return (
    <div className="space-y-6 max-w-4xl">

      {/* ── Header ─────────────────────────────────────────────────── */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight flex items-center gap-2">
            <CalendarDays className="h-7 w-7 text-primary" />
            Work Done
          </h1>
          <p className="text-muted-foreground mt-1">
            {data.repository}
            {data.language && (
              <span className="ml-2 text-xs font-medium text-primary">· {data.language}</span>
            )}
          </p>
        </div>

        {/* Date navigator */}
        <div className="flex items-center gap-2 rounded-lg border border-border bg-muted/30 p-1">
          <Button variant="ghost" size="sm" className="h-7 w-7 p-0" onClick={() => shiftDate(-1)}>
            <ChevronLeft className="h-4 w-4" />
          </Button>
          <div className="text-sm font-medium px-2 min-w-[140px] text-center">
            {isToday ? (
              <span className="text-primary font-semibold">Today</span>
            ) : (
              <span>{new Date(selectedDate + "T00:00:00Z").toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" })}</span>
            )}
          </div>
          <Button
            variant="ghost"
            size="sm"
            className="h-7 w-7 p-0"
            onClick={() => shiftDate(1)}
            disabled={isToday}
          >
            <ChevronRight className="h-4 w-4" />
          </Button>
          {!isToday && (
            <Button variant="ghost" size="sm" className="h-7 text-xs px-2" onClick={() => setSelectedDate(todayStr)}>
              Today
            </Button>
          )}
          <Button
            variant="ghost"
            size="sm"
            className="h-7 w-7 p-0"
            onClick={() => fetchData(selectedDate)}
          >
            <RefreshCw className="h-4 w-4" />
          </Button>
        </div>
      </div>

      <p className="text-sm text-muted-foreground -mt-2">{formatDate(selectedDate)}</p>

      {/* ── No activity state ───────────────────────────────────────── */}
      {!hasActivity ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-20 gap-4 text-center">
            <CheckCircle2 className="h-12 w-12 text-muted-foreground" />
            <div>
              <p className="font-semibold">No activity on this day</p>
              <p className="text-sm text-muted-foreground mt-1">
                No commits or pull requests were recorded for{" "}
                <span className="font-medium">{data.repository}</span> on {selectedDate}.
              </p>
            </div>
          </CardContent>
        </Card>
      ) : (
        <>
          {/* ── Stats grid ─────────────────────────────────────────── */}
          <div className="grid gap-3 grid-cols-2 sm:grid-cols-4">
            <StatCard
              icon={GitCommit}
              label="Commits pushed"
              value={stats.total_commits}
              color="text-primary"
            />
            <StatCard
              icon={Code2}
              label="Lines changed"
              value={(stats.total_lines_added + stats.total_lines_removed).toLocaleString()}
              sub={`+${stats.total_lines_added.toLocaleString()} / -${stats.total_lines_removed.toLocaleString()}`}
            />
            <StatCard
              icon={GitPullRequest}
              label="PRs opened"
              value={stats.prs_opened_today}
              sub={`${stats.prs_merged_today} merged`}
              color="text-green-400"
            />
            <StatCard
              icon={ShieldAlert}
              label="Avg risk score"
              value={stats.avg_risk_score !== null ? `${stats.avg_risk_score}/100` : "—"}
              sub={stats.high_risk_commits > 0 ? `${stats.high_risk_commits} high risk` : "No high-risk commits"}
              color={stats.avg_risk_score !== null && stats.avg_risk_score >= 61 ? "text-orange-400" : "text-green-400"}
            />
          </div>

          <div className="grid gap-3 grid-cols-2 sm:grid-cols-4">
            <StatCard icon={FileCode2} label="Files changed"   value={stats.total_files_changed} />
            <StatCard icon={Users}     label="Active authors"  value={stats.active_authors} />
            <StatCard
              icon={Bug}
              label="Bug-risk commits"
              value={stats.bug_inducing_commits}
              color={stats.bug_inducing_commits > 0 ? "text-red-400" : "text-muted-foreground"}
            />
            <StatCard
              icon={TrendingUp}
              label="Max risk"
              value={stats.max_risk_score !== null ? `${stats.max_risk_score}/100` : "—"}
              color={stats.max_risk_score !== null && stats.max_risk_score >= 61 ? "text-orange-400" : "text-muted-foreground"}
            />
          </div>

          {/* ── AI Digest ──────────────────────────────────────────── */}
          <Card className="border-primary/20 bg-primary/5">
            <CardHeader className="pb-2">
              <CardTitle className="flex items-center gap-2 text-base">
                <Sparkles className="h-4 w-4 text-primary" />
                AI Summary
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm leading-relaxed text-foreground">{digest}</p>
            </CardContent>
          </Card>

          {/* ── Commits ────────────────────────────────────────────── */}
          {commits.length > 0 && (
            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="flex items-center gap-2">
                  <GitCommit className="h-4 w-4 text-primary" />
                  Commits · {commits.length}
                </CardTitle>
                <CardDescription>All commits pushed on this day, ordered by time</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                {commits.map((c) => <CommitCard key={c.id} c={c} />)}
              </CardContent>
            </Card>
          )}

          {/* ── Bug-inducing commits callout ────────────────────────── */}
          {bug_inducing.length > 0 && (
            <Card className="border-red-500/30 bg-red-500/5">
              <CardHeader className="pb-3">
                <CardTitle className="flex items-center gap-2 text-red-400">
                  <Bug className="h-4 w-4" />
                  Potential Bug-Inducing Commits · {bug_inducing.length}
                </CardTitle>
                <CardDescription>
                  These commits match patterns historically associated with bugs. Review carefully.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                {bug_inducing.map((c) => <CommitCard key={c.id} c={c} />)}
              </CardContent>
            </Card>
          )}

          {/* ── Pull Requests ───────────────────────────────────────── */}
          {(prs_opened.length > 0 || prs_merged.length > 0) && (
            <div className="grid gap-4 md:grid-cols-2">
              {prs_opened.length > 0 && (
                <Card>
                  <CardHeader className="pb-3">
                    <CardTitle className="flex items-center gap-2">
                      <GitPullRequest className="h-4 w-4 text-green-400" />
                      Opened · {prs_opened.length}
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-2">
                    {prs_opened.map((p) => <PRCard key={p.id} p={p} variant="opened" />)}
                  </CardContent>
                </Card>
              )}
              {prs_merged.length > 0 && (
                <Card>
                  <CardHeader className="pb-3">
                    <CardTitle className="flex items-center gap-2">
                      <GitMerge className="h-4 w-4 text-purple-400" />
                      Merged · {prs_merged.length}
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-2">
                    {prs_merged.map((p) => <PRCard key={p.id} p={p} variant="merged" />)}
                  </CardContent>
                </Card>
              )}
            </div>
          )}

          {/* ── Author breakdown ────────────────────────────────────── */}
          {authors.length > 0 && (
            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="flex items-center gap-2">
                  <Users className="h-4 w-4 text-primary" />
                  Authors · {authors.length}
                </CardTitle>
                <CardDescription>Contribution breakdown by developer</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                {authors.map((a) => (
                  <div key={a.login ?? a.name} className="flex items-center gap-3 p-3 rounded-lg border border-border/60">
                    <Avatar className="h-8 w-8 shrink-0">
                      <AvatarImage src={a.avatar ?? undefined} alt={a.name} />
                      <AvatarFallback>{a.name?.charAt(0)}</AvatarFallback>
                    </Avatar>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="text-sm font-semibold">{a.login ?? a.name}</span>
                        {a.risky_commits > 0 && (
                          <Badge variant="destructive" className="text-[10px] px-1.5 py-0">
                            {a.risky_commits} risky
                          </Badge>
                        )}
                      </div>
                      <div className="flex flex-wrap gap-3 mt-1 text-xs text-muted-foreground">
                        <span className="flex items-center gap-1">
                          <GitCommit className="h-3 w-3" /> {a.commits} commit{a.commits !== 1 ? "s" : ""}
                        </span>
                        <span className="flex items-center gap-1 text-green-400">
                          <Plus className="h-3 w-3" />{a.lines_added.toLocaleString()}
                        </span>
                        <span className="flex items-center gap-1 text-red-400">
                          <Minus className="h-3 w-3" />{a.lines_removed.toLocaleString()}
                        </span>
                        <span className="flex items-center gap-1">
                          <FileCode2 className="h-3 w-3" />{a.files_changed} files
                        </span>
                        {a.avg_risk_score !== null && (
                          <RiskPill score={a.avg_risk_score} />
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}
        </>
      )}
    </div>
  );
}
