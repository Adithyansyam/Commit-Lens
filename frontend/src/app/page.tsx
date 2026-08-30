import Link from "next/link";
import { Button } from "@/components/ui/button";
import { ArrowRight, Github, Shield, Activity, GitCommit, PlayCircle } from "lucide-react";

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
                    Connect GitHub <Github className="ml-2 h-5 w-5" />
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
