"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import {
  CheckCircle2, AlertTriangle, Loader2, Eye, EyeOff,
  Sparkles, Save, Trash2, TestTube2, ArrowLeft,
  Bot, KeyRound, Shield, Mail, Zap,
} from "lucide-react";
import Link from "next/link";

// ── Types ────────────────────────────────────────────────────────────────────

interface AIConfig {
  active_provider: string;
  providers: {
    openai:    { configured: boolean; model: string };
    anthropic: { configured: boolean; model: string };
    deepseek:  { configured: boolean; model: string };
  };
  smtp: {
    configured: boolean;
    host: string;
    port: number;
    from_email: string;
  };
}

interface ProviderDef {
  key:         "openai" | "anthropic" | "deepseek";
  name:        string;
  logo:        string;
  color:       string;
  badge_color: string;
  placeholder: string;
  prefix:      string;
  model_field: string;
  default_model: string;
  docs_url:    string;
  description: string;
}

const PROVIDERS: ProviderDef[] = [
  {
    key:           "openai",
    name:          "OpenAI",
    logo:          "🤖",
    color:         "border-green-500/40 bg-green-500/5",
    badge_color:   "bg-green-500/15 text-green-400 border-green-500/30",
    placeholder:   "sk-proj-…",
    prefix:        "sk-",
    model_field:   "OPENAI_MODEL",
    default_model: "gpt-4o-mini",
    docs_url:      "https://platform.openai.com/api-keys",
    description:   "GPT-4o mini, GPT-4o, GPT-4 Turbo. Industry-standard models.",
  },
  {
    key:           "anthropic",
    name:          "Anthropic Claude",
    logo:          "🧠",
    color:         "border-orange-500/40 bg-orange-500/5",
    badge_color:   "bg-orange-500/15 text-orange-400 border-orange-500/30",
    placeholder:   "sk-ant-…",
    prefix:        "sk-ant-",
    model_field:   "ANTHROPIC_MODEL",
    default_model: "claude-3-haiku-20240307",
    docs_url:      "https://console.anthropic.com/settings/keys",
    description:   "Claude 3.5 Sonnet, Claude 3 Haiku. Excellent for code analysis.",
  },
  {
    key:           "deepseek",
    name:          "DeepSeek",
    logo:          "🔍",
    color:         "border-blue-500/40 bg-blue-500/5",
    badge_color:   "bg-blue-500/15 text-blue-400 border-blue-500/30",
    placeholder:   "sk-…",
    prefix:        "sk-",
    model_field:   "DEEPSEEK_MODEL",
    default_model: "deepseek-chat",
    docs_url:      "https://platform.deepseek.com/api_keys",
    description:   "DeepSeek Chat / Coder. Cost-efficient with strong code understanding.",
  },
];

// ── Helpers ───────────────────────────────────────────────────────────────────

function maskKey(key: string): string {
  if (!key || key.length < 10) return key;
  return key.slice(0, 7) + "•".repeat(Math.min(16, key.length - 10)) + key.slice(-4);
}

// ── Provider Card ─────────────────────────────────────────────────────────────

