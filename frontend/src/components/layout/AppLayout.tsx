"use client";

import { Sidebar } from "./Sidebar";
import { useParams, useRouter } from "next/navigation";
import { UserNav } from "./UserNav";
import { useEffect, useState } from "react";

export function AppLayout({ children }: { children: React.ReactNode }) {
  const params = useParams();
  const router = useRouter();
  const repoId = params.repoId as string | undefined;
  const [checkedSession, setCheckedSession] = useState(false);

  useEffect(() => {
    // Client-side guard only: the backend still authorizes every API call.
    const token = typeof window !== "undefined" ? localStorage.getItem("token") : null;
    if (!token) {
      router.replace("/login");
      return;
    }
    setCheckedSession(true);
  }, [router]);

  return (
    <div className="flex h-screen w-full overflow-hidden bg-background">
      <Sidebar repoId={repoId} />
      <div className="flex flex-1 flex-col">
        <header className="flex h-14 items-center justify-end border-b px-6 lg:h-14">
          <UserNav />
        </header>
        <main className="flex-1 overflow-auto p-6">
          {checkedSession ? children : null}
        </main>
      </div>
    </div>
  );
}
