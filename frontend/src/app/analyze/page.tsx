"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import {
  AlertTriangle,
  ShieldAlert,
  Bug,
  Flame,
  Zap,
  Info,
  Loader2,
  ClipboardPaste,
  Trash2,
  FileCode2,
  CheckCircle2,
} from "lucide-react";

// ── Types ────────────────────────────────────────────────────────────────────

interface CodeIssue {
  line: number | null;
  severity: "critical" | "high" | "medium" | "low" | "info";
  category: "security" | "bug" | "smell" | "performance" | "style";
  title: string;
  description: string;
  suggestion: string;
}

interface AnalysisResult {
  language: string;
  total_lines: number;
  issues: CodeIssue[];
  summary: string;
  score: number;
  grade: string;
}

// ── Constants ────────────────────────────────────────────────────────────────

const SEVERITY_CONFIG: Record<
  CodeIssue["severity"],
  { label: string; color: string; bg: string; Icon: React.ElementType }
> = {
  critical: { label: "Critical", color: "text-red-400",   bg: "bg-red-500/10 border-red-500/30",    Icon: ShieldAlert },
  high:     { label: "High",     color: "text-orange-400", bg: "bg-orange-500/10 border-orange-500/30", Icon: AlertTriangle },
  medium:   { label: "Medium",   color: "text-yellow-400", bg: "bg-yellow-500/10 border-yellow-500/30", Icon: Flame },
  low:      { label: "Low",      color: "text-blue-400",   bg: "bg-blue-500/10 border-blue-500/30",   Icon: Bug },
  info:     { label: "Info",     color: "text-muted-foreground", bg: "bg-muted/30 border-border",    Icon: Info },
};

const CATEGORY_CONFIG: Record<CodeIssue["category"], { label: string; Icon: React.ElementType }> = {
  security:    { label: "Security",    Icon: ShieldAlert },
  bug:         { label: "Bug",         Icon: Bug },
  smell:       { label: "Code Smell",  Icon: Flame },
  performance: { label: "Performance", Icon: Zap },
  style:       { label: "Style",       Icon: FileCode2 },
};

const GRADE_COLOR: Record<string, string> = {
  A: "text-green-400",
  B: "text-blue-400",
  C: "text-yellow-400",
  D: "text-orange-400",
  F: "text-red-400",
};

const PLACEHOLDER = `// Paste your code here — any language works.
// Example:

function getUserData(userId) {
  const query = "SELECT * FROM users WHERE id = " + userId;
  const result = db.execute(query);
  try {
    return JSON.parse(result);
  } catch (e) {}
}

const API_KEY = "sk-1234abcd5678efgh";
`;

const LANGUAGES = [
  "auto-detect", "typescript", "javascript", "python",
  "go", "rust", "java", "csharp", "ruby", "php", "sql", "bash",
];

// ── Component ────────────────────────────────────────────────────────────────

