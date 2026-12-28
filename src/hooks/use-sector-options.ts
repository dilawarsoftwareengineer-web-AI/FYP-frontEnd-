import { useQuery } from "@tanstack/react-query";
import { searchApi } from "@/lib/api/endpoints";
import { SECTORS } from "@/lib/validation";

/**
 * Sectors a filter can offer: the form's list plus any other sector actually stored on a business.
 * Without the second part, a business saved with its own sector wording could never be filtered to.
 */
export function useSectorOptions(): { value: string; label: string }[] {
  const stored = useQuery({ queryKey: ["search-sectors"], queryFn: searchApi.sectors, staleTime: 60_000 }).data ?? [];
  const extra = stored.filter((s) => s && !SECTORS.includes(s));
  return [...SECTORS, ...extra].map((s) => ({ value: s, label: s }));
}