function ProviderCard({
  def,
  configured,
  active,
  onSave,
  onTest,
  onClear,
}: {
  def:        ProviderDef;
  configured: boolean;
  active:     boolean;
  onSave:     (key: string, model: string) => Promise<void>;
  onTest:     (provider: string) => Promise<{ ok: boolean; message: string }>;
  onClear:    (provider: string) => Promise<void>;
}) {
  const [apiKey,  setApiKey]  = useState("");
  const [model,   setModel]   = useState(def.default_model);
  const [show,    setShow]    = useState(false);
  const [saving,  setSaving]  = useState(false);
  const [testing, setTesting] = useState(false);
  const [clearing,setClearing]= useState(false);
  const [testResult, setTestResult] = useState<{ ok: boolean; message: string } | null>(null);
  const [expanded, setExpanded] = useState(false);

  const handleSave = async () => {
    if (!apiKey.trim()) return;
    setSaving(true);
    try { await onSave(apiKey.trim(), model.trim() || def.default_model); }
    finally { setSaving(false); setApiKey(""); }
  };

  const handleTest = async () => {
    setTesting(true);
    setTestResult(null);
    try { setTestResult(await onTest(def.key)); }
    finally { setTesting(false); }
  };

  const handleClear = async () => {
    setClearing(true);
    try { await onClear(def.key); }
    finally { setClearing(false); }
  };

  return (
    <div className={`rounded-xl border p-5 space-y-4 transition-all ${configured ? def.color : "border-border bg-muted/10"}`}>
      {/* Header */}
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <span className="text-2xl">{def.logo}</span>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h3 className="font-semibold">{def.name}</h3>
              {active && (
                <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${def.badge_color}`}>
                  ACTIVE
                </span>
              )}
              {configured && !active && (
                <span className="text-[10px] font-bold px-2 py-0.5 rounded-full border border-muted text-muted-foreground bg-muted/30">
                  CONFIGURED
                </span>
              )}
            </div>
            <p className="text-xs text-muted-foreground mt-0.5">{def.description}</p>
          </div>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          {configured && (
            <>
              <Button
                variant="outline"
                size="sm"
                onClick={handleTest}
                disabled={testing}
                className="h-7 text-xs"
              >
                {testing ? <Loader2 className="h-3 w-3 animate-spin" /> : <TestTube2 className="h-3 w-3" />}
                <span className="ml-1 hidden sm:inline">Test</span>
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={handleClear}
                disabled={clearing}
                className="h-7 text-xs text-muted-foreground hover:text-red-400"
              >
                {clearing ? <Loader2 className="h-3 w-3 animate-spin" /> : <Trash2 className="h-3 w-3" />}
              </Button>
            </>
          )}
          <Button
            variant="ghost"
            size="sm"
            className="h-7 text-xs"
            onClick={() => setExpanded(!expanded)}
          >
            {configured ? (expanded ? "Hide" : "Edit") : "Configure"}
          </Button>
        </div>
      </div>

      {/* Test result */}
      {testResult && (
        <div className={`flex items-center gap-2 rounded-md border p-2.5 text-xs
          ${testResult.ok
            ? "border-green-500/30 bg-green-500/10 text-green-400"
            : "border-red-500/30 bg-red-500/10 text-red-400"}`}
        >
          {testResult.ok
            ? <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
            : <AlertTriangle className="h-3.5 w-3.5 shrink-0" />}
          {testResult.message}
        </div>
      )}

      {/* Input form */}
      {(expanded || !configured) && (
        <div className="space-y-3 pt-1">
          <div className="space-y-1.5">
            <Label className="text-xs">
              API Key
              <a href={def.docs_url} target="_blank" rel="noopener noreferrer"
                className="ml-2 text-primary underline underline-offset-2 font-normal">
                Get key ↗
              </a>
            </Label>
            <div className="flex gap-2">
              <div className="relative flex-1">
                <Input
                  type={show ? "text" : "password"}
                  placeholder={def.placeholder}
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  className="pr-9 font-mono text-sm"
                  aria-label={`${def.name} API key`}
                />
                <button
                  type="button"
                  onClick={() => setShow(!show)}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                  aria-label={show ? "Hide key" : "Show key"}
                >
                  {show ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
                </button>
              </div>
            </div>
            {configured && (
              <p className="text-[10px] text-muted-foreground">
                Key already saved. Enter a new key above to replace it.
              </p>
            )}
          </div>

          <div className="space-y-1.5">
            <Label className="text-xs">Model</Label>
            <Input
              placeholder={def.default_model}
              value={model}
              onChange={(e) => setModel(e.target.value)}
              className="font-mono text-sm"
              aria-label={`${def.name} model`}
            />
          </div>

          <Button
            size="sm"
            className="w-full"
            onClick={handleSave}
            disabled={saving || !apiKey.trim()}
          >
            {saving
              ? <><Loader2 className="mr-2 h-3.5 w-3.5 animate-spin" />Saving…</>
              : <><Save className="mr-2 h-3.5 w-3.5" />Save key</>}
          </Button>
        </div>
      )}
    </div>
  );
}

// ── Main page ─────────────────────────────────────────────────────────────────

export default function SettingsPage() {
  const [config,  setConfig]  = useState<AIConfig | null>(null);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState("");
  const [saved,   setSaved]   = useState("");

  // SMTP state
  const [smtpHost,     setSmtpHost]     = useState("");
  const [smtpPort,     setSmtpPort]     = useState("587");
  const [smtpUser,     setSmtpUser]     = useState("");
  const [smtpPass,     setSmtpPass]     = useState("");
  const [smtpFrom,     setSmtpFrom]     = useState("");
  const [smtpSaving,   setSmtpSaving]   = useState(false);
  const [showSmtpPass, setShowSmtpPass] = useState(false);

  const fetchConfig = async () => {
    setLoading(true);
    try {
      const { data } = await api.get<AIConfig>("/settings/ai-config");
      setConfig(data);
      if (data.smtp.host) {
        setSmtpHost(data.smtp.host);
        setSmtpPort(String(data.smtp.port));
        setSmtpFrom(data.smtp.from_email);
        setSmtpUser(data.smtp.user ?? "");
      }
    } catch {
      setError("Could not load settings. Make sure the backend is running.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchConfig(); }, []);

  const saveKey = async (provider: string, apiKey: string, model: string) => {
    await api.post("/settings/ai-key", { provider, api_key: apiKey, model });
    setSaved(`${provider} key saved`);
    setTimeout(() => setSaved(""), 3000);
    await fetchConfig();
  };

  const testProvider = async (provider: string): Promise<{ ok: boolean; message: string }> => {
    try {
      const { data } = await api.post<{ ok: boolean; message: string }>("/settings/test-ai", { provider });
      return data;
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      return { ok: false, message: detail ?? "Test failed" };
    }
  };

  const clearKey = async (provider: string) => {
    await api.delete(`/settings/ai-key/${provider}`);
    setSaved(`${provider} key removed`);
    setTimeout(() => setSaved(""), 3000);
    await fetchConfig();
  };

  const saveSmtp = async () => {
    setSmtpSaving(true);
    try {
      await api.post("/settings/smtp", {
        host: smtpHost, port: parseInt(smtpPort, 10),
        user: smtpUser, password: smtpPass, from_email: smtpFrom,
      });
      setSaved("SMTP settings saved");
      setTimeout(() => setSaved(""), 3000);
      await fetchConfig();
    } finally {
      setSmtpSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-6 max-w-3xl">
        <div className="h-9 w-56 bg-muted rounded animate-pulse" />
        {[1,2,3].map(i => <div key={i} className="h-40 bg-muted rounded-xl animate-pulse" />)}
      </div>
    );
  }

  return (
    <div className="space-y-8 max-w-3xl">

      {/* Header */}
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div>
          <h1 className="text-3xl font-bold tracking-tight flex items-center gap-2">
            <Bot className="h-7 w-7 text-primary" />
            AI Settings
          </h1>
          <p className="text-muted-foreground mt-1">
            Configure your AI provider. CommitLens uses it for code analysis,
            risk scoring, email generation, and security review.
          </p>
        </div>
        <Button variant="outline" size="sm" asChild>
          <Link href="/dashboard"><ArrowLeft className="mr-2 h-4 w-4" />Dashboard</Link>
        </Button>
      </div>

      {/* Error */}
      {error && (
        <div className="rounded-md border border-red-500/30 bg-red-500/10 p-3 text-sm text-red-400 flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 shrink-0" />{error}
        </div>
      )}

      {/* Success toast */}
      {saved && (
        <div className="rounded-md border border-green-500/30 bg-green-500/10 p-3 text-sm text-green-400 flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 shrink-0" />{saved}
        </div>
      )}

      {/* Active provider banner */}
      {config && (
        <div className="rounded-xl border border-primary/20 bg-primary/5 p-4 flex items-center gap-3">
          <Zap className="h-5 w-5 text-primary shrink-0" />
          <div>
            <p className="text-sm font-semibold">
              Active provider:{" "}
              <span className="text-primary capitalize">{config.active_provider}</span>
            </p>
            <p className="text-xs text-muted-foreground">
              {config.active_provider === "mock"
                ? "No AI provider configured — using template responses. Add a key below to enable AI."
                : "This provider will be used for all AI features across CommitLens."}
            </p>
          </div>
        </div>
      )}

      {/* Provider cards */}
      <div className="space-y-4">
        <div className="flex items-center gap-2">
          <KeyRound className="h-4 w-4 text-muted-foreground" />
          <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wide">
            AI Providers
          </h2>
        </div>
        <p className="text-xs text-muted-foreground -mt-2">
          CommitLens uses whichever provider is configured first (DeepSeek → OpenAI → Anthropic).
          Keys are stored encrypted on the server — never in your browser.
        </p>

        {PROVIDERS.map((def) => (
          <ProviderCard
            key={def.key}
            def={def}
            configured={config?.providers[def.key]?.configured ?? false}
            active={config?.active_provider === def.key}
            onSave={(key, model) => saveKey(def.key, key, model)}
            onTest={testProvider}
            onClear={clearKey}
          />
        ))}
      </div>

      {/* SMTP section */}
      <div className="space-y-4">
        <div className="flex items-center gap-2">
          <Mail className="h-4 w-4 text-muted-foreground" />
          <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wide">
            SMTP Email (optional)
          </h2>
        </div>
        <p className="text-xs text-muted-foreground -mt-2">
          Configure SMTP to send Work Done emails directly from CommitLens.
          Works with Gmail, SendGrid, Mailgun, AWS SES, or any SMTP server.
        </p>

        <div className="rounded-xl border border-border bg-muted/10 p-5 space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label className="text-xs">SMTP Host</Label>
              <Input placeholder="smtp.gmail.com" value={smtpHost}
                onChange={e => setSmtpHost(e.target.value)} />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Port</Label>
              <Input placeholder="587" value={smtpPort}
                onChange={e => setSmtpPort(e.target.value)} />
            </div>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label className="text-xs">Username / Email</Label>
              <Input placeholder="you@gmail.com" value={smtpUser}
                onChange={e => setSmtpUser(e.target.value)} />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Password / App password</Label>
              <div className="relative">
                <Input
                  type={showSmtpPass ? "text" : "password"}
                  placeholder="••••••••••••"
                  value={smtpPass}
                  onChange={e => setSmtpPass(e.target.value)}
                  className="pr-9"
                />
                <button
                  type="button"
                  onClick={() => setShowSmtpPass(!showSmtpPass)}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                >
                  {showSmtpPass ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
                </button>
              </div>
            </div>
          </div>
          <div className="space-y-1.5">
            <Label className="text-xs">From address</Label>
            <Input placeholder="CommitLens <noreply@yourcompany.com>" value={smtpFrom}
              onChange={e => setSmtpFrom(e.target.value)} />
          </div>
          {config?.smtp.configured && (
            <div className="flex items-center gap-2 text-xs text-green-400">
              <CheckCircle2 className="h-3.5 w-3.5" /> SMTP configured
            </div>
          )}
          <Button size="sm" onClick={saveSmtp} disabled={smtpSaving || !smtpHost}>
            {smtpSaving
              ? <><Loader2 className="mr-2 h-3.5 w-3.5 animate-spin" />Saving…</>
              : <><Save className="mr-2 h-3.5 w-3.5" />Save SMTP settings</>}
          </Button>
        </div>
      </div>

      {/* Security note */}
      <div className="rounded-xl border border-border bg-muted/10 p-4 flex items-start gap-3 text-xs text-muted-foreground">
        <Shield className="h-4 w-4 shrink-0 mt-0.5 text-primary" />
        <p>
          API keys are encrypted with Fernet symmetric encryption before being stored in the database.
          They are never logged or returned to the browser after saving.
          Keys are only decrypted in-memory at the time of an AI API call.
        </p>
      </div>

    </div>
  );
}
