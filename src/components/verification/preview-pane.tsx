"use client";

import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ExternalLink, Minus, Plus, X } from "lucide-react";
import { adminExtraApi } from "@/lib/api/endpoints";
import { ErrorState, LoadingBlock } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";

const ZOOMS = [50, 75, 100, 150, 200, 300];

/** The redacted copy of one document beside its extracted values. Images zoom here; PDFs keep the
 *  browser viewer's own pages and zoom. */
export function PreviewPane({ documentId, label, onClose }: { documentId: number; label: string; onClose: () => void }) {
  const q = useQuery({ queryKey: ["admin", "document-file", documentId], queryFn: () => adminExtraApi.documentFile(documentId), gcTime: 0, staleTime: Infinity });
  const [url, setUrl] = useState<string | null>(null);
  const [zoom, setZoom] = useState(2);
  useEffect(() => {
    if (!q.data) return;
    const next = URL.createObjectURL(q.data);
    // eslint-disable-next-line react-hooks/set-state-in-effect -- the object URL lives exactly as long as this effect
    setUrl(next);
    return () => URL.revokeObjectURL(next);
  }, [q.data]);
  const image = q.data?.type.startsWith("image/");
  return (
    <Card as="section" aria-labelledby="preview-title">
      <CardHeader
        titleId="preview-title"
        title={`Preview: ${label}`}
        description="Redacted copy."
        actions={<Button size="sm" variant="ghost" icon={<X className="size-4" aria-hidden />} onClick={onClose}>Close preview</Button>}
      />
      <CardContent className="space-y-2">
        {q.isError ? (
          <ErrorState title="Could not load the document" error={q.error} onRetry={() => q.refetch()} />
        ) : !url ? (
          <LoadingBlock rows={6} label="Loading document" />
        ) : (
          <>
            <div className="flex flex-wrap items-center gap-2">
              {image && (
                <>
                  <Button size="sm" variant="secondary" aria-label="Zoom out" disabled={zoom === 0} onClick={() => setZoom((z) => z - 1)} icon={<Minus className="size-4" aria-hidden />} />
                  <span className="tabular text-sm text-muted" aria-live="polite">{ZOOMS[zoom]}%</span>
                  <Button size="sm" variant="secondary" aria-label="Zoom in" disabled={zoom === ZOOMS.length - 1} onClick={() => setZoom((z) => z + 1)} icon={<Plus className="size-4" aria-hidden />} />
                </>
              )}
              <a href={url} target="_blank" rel="noreferrer" className="ml-auto inline-flex min-h-9 items-center gap-1 text-sm text-primary hover:underline">
                <ExternalLink className="size-4" aria-hidden /> Open in a new tab
              </a>
            </div>
            <div className="max-h-[70vh] overflow-auto rounded-md border border-border bg-subtle" tabIndex={0} role="region" aria-label={`Scrollable preview of ${label}`}>
              {image ? (
                // eslint-disable-next-line @next/next/no-img-element -- a local blob URL, nothing to optimise
                <img src={url} alt={`Redacted copy of ${label}`} style={{ width: `${ZOOMS[zoom]}%`, maxWidth: "none" }} />
              ) : (
                <iframe src={url} title={`Redacted copy of ${label}`} className="h-[70vh] w-full" />
              )}
            </div>
          </>
        )}
      </CardContent>
    </Card>
  );
}
