import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Shield, Activity, GitCommit, PlayCircle } from "lucide-react";

export default function Home() {
  return (
    <div className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-50 w-full border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
        <div className="container flex h-16 items-center justify-between px-4 md:px-8 max-w-7xl mx-auto">
          <div className="flex items-center gap-2">
            <span className="text-xl font-bold tracking-tight">🔍 CommitLens</span>
          </div>
          <nav className="flex items-center gap-4">
            <Link href="/login" className="text-sm font-medium hover:underline underline-offset-4">
              Login
            </Link>
            <Button asChild size="sm">
              <Link href="/register">Get Started</Link>
            </Button>
          </nav>
        </div>
      </header>

      <main className="flex-1">
        <section className="w-full py-24 md:py-32 lg:py-40 flex items-center justify-center bg-gradient-to-b from-background to-muted/20 relative overflow-hidden">
          <div className="absolute inset-0 bg-grid-white/[0.02] bg-[size:30px_30px]" />
          <div className="container px-4 md:px-6 relative z-10 max-w-7xl mx-auto">
            <div className="flex flex-col items-center space-y-8 text-center">
              <div className="space-y-4 max-w-3xl">
                <h1 className="text-4xl font-extrabold tracking-tight sm:text-5xl md:text-6xl lg:text-7xl bg-clip-text text-transparent bg-gradient-to-r from-white to-gray-400">
                  AI-Powered GitHub Repository Risk Intelligence
                </h1>
                <p className="mx-auto max-w-[700px] text-muted-foreground md:text-xl/relaxed lg:text-base/relaxed xl:text-xl/relaxed mt-6">
                  Understand every change. Detect risk earlier. Ship with confidence.
                  CommitLens acts as an AI engineering investigator for your GitHub repositories.
                </p>
              </div>
              <div className="flex flex-col sm:flex-row gap-4 mt-8">
                <Button size="lg" className="h-12 px-8 text-base" asChild>
                  <Link href="/register">
                    Connect GitHub{" "}
                    <svg className="ml-2 h-5 w-5" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                      <path d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.531 1.032 1.531 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z" />
                    </svg>
                  </Link>
                </Button>
                <Button size="lg" variant="outline" className="h-12 px-8 text-base border-primary/20 hover:bg-primary/5" asChild>
                  <Link href="/demo">
                    Try Demo <PlayCircle className="ml-2 h-5 w-5 text-primary" />
                  </Link>
                </Button>
              </div>
            </div>
          </div>
        </section>

        <section className="w-full py-20 bg-background flex justify-center">
          <div className="container px-4 md:px-6 max-w-7xl mx-auto">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
              <div className="flex flex-col items-center text-center p-6 bg-muted/30 rounded-2xl border border-muted">
                <div className="h-14 w-14 rounded-full bg-primary/10 flex items-center justify-center mb-6">
                  <Shield className="h-7 w-7 text-primary" />
                </div>
                <h3 className="text-xl font-bold mb-3">Risk Scoring</h3>
                <p className="text-muted-foreground">
                  Every commit and PR receives an explainable AI risk score from 0 to 100 based on complexity, history, and size.
                </p>
              </div>
              <div className="flex flex-col items-center text-center p-6 bg-muted/30 rounded-2xl border border-muted">
                <div className="h-14 w-14 rounded-full bg-primary/10 flex items-center justify-center mb-6">
                  <Activity className="h-7 w-7 text-primary" />
                </div>
                <h3 className="text-xl font-bold mb-3">Code Hotspots</h3>
                <p className="text-muted-foreground">
                  Identify the most frequently changed, buggy, and complex files that deserve additional refactoring attention.
                </p>
              </div>
              <div className="flex flex-col items-center text-center p-6 bg-muted/30 rounded-2xl border border-muted">
                <div className="h-14 w-14 rounded-full bg-primary/10 flex items-center justify-center mb-6">
                  <GitCommit className="h-7 w-7 text-primary" />
                </div>
                <h3 className="text-xl font-bold mb-3">Agentic Insights</h3>
                <p className="text-muted-foreground">
                  Chat with an AI assistant that understands your repository's full history to investigate bugs faster.
                </p>
              </div>
            </div>
          </div>
        </section>
      </main>
      
      <footer className="border-t py-8 md:py-12 bg-muted/20">
        <div className="container flex flex-col md:flex-row items-center justify-between gap-4 px-4 md:px-8 max-w-7xl mx-auto text-center md:text-left">
          <div className="flex flex-col items-center md:items-start gap-1">
            <span className="font-semibold text-lg tracking-tight">CommitLens</span>
            <p className="text-sm text-muted-foreground">
              &copy; {new Date().getFullYear()} AI Engineering Intelligence.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}
