"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import { AIWorkspace } from "@/components/ai/AIWorkspace";
import { RequireAuth } from "@/components/auth/RequireAuth";
import { ErrorMessage, LoadingMessage } from "@/components/ui/StatusMessage";
import { useAuth } from "@/hooks/useAuth";
import { listAIOutputs } from "@/lib/api/ai";
import { getNote } from "@/lib/api/notes";
import { getErrorMessage } from "@/lib/errors";
import type { AIOutput, Note } from "@/types";

export default function NoteWorkspacePage() {
  const params = useParams<{ id: string }>();
  const { token } = useAuth();
  const [note, setNote] = useState<Note | null>(null);
  const [outputs, setOutputs] = useState<AIOutput[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token || !params.id) return;
    setLoading(true);
    Promise.all([getNote(token, params.id), listAIOutputs(token, params.id)])
      .then(([loadedNote, loadedOutputs]) => {
        setNote(loadedNote);
        setOutputs(loadedOutputs);
      })
      .catch((err) => setError(getErrorMessage(err, "Could not load workspace")))
      .finally(() => setLoading(false));
  }, [params.id, token]);

  return (
    <RequireAuth>
      {loading ? <LoadingMessage>Loading note workspace...</LoadingMessage> : null}
      {error ? <ErrorMessage>{error}</ErrorMessage> : null}
      {!loading && note && token ? <AIWorkspace note={note} initialOutputs={outputs} token={token} /> : null}
    </RequireAuth>
  );
}
