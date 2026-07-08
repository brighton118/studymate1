"use client";

import { useEffect, useState } from "react";

import { RequireAuth } from "@/components/auth/RequireAuth";
import { DashboardHome } from "@/components/dashboard/DashboardHome";
import { ErrorMessage } from "@/components/ui/StatusMessage";
import { useAuth } from "@/hooks/useAuth";
import { getStats } from "@/lib/api/auth";
import { listNotes } from "@/lib/api/notes";
import { getErrorMessage } from "@/lib/errors";
import type { Note } from "@/types";

export default function DashboardPage() {
  const { token } = useAuth();
  const [notes, setNotes] = useState<Note[]>([]);
  const [totalAIOutputs, setTotalAIOutputs] = useState(0);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;
    Promise.all([listNotes(token), getStats(token)])
      .then(([notesResponse, stats]) => {
        setNotes(notesResponse.notes);
        setTotalAIOutputs(stats.total_ai_outputs);
      })
      .catch((err) => setError(getErrorMessage(err, "Could not load dashboard")));
  }, [token]);

  return (
    <RequireAuth>
      {error ? (
        <ErrorMessage>{error}</ErrorMessage>
      ) : (
        <DashboardHome notes={notes} totalAIOutputs={totalAIOutputs} />
      )}
    </RequireAuth>
  );
}