export default function AnalyzePage() {
  const [code, setCode] = useState("");
  const [filename, setFilename] = useState("");
  const [language, setLanguage] = useState("auto-detect");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [error, setError] = useState("");
  const [activeFilter, setActiveFilter] = useState<string>("all");

  const handleAnalyze = async () => {
    if (!code.trim()) return;
    setLoading(true);
    setError("");
    setResult(null);
    setActiveFilter("all");

    try {
      const { data } = await api.post<AnalysisResult>("/code/analyze", {
        code,
        filename: filename || undefined,
        language: language === "auto-detect" ? undefined : language,
      });
      setResult(data);
    } catch (err: unknown) {
      const detail =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setError(detail ?? "Analysis failed. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const filteredIssues = result
    ? activeFilter === "all"
      ? result.issues
      : result.issues.filter(
          (i) => i.severity === activeFilter || i.category === activeFilter,
        )
    : [];

  const counts = result
    ? result.issues.reduce<Record<string, number>>((acc, i) => {
        acc[i.severity] = (acc[i.severity] ?? 0) + 1;
        acc[i.category] = (acc[i.category] ?? 0) + 1;
        return acc;
      }, {})
    : {};

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight flex items-center gap-3">
          <FileCode2 className="h-8 w-8 text-primary" />
          Code Analyzer
        </h1>
        <p className="text-muted-foreground mt-1">
          Paste any code snippet. CommitLens scans for bugs, security vulnerabilities,
          code smells, and style issues using static analysis + AI.
        </p>
      </div>

      {/* Input panel */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex flex-wrap items-center gap-3">
            {/* Filename */}
            <input
              type="text"
              placeholder="filename.ts (optional)"
              value={filename}
              onChange={(e) => setFilename(e.target.value)}
              className="h-8 rounded-md border border-border bg-background px-3 text-sm
                         placeholder:text-muted-foreground focus:outline-none focus:ring-2
                         focus:ring-ring w-48"
              aria-label="Filename hint"
            />

            {/* Language picker */}
            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              className="h-8 rounded-md border border-border bg-background px-3 text-sm
                         focus:outline-none focus:ring-2 focus:ring-ring"
              aria-label="Language"
            >
              {LANGUAGES.map((l) => (
                <option key={l} value={l}>
                  {l === "auto-detect" ? "Auto-detect language" : l}
                </option>
              ))}
            </select>

            <div className="ml-auto flex gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => { setCode(""); setResult(null); setError(""); }}
                disabled={!code && !result}
                aria-label="Clear"
              >
                <Trash2 className="h-4 w-4" />
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={async () => {
                  try {
                    const text = await navigator.clipboard.readText();
                    setCode(text);
                  } catch {}
                }}
                aria-label="Paste from clipboard"
              >
                <ClipboardPaste className="h-4 w-4 mr-1" />
                Paste
              </Button>
              <Button
                size="sm"
                onClick={handleAnalyze}
                disabled={loading || !code.trim()}
              >
                {loading ? (
                  <><Loader2 className="h-4 w-4 animate-spin mr-1" /> Analyzing…</>
                ) : (
                  "Analyze code"
                )}
              </Button>
            </div>
          </div>
        </CardHeader>
        <CardContent className="pt-0">
          <textarea
            value={code}
            onChange={(e) => setCode(e.target.value)}
            placeholder={PLACEHOLDER}
            spellCheck={false}
            className="w-full h-72 resize-y rounded-md border border-border bg-muted/20
                       p-4 font-mono text-sm text-foreground placeholder:text-muted-foreground/50
                       focus:outline-none focus:ring-2 focus:ring-ring"
            aria-label="Code input"
          />
        </CardContent>
      </Card>

      {/* Error */}
      {error && (
        <div className="flex items-center gap-2 rounded-md border border-red-500/30
                        bg-red-500/10 p-4 text-red-400 text-sm">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          {error}
        </div>
      )}

      {/* Results */}
      {result && (
        <div className="space-y-5">
          {/* Score card row */}
          <div className="grid gap-4 grid-cols-2 sm:grid-cols-4">
            {/* Score */}
            <Card className="text-center py-4">
              <div className={`text-5xl font-black ${GRADE_COLOR[result.grade] ?? "text-foreground"}`}>
                {result.grade}
              </div>
              <div className="text-xs text-muted-foreground mt-1">Grade</div>
            </Card>
            <Card className="text-center py-4">
              <div className="text-4xl font-bold">{result.score}<span className="text-xl text-muted-foreground">/100</span></div>
              <div className="text-xs text-muted-foreground mt-1">Cleanliness score</div>
            </Card>
            <Card className="text-center py-4">
              <div className="text-4xl font-bold">{result.issues.length}</div>
              <div className="text-xs text-muted-foreground mt-1">Total issues</div>
            </Card>
            <Card className="text-center py-4">
              <div className="text-4xl font-bold">{result.total_lines}</div>
              <div className="text-xs text-muted-foreground mt-1">Lines · {result.language}</div>
            </Card>
          </div>

          {/* Summary */}
          <Card>
            <CardContent className="pt-4 text-sm text-muted-foreground leading-relaxed">
              {result.summary}
            </CardContent>
          </Card>

          {result.issues.length === 0 ? (
            <div className="flex flex-col items-center justify-center gap-3 py-16 text-center">
              <CheckCircle2 className="h-12 w-12 text-green-500" />
              <p className="text-lg font-semibold text-green-400">No issues found!</p>
              <p className="text-sm text-muted-foreground">
                The code passed all checks. Great work.
              </p>
            </div>
          ) : (
            <>
              {/* Filter bar */}
              <div className="flex flex-wrap gap-2">
                <FilterChip label="All" value="all" active={activeFilter} count={result.issues.length} onClick={setActiveFilter} />
                {(["critical","high","medium","low","info"] as const).map((s) =>
                  counts[s] ? (
                    <FilterChip key={s} label={SEVERITY_CONFIG[s].label} value={s}
                      active={activeFilter} count={counts[s]} onClick={setActiveFilter}
                      color={SEVERITY_CONFIG[s].color} />
                  ) : null
                )}
                <div className="h-px w-full sm:h-auto sm:w-px bg-border mx-1" />
                {(["security","bug","smell","performance","style"] as const).map((c) =>
                  counts[c] ? (
                    <FilterChip key={c} label={CATEGORY_CONFIG[c].label} value={c}
                      active={activeFilter} count={counts[c]} onClick={setActiveFilter} />
                  ) : null
                )}
              </div>

              {/* Issue list */}
              <div className="space-y-3">
                {filteredIssues.map((issue, idx) => (
                  <IssueCard key={idx} issue={issue} />
                ))}
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
}

// ── Sub-components ────────────────────────────────────────────────────────────

function FilterChip({
  label, value, active, count, onClick, color,
}: {
  label: string; value: string; active: string;
  count: number; onClick: (v: string) => void; color?: string;
}) {
  const isActive = active === value;
  return (
    <button
      onClick={() => onClick(value)}
      className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium
                  transition-colors cursor-pointer
                  ${isActive
                    ? "bg-primary text-primary-foreground border-primary"
                    : "border-border bg-muted/30 hover:bg-muted text-muted-foreground hover:text-foreground"
                  }`}
    >
      <span className={isActive ? "" : (color ?? "")}>{label}</span>
      <span className={`rounded-full px-1.5 py-0.5 text-[10px] font-bold
                        ${isActive ? "bg-white/20" : "bg-muted"}`}>
        {count}
      </span>
    </button>
  );
}

function IssueCard({ issue }: { issue: CodeIssue }) {
  const { label, color, bg, Icon } = SEVERITY_CONFIG[issue.severity];
  const cat = CATEGORY_CONFIG[issue.category];

  return (
    <div className={`rounded-lg border p-4 ${bg}`}>
      <div className="flex items-start gap-3">
        <Icon className={`h-5 w-5 mt-0.5 shrink-0 ${color}`} aria-hidden="true" />
        <div className="flex-1 min-w-0 space-y-1.5">
          {/* Title row */}
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-semibold text-sm">{issue.title}</span>
            <Badge variant="secondary" className="text-[10px] px-1.5 py-0">
              {cat.label}
            </Badge>
            <span className={`text-xs font-medium ${color}`}>{label}</span>
            {issue.line != null && (
              <span className="text-xs text-muted-foreground font-mono">
                line {issue.line}
              </span>
            )}
          </div>

          {/* Description */}
          <p className="text-sm text-muted-foreground">{issue.description}</p>

          {/* Suggestion */}
          <div className="flex items-start gap-1.5 rounded-md bg-background/50 border border-border/50 px-3 py-2">
            <span className="text-xs font-semibold text-primary shrink-0 mt-px">Fix:</span>
            <span className="text-xs text-foreground">{issue.suggestion}</span>
          </div>
        </div>
      </div>
    </div>
  );
}
