"use client";

import { useEffect, useState, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import {
  RadialBarChart, RadialBar, ResponsiveContainer,
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  BarChart, Bar, Cell,
} from "recharts";
import {
  ShieldAlert, AlertTriangle, AlertCircle, CheckCircle2,
  GitCommit, GitPullRequest, Flame, FileWarning, Bug,
  TrendingUp, TrendingDown, Minus, RefreshCw, Loader2,
  ArrowRight,
} from "lucide-react";
import Link from "next/link";

// ── Types ────────────────────────────────────────────────────────────────────

interface RepoData {
  id: string;
  full_name: string;
  description: string;
  language: string;
  is_demo: boolean;
  last_analyzed_at: string | null;
}

interface Metrics {
  health_score: number;
  risk_score: number;
  quality_score: number;
  risky_commit_count: number;
  suspicious_pr_count: number;
  code_smell_count: number;
  merge_conflict_count: number;
  active_devs: number;
}

interface Commit {
  id: string;
  short_sha: string;
  message: string;
  author_name: string;
  author_avatar: string;
  committed_at: string;
  risk_score: number;
  risk_level: string;
  is_bug_inducing: boolean;
  bug_confidence: string;
  ai_risk_explanation: string;
  files_changed: number;
  lines_added: number;
  lines_removed: number;
}

interface Hotspot {
  file_path: string;
  filename: string;
  risk_score: number;
  commit_count: number;
  bug_fix_count: number;
  contributor_count: number;
  conflict_count: number;
}

interface CodeSmell {
  id: string;
  file_path: string;
  smell_type: string;
  severity: string;
  description: string;
  suggestion: string;
  line_number: number | null;
}

interface Recommendation {
  id: string;
  priority: string;
  title: string;
  description: string;
  category: string;
  suggested_action: string;
}

interface TrendPoint {
  date: string;
  risk_score: number;
  commit_count: number;
  risky_commits: number;
}

// ── Risk helpers ──────────────────────────────────────────────────────────────

const RISK_CONFIG = {
  critical: { label: "Critical", color: "#ef4444", bg: "bg-red-500/10 border-red-500/30",   text: "text-red-400",    Icon: ShieldAlert },
  high:     { label: "High",     color: "#f97316", bg: "bg-orange-500/10 border-orange-500/30", text: "text-orange-400", Icon: AlertTriangle },
  medium:   { label: "Medium",   color: "#eab308", bg: "bg-yellow-500/10 border-yellow-500/30", text: "text-yellow-400", Icon: AlertCircle },
  low:      { label: "Low",      color: "#3b82f6", bg: "bg-blue-500/10 border-blue-500/30",  text: "text-blue-400",   Icon: CheckCircle2 },
  very_low: { label: "Very Low", color: "#22c55e", bg: "bg-green-500/10 border-green-500/30", text: "text-green-400", Icon: CheckCircle2 },
} as const;

type RiskLevel = keyof typeof RISK_CONFIG;

function riskLevel(score: number): RiskLevel {
  if (score >= 81) return "critical";
  if (score >= 61) return "high";
  if (score >= 41) return "medium";
  if (score >= 21) return "low";
  return "very_low";
}

function RiskBadge({ score }: { score: number }) {
  const level = riskLevel(score);
  const { label, text } = RISK_CONFIG[level];
  return (
    <span className={`inline-flex items-center gap-1 text-xs font-semibold ${text}`}>
      {score} · {label}
    </span>
  );
}

function ScoreGauge({ score, label }: { score: number; label: string }) {
  const level = riskLevel(score);
  const { color, text } = RISK_CONFIG[level];
  const data = [{ value: score, fill: color }, { value: 100 - score, fill: "transparent" }];

  return (
    <div className="flex flex-col items-center gap-1">
      <div className="relative h-32 w-32">
        <ResponsiveContainer width="100%" height="100%">
          <RadialBarChart
            innerRadius="70%"
            outerRadius="100%"
            data={data}
            startAngle={90}
            endAngle={-270}
            barSize={12}
          >
            <RadialBar dataKey="value" cornerRadius={6} background={{ fill: "hsl(var(--muted))" }} />
          </RadialBarChart>
        </ResponsiveContainer>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className={`text-3xl font-black ${text}`}>{score}</span>
          <span className="text-[10px] text-muted-foreground">/ 100</span>
        </div>
      </div>
      <span className="text-sm font-medium">{label}</span>
      <span className={`text-xs font-semibold ${text}`}>{RISK_CONFIG[level].label}</span>
    </div>
  );
}

function PriorityIcon({ priority }: { priority: string }) {
  const map: Record<string, { Icon: React.ElementType; cls: string }> = {
    critical: { Icon: ShieldAlert,   cls: "text-red-400" },
    high:     { Icon: AlertTriangle, cls: "text-orange-400" },
    medium:   { Icon: AlertCircle,   cls: "text-yellow-400" },
    low:      { Icon: CheckCircle2,  cls: "text-blue-400" },
  };
  const cfg = map[priority?.toLowerCase()] ?? map.low;
  return <cfg.Icon className={`h-4 w-4 shrink-0 ${cfg.cls}`} />;
}

function SmellSeverityDot({ severity }: { severity: string }) {
  const colors: Record<string, string> = {
    critical: "bg-red-500",
    major:    "bg-orange-500",
    minor:    "bg-yellow-500",
    info:     "bg-blue-500",
  };
  return <span className={`inline-block h-2 w-2 rounded-full ${colors[severity] ?? "bg-gray-400"}`} />;
}

// ── Main page ─────────────────────────────────────────────────────────────────

export default function RiskReportPage() {
  const params = useParams();
  const router = useRouter();
  const repoId = params.repoId as string;

  const [repo,    setRepo]    = useState<RepoData | null>(null);
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [commits, setCommits] = useState<Commit[]>([]);
  const [hotspots,setHotspots]= useState<Hotspot[]>([]);
  const [smells,  setSmells]  = useState<CodeSmell[]>([]);
  const [recs,    setRecs]    = useState<Recommendation[]>([]);
  const [trend,   setTrend]   = useState<TrendPoint[]>([]);
  const [loading, setLoading] = useState(true);
  const [reloading, setReloading] = useState(false);

  const fetchAll = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    else setReloading(true);
    try {
      const [repoRes, metricsRes, commitsRes, hotspotsRes, smellsRes, recsRes, trendRes] =
        await Promise.all([
          api.get(`/repositories/${repoId}`),
          api.get(`/repositories/${repoId}/metrics`),
          api.get(`/repositories/${repoId}/commits?limit=10&page=1`),
          api.get(`/repositories/${repoId}/hotspots`),
          api.get(`/repositories/${repoId}/code-smells`),
          api.get(`/repositories/${repoId}/recommendations`),
          api.get(`/repositories/${repoId}/risk-trend`),
        ]);

      setRepo(repoRes.data);
      setMetrics(metricsRes.data);
      setCommits(commitsRes.data.commits ?? []);
      setHotspots(hotspotsRes.data ?? []);
      setSmells(smellsRes.data ?? []);
      setRecs(recsRes.data ?? []);
      setTrend(trendRes.data ?? []);
    } catch (err: unknown) {
      if ((err as { response?: { status?: number } })?.response?.status === 401) {
        router.push("/login");
      }
    } finally {
      setLoading(false);
      setReloading(false);
    }
  }, [repoId, router]);

  useEffect(() => { fetchAll(); }, [fetchAll]);

  // ── Loading skeleton ──────────────────────────────────────────────────────
  if (loading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div className="space-y-2">
            <div className="h-8 w-64 bg-muted rounded animate-pulse" />
            <div className="h-4 w-48 bg-muted rounded animate-pulse" />
          </div>
        </div>
        <div className="grid gap-4 grid-cols-2 md:grid-cols-4">
          {[1,2,3,4].map(i => (
            <div key={i} className="h-36 rounded-xl bg-muted animate-pulse" />
          ))}
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          {[1,2].map(i => <div key={i} className="h-72 rounded-xl bg-muted animate-pulse" />)}
        </div>
      </div>
    );
  }

  if (!repo || !metrics) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[50vh] gap-4">
        <AlertTriangle className="h-10 w-10 text-muted-foreground" />
        <p className="text-muted-foreground">Could not load risk report.</p>
        <Button variant="outline" onClick={() => fetchAll()}>Try again</Button>
      </div>
    );
  }

  const overallLevel = riskLevel(metrics.risk_score);
  const { bg: overallBg, text: overallText, Icon: OverallIcon } = RISK_CONFIG[overallLevel];

  // Sort commits by risk score descending
  const topCommits = [...commits].sort((a, b) => (b.risk_score ?? 0) - (a.risk_score ?? 0)).slice(0, 5);
  const topHotspots = [...hotspots].sort((a, b) => b.risk_score - a.risk_score).slice(0, 6);
  const criticalSmells = smells.filter(s => s.severity === "critical" || s.severity === "major").slice(0, 5);
  const topRecs = [...recs].sort((a, b) => {
    const order = { critical: 0, high: 1, medium: 2, low: 3 };
    return (order[a.priority as keyof typeof order] ?? 4) - (order[b.priority as keyof typeof order] ?? 4);
  }).slice(0, 5);

  // Risk distribution for commits
  const riskDist = ["critical","high","medium","low","very_low"].map(lvl => ({
    name: RISK_CONFIG[lvl as RiskLevel].label,
    count: commits.filter(c => riskLevel(c.risk_score ?? 0) === lvl).length,
    color: RISK_CONFIG[lvl as RiskLevel].color,
  })).filter(d => d.count > 0);

  return (
    <div className="space-y-8 max-w-6xl">

      {/* ── Header ─────────────────────────────────────────────────── */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight flex items-center gap-2">
            <ShieldAlert className="h-7 w-7 text-primary" />
            Risk Report
          </h1>
          <p className="text-muted-foreground mt-1">
            {repo.full_name}
            {repo.language && (
              <span className="ml-2 text-xs font-medium text-primary">· {repo.language}</span>
            )}
            {repo.last_analyzed_at && (
              <span className="ml-2 text-xs text-muted-foreground/70">
                · analyzed {new Date(repo.last_analyzed_at).toLocaleDateString()}
              </span>
            )}
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => fetchAll(true)}
            disabled={reloading}
          >
            {reloading ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
            <span className="ml-2 hidden sm:inline">Refresh</span>
          </Button>
          <Button size="sm" asChild>
            <Link href={`/dashboard/${repoId}`}>
              <ArrowRight className="h-4 w-4 mr-1" />
              Full Dashboard
            </Link>
          </Button>
        </div>
      </div>

      {/* ── Overall risk banner ─────────────────────────────────────── */}
      <div className={`rounded-xl border p-5 ${overallBg} flex flex-wrap items-center gap-6`}>
        <div className="flex items-center gap-4">
          <OverallIcon className={`h-10 w-10 ${overallText}`} />
          <div>
            <div className="text-xs text-muted-foreground font-medium uppercase tracking-wide">
              Overall Repository Risk
            </div>
            <div className={`text-5xl font-black ${overallText}`}>
              {metrics.risk_score}
              <span className="text-2xl text-muted-foreground font-normal">/100</span>
            </div>
            <div className={`text-lg font-semibold ${overallText}`}>
              {RISK_CONFIG[overallLevel].label} Risk
            </div>
          </div>
        </div>
        <div className="flex flex-wrap gap-6 text-sm ml-auto">
          <Stat label="Risky Commits"  value={metrics.risky_commit_count}  Icon={GitCommit}      color="text-red-400" />
          <Stat label="Suspicious PRs" value={metrics.suspicious_pr_count} Icon={GitPullRequest}  color="text-orange-400" />
          <Stat label="Code Smells"    value={metrics.code_smell_count}    Icon={FileWarning}    color="text-yellow-400" />
          <Stat label="Conflicts"      value={metrics.merge_conflict_count} Icon={AlertTriangle}  color="text-pink-400" />
        </div>
      </div>

      {/* ── Score gauges ────────────────────────────────────────────── */}
      <div className="grid gap-4 grid-cols-2 md:grid-cols-4">
        <Card className="flex items-center justify-center py-4">
          <ScoreGauge score={Math.round(metrics.risk_score)}    label="Risk Score" />
        </Card>
        <Card className="flex items-center justify-center py-4">
          <ScoreGauge score={Math.round(metrics.health_score)}  label="Health Score" />
        </Card>
        <Card className="flex items-center justify-center py-4">
          <ScoreGauge score={Math.round(metrics.quality_score ?? 0)} label="Quality Score" />
        </Card>
        <Card className="flex flex-col items-center justify-center py-4 gap-2">
          <span className="text-4xl font-black text-primary">{metrics.active_devs}</span>
          <span className="text-sm font-medium">Active Devs</span>
          <span className="text-xs text-muted-foreground">Contributors</span>
        </Card>
      </div>

      {/* ── Trend + Risk distribution ───────────────────────────────── */}
      <div className="grid gap-4 md:grid-cols-5">
        {/* Trend chart */}
        <Card className="md:col-span-3">
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2">
              <TrendingUp className="h-4 w-4 text-primary" />
              Risk Trend — Last 90 Days
            </CardTitle>
            <CardDescription>Weekly risk score evolution</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={trend} margin={{ top: 4, right: 8, left: -20, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" opacity={0.15} />
                  <XAxis
                    dataKey="date"
                    tick={{ fontSize: 11, fill: "hsl(var(--muted-foreground))" }}
                    tickLine={false}
                    axisLine={false}
                    tickFormatter={(v) => {
                      const d = new Date(v);
                      return `${d.getMonth()+1}/${d.getDate()}`;
                    }}
                  />
                  <YAxis
                    domain={[0, 100]}
                    tick={{ fontSize: 11, fill: "hsl(var(--muted-foreground))" }}
                    tickLine={false}
                    axisLine={false}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "hsl(var(--background))",
                      borderColor: "hsl(var(--border))",
                      fontSize: 12,
                    }}
                    formatter={(v) => [`${v}/100`, "Risk Score"]}
                  />
                  <Line
                    type="monotone"
                    dataKey="risk_score"
                    stroke="#f97316"
                    strokeWidth={2.5}
                    dot={false}
                    activeDot={{ r: 5 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        {/* Risk distribution */}
        <Card className="md:col-span-2">
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2">
              <Bug className="h-4 w-4 text-primary" />
              Commit Risk Distribution
            </CardTitle>
            <CardDescription>By risk level</CardDescription>
          </CardHeader>
          <CardContent>
            {riskDist.length === 0 ? (
              <div className="flex items-center justify-center h-56 text-muted-foreground text-sm">
                No commit risk data yet
              </div>
            ) : (
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={riskDist} margin={{ top: 4, right: 8, left: -20, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" opacity={0.15} />
                    <XAxis
                      dataKey="name"
                      tick={{ fontSize: 11, fill: "hsl(var(--muted-foreground))" }}
                      tickLine={false}
                      axisLine={false}
                    />
                    <YAxis
                      tick={{ fontSize: 11, fill: "hsl(var(--muted-foreground))" }}
                      tickLine={false}
                      axisLine={false}
                      allowDecimals={false}
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "hsl(var(--background))",
                        borderColor: "hsl(var(--border))",
                        fontSize: 12,
                      }}
                      formatter={(v) => [v, "Commits"]}
                    />
                    <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                      {riskDist.map((entry, i) => (
                        <Cell key={i} fill={entry.color} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* ── Top Risky Commits ───────────────────────────────────────── */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2">
            <GitCommit className="h-4 w-4 text-primary" />
            Top Risky Commits
          </CardTitle>
          <CardDescription>
            Commits with the highest AI-assigned risk scores
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {topCommits.length === 0 ? (
            <p className="text-sm text-muted-foreground py-4 text-center">No commits analysed yet.</p>
          ) : (
            topCommits.map((c) => {
              const lvl = riskLevel(c.risk_score ?? 0);
              const { bg, text, color } = RISK_CONFIG[lvl];
              return (
                <div key={c.id} className={`rounded-lg border p-4 ${bg}`}>
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    {/* Left */}
                    <div className="flex items-start gap-3 min-w-0">
                      <Avatar className="h-7 w-7 shrink-0 mt-0.5">
                        <AvatarImage src={c.author_avatar} alt={c.author_name} />
                        <AvatarFallback>{c.author_name?.charAt(0)}</AvatarFallback>
                      </Avatar>
                      <div className="min-w-0">
                        <div className="flex items-center gap-2 flex-wrap">
                          <code className="text-xs bg-muted px-1.5 py-0.5 rounded font-mono">
                            {c.short_sha}
                          </code>
                          {c.is_bug_inducing && (
                            <Badge variant="destructive" className="text-[10px] px-1.5 py-0">
                              Bug risk · {c.bug_confidence}
                            </Badge>
                          )}
                        </div>
                        <p className="text-sm font-medium mt-1 truncate max-w-sm">
                          {c.message?.split("\n")[0]}
                        </p>
                        <p className="text-xs text-muted-foreground mt-0.5">
                          {c.author_name} ·{" "}
                          {new Date(c.committed_at).toLocaleDateString()} ·{" "}
                          {c.files_changed} files · +{c.lines_added} −{c.lines_removed}
                        </p>
                        {c.ai_risk_explanation && (
                          <p className="text-xs text-muted-foreground mt-1.5 italic max-w-lg line-clamp-2">
                            {c.ai_risk_explanation}
                          </p>
                        )}
                      </div>
                    </div>
                    {/* Score pill */}
                    <div
                      className="rounded-full px-3 py-1 text-xs font-bold shrink-0"
                      style={{ backgroundColor: color + "22", color }}
                    >
                      {c.risk_score?.toFixed(0) ?? "—"} / 100
                    </div>
                  </div>
                  {/* Mini risk bar */}
                  <div className="mt-3 h-1.5 rounded-full bg-muted overflow-hidden">
                    <div
                      className="h-full rounded-full transition-all"
                      style={{ width: `${c.risk_score ?? 0}%`, backgroundColor: color }}
                    />
                  </div>
                </div>
              );
            })
          )}
          <div className="pt-1">
            <Button variant="outline" size="sm" asChild>
              <Link href={`/dashboard/${repoId}/commits`}>
                View all commits <ArrowRight className="ml-1 h-3 w-3" />
              </Link>
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* ── Code Hotspots ──────────────────────────────────────────── */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2">
            <Flame className="h-4 w-4 text-primary" />
            Code Hotspots
          </CardTitle>
          <CardDescription>Files with the highest accumulated risk</CardDescription>
        </CardHeader>
        <CardContent>
          {topHotspots.length === 0 ? (
            <p className="text-sm text-muted-foreground py-4 text-center">No hotspot data yet.</p>
          ) : (
            <div className="space-y-2">
              {topHotspots.map((h) => {
                const lvl = riskLevel(h.risk_score);
                const { color, text } = RISK_CONFIG[lvl];
                return (
                  <div key={h.file_path} className="flex items-center gap-3">
                    <code className="text-xs text-muted-foreground font-mono truncate w-52 shrink-0">
                      {h.file_path}
                    </code>
                    <div className="flex-1 h-2 rounded-full bg-muted overflow-hidden">
                      <div
                        className="h-full rounded-full"
                        style={{ width: `${h.risk_score}%`, backgroundColor: color }}
                      />
                    </div>
                    <span className={`text-xs font-bold w-10 text-right shrink-0 ${text}`}>
                      {Math.round(h.risk_score)}
                    </span>
                    <span className="text-xs text-muted-foreground w-24 shrink-0">
                      {h.commit_count} commits · {h.bug_fix_count} fixes
                    </span>
                  </div>
                );
              })}
            </div>
          )}
          <div className="pt-3">
            <Button variant="outline" size="sm" asChild>
              <Link href={`/dashboard/${repoId}/hotspots`}>
                View hotspot map <ArrowRight className="ml-1 h-3 w-3" />
              </Link>
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* ── Code Smells + Recommendations side by side ─────────────── */}
      <div className="grid gap-4 md:grid-cols-2">

        {/* Code Smells */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="flex items-center gap-2">
              <FileWarning className="h-4 w-4 text-primary" />
              Critical Code Smells
            </CardTitle>
            <CardDescription>Major and critical severity issues</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {criticalSmells.length === 0 ? (
              <p className="text-sm text-muted-foreground py-4 text-center">
                No critical smells detected.
              </p>
            ) : (
              criticalSmells.map((s) => (
                <div key={s.id} className="rounded-md border border-border/50 p-3 space-y-1.5">
                  <div className="flex items-center gap-2">
                    <SmellSeverityDot severity={s.severity} />
                    <span className="text-sm font-medium">{s.smell_type}</span>
                    <Badge variant="secondary" className="ml-auto text-[10px] px-1.5 py-0">
                      {s.severity}
                    </Badge>
                  </div>
                  <code className="text-xs text-muted-foreground font-mono block truncate">
                    {s.file_path}{s.line_number ? `:${s.line_number}` : ""}
                  </code>
                  <p className="text-xs text-muted-foreground">{s.description}</p>
                  <p className="text-xs text-primary/80">→ {s.suggestion}</p>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        {/* Recommendations */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="flex items-center gap-2">
              <TrendingDown className="h-4 w-4 text-primary" />
              AI Recommendations
            </CardTitle>
            <CardDescription>Top actions to reduce repository risk</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {topRecs.length === 0 ? (
              <p className="text-sm text-muted-foreground py-4 text-center">
                No recommendations yet.
              </p>
            ) : (
              topRecs.map((r) => (
                <div key={r.id} className="rounded-md border border-border/50 p-3 space-y-1.5">
                  <div className="flex items-center gap-2">
                    <PriorityIcon priority={r.priority} />
                    <span className="text-sm font-medium">{r.title}</span>
                    <Badge variant="secondary" className="ml-auto text-[10px] px-1.5 py-0 capitalize">
                      {r.category}
                    </Badge>
                  </div>
                  <p className="text-xs text-muted-foreground">{r.description}</p>
                  {r.suggested_action && (
                    <p className="text-xs text-primary/80">→ {r.suggested_action}</p>
                  )}
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>

    </div>
  );
}

// ── Tiny stat cell ────────────────────────────────────────────────────────────

function Stat({
  label, value, Icon, color,
}: {
  label: string; value: number; Icon: React.ElementType; color: string;
}) {
  return (
    <div className="flex flex-col items-center gap-1 min-w-[70px]">
      <Icon className={`h-5 w-5 ${color}`} />
      <span className={`text-2xl font-bold ${color}`}>{value}</span>
      <span className="text-xs text-muted-foreground text-center">{label}</span>
    </div>
  );
}
