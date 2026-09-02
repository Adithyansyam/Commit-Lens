"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";

interface PR {
  id: string;
  github_pr_number: number;
  title: string;
  author_login: string;
  author_avatar: string;
  state: string;
  is_merged: boolean;
  review_count: number;
  risk_score: number;
  risk_level: string;
  created_at: string;
}

export default function PullRequestsPage() {
  const params = useParams();
  const router = useRouter();
  const repoId = params.repoId as string;

  const [prs, setPrs] = useState<PR[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchPRs = async () => {
      try {
        const response = await api.get(`/repositories/${repoId}/pull-requests`);
        setPrs(response.data.pull_requests);
      } catch (error: any) {
        if (error.response?.status === 401) {
          router.push("/login");
        }
        console.error("Failed to fetch PRs:", error);
      } finally {
        setLoading(false);
      }
    };
    fetchPRs();
  }, [repoId, router]);

  const getRiskBadgeVariant = (level: string) => {
    switch (level?.toLowerCase()) {
      case "critical": return "destructive";
      case "high": return "destructive";
      case "medium": return "default";
      case "low": return "secondary";
      default: return "outline";
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-3xl font-bold tracking-tight">Pull Requests</h2>
        <p className="text-muted-foreground mt-1">
          Review pull requests and their associated risk scores.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Recent Pull Requests</CardTitle>
          <CardDescription>A list of recent PRs with risk intelligence</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="rounded-md border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>PR #</TableHead>
                  <TableHead>Title</TableHead>
                  <TableHead>Author</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="text-right">Risk Score</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {loading ? (
                  <TableRow>
                    <TableCell colSpan={5} className="text-center h-24">Loading PRs...</TableCell>
                  </TableRow>
                ) : prs.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={5} className="text-center h-24">No pull requests found.</TableCell>
                  </TableRow>
                ) : (
                  prs.map((pr) => (
                    <TableRow key={pr.id}>
                      <TableCell className="font-mono">#{pr.github_pr_number}</TableCell>
                      <TableCell className="max-w-md truncate" title={pr.title}>
                        {pr.title}
                      </TableCell>
                      <TableCell>
                        <div className="flex items-center gap-2">
                          <Avatar className="h-6 w-6">
                            <AvatarImage src={pr.author_avatar} alt={pr.author_login} />
                            <AvatarFallback>{pr.author_login?.charAt(0)}</AvatarFallback>
                          </Avatar>
                          <span className="text-sm">{pr.author_login}</span>
                        </div>
                      </TableCell>
                      <TableCell>
                        <Badge variant={pr.is_merged ? "default" : pr.state === "closed" ? "destructive" : "secondary"}>
                          {pr.is_merged ? "Merged" : pr.state}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-right">
                        <Badge variant={getRiskBadgeVariant(pr.risk_level) as any} className="ml-auto">
                          {pr.risk_score} - {pr.risk_level}
                        </Badge>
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
