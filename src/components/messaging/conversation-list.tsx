import { Avatar } from "@astryxdesign/core/Avatar";
import { Badge } from "@astryxdesign/core/Badge";
import { List, ListItem } from "@astryxdesign/core/List";
import type { Conversation } from "@/lib/api/types";
import { cn, formatRelativeTime, truncate } from "@/lib/utils";

/** Conversation rows, shared by the Messages page and the column beside an open thread. */
export function ConversationItems({ items, activeId, emptyPreview }: { items: Conversation[]; activeId?: string; emptyPreview?: string }) {
  return (
    <List hasDividers density="balanced">
      {items.map((c) => {
        const unread = c.unread_count ?? 0;
        const name = c.counterpart_name ?? `Conversation #${c.conv_id}`;
        // The API sends no preview for encrypted messages, so say so instead of "No messages yet".
        const preview = c.last_message ? truncate(c.last_message, 80) : c.last_message_at ? "Encrypted message" : emptyPreview;
        const at = c.last_message_at ?? c.created_at;
        return (
          <ListItem
            key={c.conv_id}
            href={`/dashboard/messages/${c.conv_id}`}
            isSelected={String(c.conv_id) === activeId}
            startContent={<span aria-hidden><Avatar name={name} size="md" tooltip={false} /></span>}
            label={
              <span className={cn("block truncate", unread ? "font-semibold" : "font-medium")}>
                {name}
                {!!unread && <span className="sr-only">, {unread} unread</span>}
              </span>
            }
            description={preview}
            endContent={
              <span className="flex flex-col items-end gap-1">
                {at && <span className="tabular text-xs text-muted">{formatRelativeTime(at)}</span>}
                {!!unread && <span aria-hidden><Badge variant="info" label={String(unread)} /></span>}
              </span>
            }
          />
        );
      })}
    </List>
  );
}
