import { describe, it, expect, vi, afterEach, beforeEach } from "vitest";
import { render, screen, fireEvent, act, within } from "@testing-library/react";
import Palette from "../src/dash/Palette";
import { api, DashError, type SearchHit } from "../src/dash/api";
import { hitPath } from "../src/dash/searchHit";
import { setLang } from "../src/dash/i18n";

const h: SearchHit = { kind: "source", story_id: 1, slug: "d01", session: null, seq: null, at: 1, score: 1,
  snippet: "他走到海邊。", mark: [3, 5], title: "海" };
const chars = { active: [], archived: [], default: null } as never;

beforeEach(() => { vi.useFakeTimers(); setLang("zh-Hant"); });
afterEach(() => { vi.useRealTimers(); vi.restoreAllMocks(); });

function mount(onGo = vi.fn(), onClose = vi.fn()) {
  render(<Palette works={[{ slug: "d01", title: "海", version: 1, chars: 4, updated_at: 1, state: "ready" } as never]}
    chars={chars} onOpen={vi.fn()} onSettings={vi.fn()} onToggle={vi.fn()} onClose={onClose} onGo={onGo} />);
  return { onGo, onClose, input: screen.getByRole("combobox") };
}
const type = async (input: HTMLElement, value: string) => {
  fireEvent.change(input, { target: { value } });
};
const flush = async (ms = 200) => { await act(async () => { await vi.advanceTimersByTimeAsync(ms); }); };
const found = () => screen.queryAllByRole("option").filter(o => o.querySelector("mark"));

describe("hitPath", () => {
  it("三種路徑", () => {
    expect(hitPath({ ...h, slug: "d01", session: "s1" })).toBe("/w/d01?s=s1");
    expect(hitPath({ ...h, slug: "d01", session: null })).toBe("/w/d01");
    expect(hitPath({ ...h, slug: null, session: "s 2" })).toBe("/c/s%202");
  });
});

