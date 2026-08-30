"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

interface Hotspot {
  file_path: string;
  filename: string;
  risk_score: number;
  commit_count: number;
  bug_fix_count: number;
}

export default function HotspotsPage() {
  const params = useParams();
  const router = useRouter();
  const repoId = params.repoId as string;

  const [hotspots, setHotspots] = useState<Hotspot[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchHotspots = async () => {
      try {
        const response = await api.get(`/repositories/${repoId}/hotspots`);
        setHotspots(response.data);
      } catch (error: any) {
        if (error.response?.status === 401) {
          router.push("/login");
        }
        console.error("Failed to fetch hotspots:", error);
      } finally {
        setLoading(false);
      }
    };
    fetchHotspots();
  }, [repoId, router]);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-3xl font-bold tracking-tight">Code Hotspots</h2>
        <p className="text-muted-foreground mt-1">
          Identify frequently modified files with high historical risk.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Top Hotspots</CardTitle>
          <CardDescription>Files ranked by their overall risk score</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="h-[500px] w-full">
            {loading ? (
              <div className="flex items-center justify-center h-full">Loading hotspots...</div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={hotspots}
                  layout="vertical"
                  margin={{ top: 5, right: 30, left: 100, bottom: 5 }}
                >
                  <CartesianGrid strokeDasharray="3 3" opacity={0.2} horizontal={false} />
                  <XAxis type="number" domain={[0, 100]} />
                  <YAxis 
                    type="category" 
                    dataKey="filename" 
                    width={150}
                    tick={{ fontSize: 12 }}
                  />
                  <Tooltip 
                    contentStyle={{ backgroundColor: 'hsl(var(--background))', borderColor: 'hsl(var(--border))' }}
                  />
                  <Bar dataKey="risk_score" fill="#ef4444" radius={[0, 4, 4, 0]} name="Risk Score" />
                  <Bar dataKey="commit_count" fill="#3b82f6" radius={[0, 4, 4, 0]} name="Commits" />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
