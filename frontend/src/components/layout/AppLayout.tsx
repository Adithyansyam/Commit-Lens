"use client";

import { Sidebar } from "./Sidebar";
import { useParams } from "next/navigation";
import { UserNav } from "./UserNav"; // I'll create this

export function AppLayout({ children }: { children: React.ReactNode }) {
  const params = useParams();
  const repoId = params.repoId as string | undefined;

  return (
    <div className="flex h-screen w-full overflow-hidden bg-background">
      <Sidebar repoId={repoId} />
      <div className="flex flex-1 flex-col">
        <header className="flex h-14 items-center justify-end border-b px-6 lg:h-14">
          <UserNav />
        </header>
        <main className="flex-1 overflow-auto p-6">
          {children}
        </main>
      </div>
    </div>
  );
}
