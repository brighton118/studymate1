import type { ReactNode } from "react";

export function ErrorMessage({ children }: { children: ReactNode }) {
  return <p className="rounded-md border border-coral/30 bg-coral/10 p-3 text-sm text-coral">{children}</p>;
}

export function LoadingMessage({ children }: { children: ReactNode }) {
  return <p className="rounded-lg border border-line bg-white p-5 text-muted">{children}</p>;
}
