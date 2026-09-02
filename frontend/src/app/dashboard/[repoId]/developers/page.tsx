"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";

interface Developer {
  id: string;
  login: string;
  name: string;
  avatar_url: string;
  commit_count: number;
  pr_count: number;
  risky_commit_count: number;
  avg_risk_score: number;
}

export default function DevelopersPage() {
  const params = useParams();
  const router = useRouter();
  const repoId = params.repoId as string;

  const [devs, setDevs] = useState<Developer[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchDevs = async () => {
      try {
        const response = await api.get(`/repositories/${repoId}/developers`);
        setDevs(response.data);
      } catch (error: any) {
        if (error.response?.status === 401) {
          router.push("/login");
        }
        console.error("Failed to fetch developers:", error);
      } finally {
        setLoading(false);
      }
    };
    fetchDevs();
  }, [repoId, router]);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-3xl font-bold tracking-tight">Developers</h2>
        <p className="text-muted-foreground mt-1">
          Review developer activity and code risk metrics.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Team Activity</CardTitle>
          <CardDescription>Activity and risk metrics per developer</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="rounded-md border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Developer</TableHead>
                  <TableHead className="text-right">Commits</TableHead>
                  <TableHead className="text-right">Pull Requests</TableHead>
                  <TableHead className="text-right">Risky Commits</TableHead>
                  <TableHead className="text-right">Avg Risk Score</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {loading ? (
                  <TableRow>
                    <TableCell colSpan={5} className="text-center h-24">Loading developers...</TableCell>
                  </TableRow>
                ) : devs.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={5} className="text-center h-24">No developers found.</TableCell>
                  </TableRow>
                ) : (
                  devs.map((dev) => (
                    <TableRow key={dev.id}>
                      <TableCell>
                        <div className="flex items-center gap-3">
                          <Avatar className="h-8 w-8">
                            <AvatarImage src={dev.avatar_url} alt={dev.name} />
                            <AvatarFallback>{dev.login?.charAt(0)}</AvatarFallback>
                          </Avatar>
                          <div className="flex flex-col">
                            <span className="font-medium">{dev.name || dev.login}</span>
                            <span className="text-xs text-muted-foreground">@{dev.login}</span>
                          </div>
                        </div>
                      </TableCell>
                      <TableCell className="text-right">{dev.commit_count}</TableCell>
                      <TableCell className="text-right">{dev.pr_count}</TableCell>
                      <TableCell className="text-right">
                        <span className={dev.risky_commit_count > 5 ? "text-destructive font-medium" : ""}>
                          {dev.risky_commit_count}
                        </span>
                      </TableCell>
                      <TableCell className="text-right font-mono">
                        {dev.avg_risk_score}
                      </TableCell>
                    </TableRow>
                  ))
                )}
              </TableBody>
            </Table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
