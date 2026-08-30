"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { PlusCircle, Activity, GitCommit, GitPullRequest } from "lucide-react";
import { useRouter } from "next/navigation";

interface Repository {
  id: string;
  full_name: string;
  description: string;
  language: string;
  health_score: number;
  commit_count: number;
  pr_count: number;
  is_demo: boolean;
}

export default function DashboardPage() {
  const router = useRouter();
  const [repositories, setRepositories] = useState<Repository[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchRepos = async () => {
      try {
        const response = await api.get("/repositories");
        setRepositories(response.data);
      } catch (error: any) {
        if (error.response?.status === 401) {
          router.push("/login");
        }
        console.error("Failed to fetch repositories:", error);
      } finally {
        setLoading(false);
      }
    };

    fetchRepos();
  }, [router]);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-3xl font-bold tracking-tight">Repositories</h2>
          <p className="text-muted-foreground">
            Manage and analyze your connected GitHub repositories.
          </p>
        </div>
        <Button asChild>
          <Link href="/connect">
            <PlusCircle className="mr-2 h-4 w-4" />
            Connect Repository
          </Link>
        </Button>
      </div>

      {loading ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <Card key={i} className="animate-pulse bg-muted/20">
              <CardHeader className="h-32" />
              <CardContent className="h-16" />
            </Card>
          ))}
        </div>
      ) : repositories.length === 0 ? (
        <Card className="flex flex-col items-center justify-center p-12 text-center">
          <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-full bg-primary/10">
            <Activity className="h-10 w-10 text-primary" />
          </div>
          <h3 className="mt-4 text-xl font-bold">No repositories connected</h3>
          <p className="mb-4 mt-2 text-sm text-muted-foreground max-w-sm">
            Get started by connecting a GitHub repository or try our demo repository with pre-populated data.
          </p>
          <div className="flex gap-4">
            <Button asChild>
              <Link href="/connect">Connect Repository</Link>
            </Button>
            <Button variant="outline" onClick={async () => {
              try {
                await api.post("/demo/connect");
                window.location.reload();
              } catch (e) {
                console.error(e);
              }
            }}>
              Try Demo Data
            </Button>
          </div>
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {repositories.map((repo) => (
            <Link key={repo.id} href={`/dashboard/${repo.id}`}>
              <Card className="hover:border-primary/50 transition-colors cursor-pointer h-full flex flex-col">
                <CardHeader>
                  <div className="flex items-start justify-between">
                    <div>
                      <CardTitle className="text-xl">{repo.full_name}</CardTitle>
                      <CardDescription className="line-clamp-2 mt-2">
                        {repo.description || "No description provided."}
                      </CardDescription>
                    </div>
                    {repo.is_demo && <Badge variant="secondary">Demo</Badge>}
                  </div>
                </CardHeader>
                <CardContent className="mt-auto">
                  <div className="flex items-center justify-between text-sm text-muted-foreground mt-4 pt-4 border-t">
                    <div className="flex items-center gap-1">
                      <div className="h-3 w-3 rounded-full bg-blue-500" />
                      {repo.language || "Unknown"}
                    </div>
                    <div className="flex items-center gap-4">
                      <span className="flex items-center gap-1">
                        <GitCommit className="h-4 w-4" /> {repo.commit_count || 0}
                      </span>
                      <span className="flex items-center gap-1">
                        <GitPullRequest className="h-4 w-4" /> {repo.pr_count || 0}
                      </span>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
