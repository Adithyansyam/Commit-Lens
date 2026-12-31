"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { AlertTriangle, GitCommit, GitPullRequest, Activity, Users, FileWarning, ShieldAlert, ArrowRight } from "lucide-react";
import Link from "next/link";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

interface RepoMetrics {
  health_score: number;
  risk_score: number;
  risky_commit_count: number;
  suspicious_pr_count: number;
  code_smell_count: number;
  merge_conflict_count: number;
  active_devs: number;
}

interface RepoData {
  id: string;
  full_name: string;
  description: string;
  is_demo: boolean;
}

export default function RepositoryDashboard() {
  const params = useParams();
  const router = useRouter();
  const repoId = params.repoId as string;

  const [repo, setRepo] = useState<RepoData | null>(null);
  const [metrics, setMetrics] = useState<RepoMetrics | null>(null);
  const [trend, setTrend] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!repoId) return;

    const fetchData = async () => {
      try {
        const [repoRes, metricsRes, trendRes] = await Promise.all([
          api.get(`/repositories/${repoId}`),
          api.get(`/repositories/${repoId}/metrics`),
          api.get(`/repositories/${repoId}/risk-trend`)
        ]);

        setRepo(repoRes.data);
        setMetrics(metricsRes.data);
        setTrend(trendRes.data);
      } catch (error: any) {
        if (error.response?.status === 401) {
          router.push("/login");
        }
        console.error("Failed to fetch repository data:", error);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [repoId, router]);

  if (loading) {
    return <div className="flex items-center justify-center h-full">Loading...</div>;
  }

  if (!repo || !metrics) {
    return <div>Repository not found</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-3xl font-bold tracking-tight">{repo.full_name}</h2>
          <p className="text-muted-foreground mt-1">
            {repo.description || "Repository Overview"}
          </p>
        </div>
        {repo.is_demo && <Badge variant="secondary" className="text-lg py-1 px-3">Demo Mode</Badge>}
        <Button asChild>
          <Link href={`/dashboard/${repoId}/risk`}>
            <ShieldAlert className="mr-2 h-4 w-4" />
            View Risk Report
            <ArrowRight className="ml-2 h-4 w-4" />
          </Link>
        </Button>
      </div>

      {/* Top Metrics Row */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Health Score</CardTitle>
            <Activity className="h-4 w-4 text-green-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-500">{metrics.health_score} / 100</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Risk Score</CardTitle>
            <AlertTriangle className="h-4 w-4 text-orange-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-orange-500">{metrics.risk_score} / 100</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Risky Commits</CardTitle>
            <GitCommit className="h-4 w-4 text-red-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{metrics.risky_commit_count}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Suspicious PRs</CardTitle>
            <GitPullRequest className="h-4 w-4 text-yellow-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{metrics.suspicious_pr_count}</div>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-7">
        {/* Risk Trend Chart */}
        <Card className="col-span-4">
          <CardHeader>
            <CardTitle>Risk Trend (Last 90 Days)</CardTitle>
            <CardDescription>Historical risk score evaluation</CardDescription>
          </CardHeader>
          <CardContent className="pl-2">
            <div className="h-[300px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart
                  data={trend}
                  margin={{ top: 5, right: 30, left: 20, bottom: 5 }}
                >
                  <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                  <XAxis 
                    dataKey="date" 
                    stroke="#888888"
                    fontSize={12}
                    tickLine={false}
                    axisLine={false}
                    tickFormatter={(value) => {
                      const date = new Date(value);
                      return `${date.getMonth() + 1}/${date.getDate()}`;
                    }}
                  />
                  <YAxis 
                    stroke="#888888"
                    fontSize={12}
                    tickLine={false}
                    axisLine={false}
                    domain={[0, 100]}
                  />
                  <Tooltip 
                    contentStyle={{ backgroundColor: 'hsl(var(--background))', borderColor: 'hsl(var(--border))' }}
                    labelStyle={{ color: 'hsl(var(--foreground))' }}
                  />
                  <Line
                    type="monotone"
                    dataKey="risk_score"
                    stroke="#f97316"
                    strokeWidth={2}
                    activeDot={{ r: 8 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        {/* Secondary Stats */}
        <Card className="col-span-3">
          <CardHeader>
            <CardTitle>Code Quality Indicators</CardTitle>
            <CardDescription>Detected code smells and conflicts</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-8">
              <div className="flex items-center">
                <FileWarning className="mr-2 h-8 w-8 text-muted-foreground" />
                <div className="ml-4 space-y-1">
                  <p className="text-sm font-medium leading-none">Code Smells</p>
                  <p className="text-sm text-muted-foreground">
                    {metrics.code_smell_count} potential issues detected
                  </p>
                </div>
                <div className="ml-auto font-medium">{metrics.code_smell_count}</div>
              </div>
              <div className="flex items-center">
                <AlertTriangle className="mr-2 h-8 w-8 text-muted-foreground" />
                <div className="ml-4 space-y-1">
                  <p className="text-sm font-medium leading-none">Merge Conflicts</p>
                  <p className="text-sm text-muted-foreground">
                    {metrics.merge_conflict_count} recent conflict events
                  </p>
                </div>
                <div className="ml-auto font-medium">{metrics.merge_conflict_count}</div>
              </div>
              <div className="flex items-center">
                <Users className="mr-2 h-8 w-8 text-muted-foreground" />
                <div className="ml-4 space-y-1">
                  <p className="text-sm font-medium leading-none">Active Developers</p>
                  <p className="text-sm text-muted-foreground">
                    {metrics.active_devs} contributors recently active
                  </p>
                </div>
                <div className="ml-auto font-medium">{metrics.active_devs}</div>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
