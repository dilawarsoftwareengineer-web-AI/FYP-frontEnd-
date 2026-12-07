"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { engagementApi, type NotificationPreferences, type NotificationType } from "@/lib/api/endpoints";
import { errorMessage } from "@/lib/api/client";
import { QueryState } from "@/components/shared/states";
import { Card, CardContent, CardHeader } from "@/components/ui/card";

const LABELS: Record<NotificationType, { label: string; hint: string }> = {
  introduction: { label: "Introductions", hint: "Introduction requests and responses." },
  message: { label: "Messages", hint: "New chat messages." },
  review: { label: "Reviews", hint: "Moderation outcomes for reviews you wrote." },
  report: { label: "Reports", hint: "Outcomes of profile and review reports you submitted." },
  verification: { label: "Verification", hint: "Verification decisions and re-upload requests. Always on." },
};

/** In-app notification preferences (GET/PUT /api/notifications/preferences). */
export function NotificationPreferencesCard({ id }: { id?: string }) {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["notification-preferences"], queryFn: engagementApi.preferences });
  const save = useMutation({
    mutationFn: (disabled: NotificationType[]) => engagementApi.savePreferences(disabled),
    onSuccess: (d) => {
      qc.setQueryData<NotificationPreferences>(["notification-preferences"], d);
      toast.success("Notification preferences saved.");
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  return (
    <Card id={id} aria-labelledby="settings-notifications-title" className="scroll-mt-20">
      <CardHeader title="Notifications" titleId="settings-notifications-title" description="Choose which in-app notifications you receive." />
      <CardContent>
        <QueryState query={q} errorTitle="Could not load notification preferences">
          {(d) => (
            <fieldset disabled={save.isPending} className="space-y-3">
              <legend className="sr-only">Notification types</legend>
              {d.types.map((t) => (
                <label key={t.type} className="flex items-start gap-3 text-sm">
                  <input
                    type="checkbox"
                    className="mt-0.5 size-4 accent-[var(--color-primary)]"
                    checked={t.enabled}
                    disabled={!t.configurable}
                    onChange={(e) => {
                      const off = new Set(d.disabled_types);
                      if (e.target.checked) off.delete(t.type);
                      else off.add(t.type);
                      save.mutate([...off]);
                    }}
                  />
                  <span>
                    <span className="block font-medium text-ink">{LABELS[t.type]?.label ?? t.type}</span>
                    <span className="block text-muted">{LABELS[t.type]?.hint}</span>
                  </span>
                </label>
              ))}
            </fieldset>
          )}
        </QueryState>
      </CardContent>
    </Card>
  );
}
