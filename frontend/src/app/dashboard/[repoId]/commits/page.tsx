"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";

interface Commit {
  id: string;
  sha: string;
  short_sha: string;
  message: string;
  author_name: string;
  author_avatar: string;
  committed_at: string;
  risk_score: number;
  risk_level: string;
}

export default function CommitsPage() {
  const params = useParams();
  const router = useRouter();
  const repoId = params.repoId as string;

  const [commits, setCommits] = useState<Commit[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchCommits = async () => {
      try {
        const response = await api.get(`/repositories/${repoId}/commits`);
        setCommits(response.data.commits);
      } catch (error: any) {
        if (error.response?.status === 401) {
          router.push("/login");
        }
        console.error("Failed to fetch commits:", error);
      } finally {
        setLoading(false);
      }
    };
    fetchCommits();
  }, [repoId, router]);

  const getRiskBadgeVariant = (level: string) => {
    switch (level?.toLowerCase()) {
      case "critical": return "destructive";
      case "high": return "destructive";
      case "medium": return "default"; // we could use a custom orange variant
      case "low": return "secondary";
      default: return "outline";
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-3xl font-bold tracking-tight">Commits Analysis</h2>
        <p className="text-muted-foreground mt-1">
          Review recent commits and their AI-assigned risk scores.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Recent Commits</CardTitle>
          <CardDescription>A list of recent commits with risk intelligence</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="rounded-md border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Commit</TableHead>
                  <TableHead>Message</TableHead>
                  <TableHead>Author</TableHead>
                  <TableHead>Date</TableHead>
                  <TableHead className="text-right">Risk Score</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {loading ? (
                  <TableRow>
                    <TableCell colSpan={5} className="text-center h-24">Loading commits...</TableCell>
                  </TableRow>
                ) : commits.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={5} className="text-center h-24">No commits found.</TableCell>
                  </TableRow>
                ) : (
                  commits.map((commit) => (
                    <TableRow key={commit.id}>
                      <TableCell className="font-mono">{commit.short_sha}</TableCell>
                      <TableCell className="max-w-md truncate" title={commit.message}>
                        {commit.message.split("\n")[0]}
                      </TableCell>
                      <TableCell>
                        <div className="flex items-center gap-2">
                          <Avatar className="h-6 w-6">
                            <AvatarImage src={commit.author_avatar} alt={commit.author_name} />
                            <AvatarFallback>{commit.author_name?.charAt(0)}</AvatarFallback>
                          </Avatar>
                          <span className="text-sm">{commit.author_name}</span>
                        </div>
                      </TableCell>
                      <TableCell>
                        {new Date(commit.committed_at).toLocaleDateString()}
                      </TableCell>
                      <TableCell className="text-right">
                        <Badge variant={getRiskBadgeVariant(commit.risk_level) as any} className="ml-auto">
                          {commit.risk_score} - {commit.risk_level}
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