describe("指令框搜尋", () => {
  it("停 200ms 才搜,結果在「找到」分組,mark 包 <mark>", async () => {
    const s = vi.spyOn(api, "search").mockResolvedValue([h]);
    const { input } = mount();
    await type(input, "海邊");
    await flush(150);
    expect(s).not.toHaveBeenCalled();
    await flush(50);
    expect(s).toHaveBeenCalledWith("海邊", expect.any(AbortSignal));
    expect(screen.getByText("找到")).toBeTruthy();
    const [row] = found();
    expect(row.querySelector("mark")!.textContent).toBe("海邊");
    expect(row.getAttribute("aria-label")).toBe("原文：海 他走到海邊。");
    expect(within(row).getByText("海")).toBeTruthy();
  });
  it("stale response ignored:先打「海」再打「海邊」,舊回應晚到不覆蓋", async () => {
    let first!: (v: SearchHit[]) => void;
    const signals: AbortSignal[] = [];
    vi.spyOn(api, "search")
      .mockImplementationOnce((_q, sig) => { signals.push(sig!); return new Promise(r => { first = r; }); })
      .mockImplementationOnce(async (_q, sig) => { signals.push(sig!); return [{ ...h, snippet: "新的海邊", mark: [2, 4] }]; });
    const { input } = mount();
    await type(input, "海"); await flush();
    await type(input, "海邊"); await flush();
    expect(signals[0].aborted).toBe(true);
    await act(async () => { first([{ ...h, snippet: "舊的海", mark: [2, 3] }]); });
    expect(found().map(o => o.textContent)).toEqual(["新的海邊海"]);
  });
  it("mark 以 code point 切:片段含 Ext-B 字也標對", async () => {
    vi.spyOn(api, "search").mockResolvedValue([{ ...h, snippet: "𪜶阿母講", mark: [1, 3] }]);
    const { input } = mount();
    await type(input, "阿母"); await flush();
    expect(found()[0].querySelector("mark")!.textContent).toBe("阿母");
  });
  it("搜尋還沒回來時不說無符合項目,回來 0 筆才說", async () => {
    let done!: (v: SearchHit[]) => void;
    vi.spyOn(api, "search").mockImplementation(() => new Promise(r => { done = r; }));
    const { input } = mount();
    await type(input, "zzzz");
    expect(screen.queryByText("無符合項目")).toBeNull();
    await flush();
    expect(screen.queryByText("無符合項目")).toBeNull();
    await act(async () => { done([]); });
    expect(screen.getByText("無符合項目")).toBeTruthy();
  });
  it("換字後舊結果變淡,這時 Enter 不跳舊結果;新結果回來才可跳", async () => {
    let second!: (v: SearchHit[]) => void;
    vi.spyOn(api, "search")
      .mockResolvedValueOnce([{ ...h, slug: "old" }])
      .mockImplementationOnce(() => new Promise(r => { second = r; }));
    const { input, onGo } = mount();
    await type(input, "海"); await flush();
    fireEvent.keyDown(input, { key: "ArrowDown" });
    await type(input, "海邊");
    fireEvent.keyDown(input, { key: "ArrowDown" });
    expect(found()[0].closest("li")!.getAttribute("aria-disabled")).toBe("true");
    fireEvent.keyDown(input, { key: "Enter" });
    expect(onGo).not.toHaveBeenCalled();
    await flush();
    await act(async () => { second([{ ...h, slug: "new" }]); });
    expect(found()[0].getAttribute("aria-disabled")).toBeNull();
    fireEvent.click(found()[0]);
    expect(onGo).toHaveBeenCalledWith("/w/new");
  });
  it("結果 id 依來源穩定:新結果插到前面時,滑鼠停的那筆仍被選中", async () => {
    const a = { ...h, kind: "utterance" as const, session: "s1", seq: 3, snippet: "甲海邊", mark: [1, 3] as [number, number] };
    const b = { ...h, snippet: "乙海邊", mark: [1, 3] as [number, number] };
    vi.spyOn(api, "search").mockResolvedValueOnce([a]).mockResolvedValueOnce([b, a]);
    const { input } = mount();
    await type(input, "海邊"); await flush();
    await type(input, "海邊燈");
    fireEvent.mouseMove(found()[0]);
    await flush();
    const sel = screen.getAllByRole("option").find(o => o.getAttribute("aria-selected") === "true")!;
    expect(sel.textContent).toContain("甲海邊");
  });
  it("Enter 選中結果呼叫 onGo(hitPath) 並關閉", async () => {
    vi.spyOn(api, "search").mockResolvedValue([{ ...h, session: "s1" }]);
    const { input, onGo, onClose } = mount();
    await type(input, "海邊"); await flush();
    fireEvent.keyDown(input, { key: "Enter" });
    expect(onGo).toHaveBeenCalledWith("/w/d01?s=s1");
    expect(onClose).toHaveBeenCalled();
  });
  it("點擊結果也導航", async () => {
    vi.spyOn(api, "search").mockResolvedValue([{ ...h, slug: null, session: "c9", title: null, kind: "utterance" }]);
    const { input, onGo } = mount();
    await type(input, "海邊"); await flush();
    const [row] = found();
    expect(row.getAttribute("aria-label")).toBe("對話：他走到海邊。");
    expect(within(row).getByText("聊天")).toBeTruthy();
    fireEvent.click(row);
    expect(onGo).toHaveBeenCalledWith("/c/c9");
  });
  it("搜尋失敗時原本的作品/指令照常顯示", async () => {
    vi.spyOn(api, "search").mockRejectedValue(new DashError(0, "den-down"));
    const { input } = mount();
    await type(input, "海"); await flush();
    expect(screen.getAllByRole("option").map(o => o.getAttribute("aria-label"))).toEqual(["作品：海"]);
    expect(screen.queryByText("找到")).toBeNull();
    expect(screen.queryByRole("alert")).toBeNull();
  });
  it("換查詢時舊結果留到新結果回來,不先清空", async () => {
    let next!: (v: SearchHit[]) => void;
    vi.spyOn(api, "search")
      .mockResolvedValueOnce([h])
      .mockImplementationOnce(() => new Promise(r => { next = r; }));
    const { input } = mount();
    await type(input, "海邊"); await flush();
    await type(input, "浪"); await flush();
    expect(found()).toHaveLength(1);
    expect(screen.queryByText("無符合項目")).toBeNull();
    await act(async () => { next([]); });
    expect(found()).toHaveLength(0);
    expect(screen.getByText("無符合項目")).toBeTruthy();
  });
  it("結果晚到時,方向鍵選中的項目不被擠走", async () => {
    let next!: (v: SearchHit[]) => void;
    vi.spyOn(api, "search").mockImplementation(() => new Promise(r => { next = r; }));
    const onSettings = vi.fn();
    const onGo = vi.fn();
    render(<Palette works={[{ slug: "d02", title: "設定稿", version: 1, chars: 4, updated_at: 1, state: "ready" } as never]}
      chars={chars} onOpen={vi.fn()} onSettings={onSettings} onToggle={vi.fn()} onClose={vi.fn()} onGo={onGo} />);
    const input = screen.getByRole("combobox");
    await type(input, "設定");
    fireEvent.keyDown(input, { key: "ArrowDown" });
    await flush();
    await act(async () => { next([h]); });
    expect(found()).toHaveLength(1);
    fireEvent.keyDown(input, { key: "Enter" });
    expect(onSettings).toHaveBeenCalled();
    expect(onGo).not.toHaveBeenCalled();
  });
  it("輸入法組字中不搜,組完才搜", async () => {
    const s = vi.spyOn(api, "search").mockResolvedValue([h]);
    const { input } = mount();
    fireEvent.compositionStart(input);
    await type(input, "ㄏㄞˇ"); await flush();
    expect(s).not.toHaveBeenCalled();
    await type(input, "海");
    fireEvent.compositionEnd(input);
    await flush();
    expect(s).toHaveBeenCalledTimes(1);
    expect(s).toHaveBeenCalledWith("海", expect.any(AbortSignal));
  });
  it("片段不含原查詢字串(標點不同)的結果仍顯示;清空查詢就收起", async () => {
    vi.spyOn(api, "search").mockResolvedValue([{ ...h, snippet: "海邊, 看見", mark: [0, 6] }]);
    const { input } = mount();
    await type(input, "海邊，看見"); await flush();
    expect(found()).toHaveLength(1);
    await type(input, " "); await flush();
    expect(found()).toHaveLength(0);
  });
});
