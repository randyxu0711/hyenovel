import type { SearchHit } from "./api";

export function hitPath(h: SearchHit): string {
  if (!h.slug) return `/c/${encodeURIComponent(h.session ?? "")}`;
  const work = `/w/${encodeURIComponent(h.slug)}`;
  return h.session ? `${work}?s=${encodeURIComponent(h.session)}` : work;
}
