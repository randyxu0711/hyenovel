import { useEffect, useRef, useState, type ReactNode } from "react";
import { api, DashError, type SearchHit, type Work } from "./api";
import Figure from "./Figure";
import Icon, { type IconName } from "./Icon";
import { hitPath } from "./searchHit";
import { errorMessage, localized, useLang, useT, type MsgKey } from "./i18n";
import type { Characters } from "./useCharacters";
import { useThemeState } from "./theme";
import { setCompanion } from "./useTalk";

type Group = "works" | "found" | "companions" | "misc";
type Item = { id: string; label: string; text: ReactNode; group: Group; lead?: ReactNode; stale?: boolean; run: () => void | Promise<void> };
const HEADS: Partial<Record<Group, MsgKey>> = { works: "palette.g.works", found: "palette.g.found", companions: "palette.g.companions" };
const HIT_ICON: Record<SearchHit["kind"], IconName> = { source: "look", utterance: "talk", digest: "prior", notes: "note" };
const SEARCH_DELAY = 200;

/** ⌘K / Ctrl+K 的指令框:搜作品、換預設陪讀者、開設定、切晝夜。方向鍵移動、Enter 執行、Esc 關(焦點還給開之前的元素)。 */
export default function Palette({ works, chars, onOpen, onSettings, onToggle, onClose, onGo, compare }: {
  works: Work[]; chars: Characters;
  onOpen: (slug: string) => void; onSettings: () => void; onToggle: () => void; onClose: () => void;
  onGo: (path: string) => void;
  /** 作品頁:對照上一版 / 結束對照。 */
  compare?: { on: boolean; run: () => void };
}) {
  const t = useT();
  const lang = useLang();
  const { mode } = useThemeState();
  const [q, setQ] = useState("");
  const [sel, setSel] = useState<string | null>(null);
  const [composing, setComposing] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const input = useRef<HTMLInputElement>(null);
  const [res, setRes] = useState<{ q: string; hits: SearchHit[] } | null>(null);
  const busy = useRef(false);
  const alive = useRef(true);
  useEffect(() => {
    alive.current = true;
    const back = document.activeElement as HTMLElement | null;
    input.current?.focus();
    return () => { alive.current = false; back?.focus?.(); };
  }, []);

  const query = q.trim();
  useEffect(() => {
    if (!query || composing) return;
    const ctl = new AbortController();
    const done = (hits: SearchHit[]) => { if (!ctl.signal.aborted) setRes({ q: query, hits }); };
    const timer = setTimeout(() => { api.search(query, ctl.signal).then(done, () => done([])); }, SEARCH_DELAY);
    return () => { clearTimeout(timer); ctl.abort(); };
  }, [query, composing]);
  const hits = query ? res?.hits ?? [] : [];
  const pending = !!query && res?.q !== query;

  const found = hits.map((h): Item => {
    const [s, e] = h.mark;
    const cs = Array.from(h.snippet);
    return {
      id: `f-${h.kind}-${h.story_id ?? ""}-${h.session ?? ""}-${h.seq ?? ""}`, group: "found", stale: pending,
      lead: <Icon name={HIT_ICON[h.kind]} />,
      label: h.title
        ? t("palette.hit", { kind: t(`palette.hit.${h.kind}`), title: h.title, snippet: h.snippet })
        : t("palette.hitBare", { kind: t(`palette.hit.${h.kind}`), snippet: h.snippet }),
      text: <span className="dash-palette-hit">
        <span className="dash-palette-snip">{cs.slice(0, s).join("")}<mark>{cs.slice(s, e).join("")}</mark>{cs.slice(e).join("")}</span>
        <span className="dash-palette-where">{h.title ?? t("shelf.chats")}</span>
      </span>,
      run: () => onGo(hitPath(h)),
    };
  });
  const all: Item[] = [
    ...works.map((w): Item => ({ id: `w-${w.slug}`, group: "works", text: w.title, label: t("palette.work", { title: w.title }), run: () => onOpen(w.slug) })),
    ...chars.active.map((c): Item => {
      const name = localized(c.name, lang);
      return { id: `c-${c.id}`, group: "companions", text: name, label: t("palette.companion", { name }), lead: <Figure character={c} size={20} />, run: () => setCompanion(chars, c.id) };
    }),
    { id: "settings", group: "misc", text: t("palette.settings"), label: t("palette.settings"), lead: <Icon name="gear" />, run: onSettings },
    ...(compare ? [{ id: "compare", group: "misc" as const, text: t(compare.on ? "palette.compareEnd" : "palette.compare"),
      label: t(compare.on ? "palette.compareEnd" : "palette.compare"), lead: <Icon name="compare" />, run: compare.run }] : []),
    { id: "daynight", group: "misc", text: t("palette.dayNight"), label: t("palette.dayNight"), lead: <Icon name={mode === "dark" ? "sun" : "moon"} />, run: onToggle },
  ];
  const needle = query.toLowerCase();
  const matched = needle ? all.filter(i => i.label.toLowerCase().includes(needle)) : all;
  const nWorks = matched.filter(i => i.group === "works").length;
  const items = [...matched.slice(0, nWorks), ...found, ...matched.slice(nWorks)];
  const active = Math.max(0, items.findIndex(i => i.id === sel));
  const list = useRef<HTMLUListElement>(null);
  const activeId = items[active]?.id;
  useEffect(() => {
    if (activeId) list.current?.querySelector(`[id="dash-palette-${activeId}"]`)?.scrollIntoView?.({ block: "nearest" });
  }, [activeId]);
  const run = (i: Item | undefined) => {
    if (!i || i.stale || busy.current) return;
    setErr(null);
    const done = i.run();
    if (!(done instanceof Promise)) { onClose(); return; }
    busy.current = true;
    done.then(() => { if (alive.current) onClose(); },
      e => { if (alive.current) setErr(e instanceof DashError ? e.code : "unknown"); })
      .finally(() => { busy.current = false; });
  };
  const onKey = (e: React.KeyboardEvent) => {
    if (e.nativeEvent.isComposing || e.keyCode === 229) return;   // 輸入法組字中:這些鍵是給候選字的
    if (e.key === "Escape") { e.preventDefault(); onClose(); }
    else if (e.key === "ArrowDown" && items.length) { e.preventDefault(); setSel(items[(active + 1) % items.length].id); }
    else if (e.key === "ArrowUp" && items.length) { e.preventDefault(); setSel(items[(active - 1 + items.length) % items.length].id); }
    else if (e.key === "Enter") { e.preventDefault(); run(items[active]); }
  };
  return (
    <div className="dash-palette-scrim" onMouseDown={e => { if (e.target === e.currentTarget) onClose(); }}>
      <div className="dash-float dash-palette" role="dialog" aria-modal="true" aria-label={t("palette.label")} onKeyDown={onKey}>
        <input ref={input} type="text" role="combobox" aria-expanded="true" aria-controls="dash-palette-list" aria-autocomplete="list"
          aria-label={t("palette.input")} aria-activedescendant={items[active] ? `dash-palette-${items[active].id}` : undefined}
          placeholder={t("palette.input")} value={q} onChange={e => { setQ(e.target.value); setSel(null); }}
          onCompositionStart={() => setComposing(true)} onCompositionEnd={() => setComposing(false)} />
        <ul ref={list} id="dash-palette-list" role="listbox" aria-label={t("palette.label")}>
          {items.flatMap((i, n) => {
            const head = HEADS[i.group];
            const first = n === 0 || items[n - 1].group !== i.group;
            return [
              first && (head
                ? <li key={`h-${i.group}`} role="presentation" aria-hidden="true" className="dash-palette-h">{t(head)}</li>
                : n > 0 && <li key={`h-${i.group}`} role="presentation" aria-hidden="true" className="dash-palette-gap" />),
              <li key={i.id} id={`dash-palette-${i.id}`} role="option" aria-selected={n === active} aria-label={i.label}
                aria-disabled={i.stale || undefined}
                onMouseMove={() => setSel(i.id)} onClick={() => run(i)}>
                {i.lead && <span className="dash-palette-lead" aria-hidden="true">{i.lead}</span>}{typeof i.text === "string" ? <span>{i.text}</span> : i.text}
              </li>,
            ];
          })}
        </ul>
        {items.length === 0 && !pending && <p className="dash-palette-empty">{t("palette.empty")}</p>}
        {err && <p className="dash-palette-empty" role="alert">{t(errorMessage(err))}</p>}
      </div>
    </div>
  );
}
