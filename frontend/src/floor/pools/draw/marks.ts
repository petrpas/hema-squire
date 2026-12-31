import type { DrawMember } from "../../floorApi";

/** What can be highlighted in a draw, one at a time (spec floor-draw). */
export type Category = "club" | "nationality" | "team";

/** What is chosen under "Zvýraznit". Without a category "none" shows a
 *  fencer's name and seed alone and "detail" every line of the tile. */
export type Highlighting = "none" | "detail" | Category;

/** The category to mark, or null where the choice marks nothing. */
export function markedCategory(choice: Highlighting): Category | null {
  return choice === "none" || choice === "detail" ? null : choice;
}

const HUES = 6;
const STYLES = ["solid", "dashed", "double"] as const;
/** Six hues in three line styles (design rework-floor-draw-screen D7). */
export const MARKS = HUES * STYLES.length;

/** A mark's look by its place in the order. Neighbours differ in hue and in
 *  line style, since some hues merge for red-green color blindness. */
export function markLook(index: number): { hue: number; style: (typeof STYLES)[number] } {
  const hue = index % HUES;
  const style = STYLES[(hue + Math.floor(index / HUES)) % STYLES.length] ?? "solid";
  return { hue: hue + 1, style };
}

/** The mark of every value two or more fencers share, the most shared first
 *  and equals by name, and how many such values were left without one. The
 *  most frequent nationality is the draw's domestic one and gets none. */
export function assignMarks(
  members: readonly DrawMember[],
  category: Category,
): { marks: Map<string, number>; unmarked: number } {
  const counts = new Map<string, number>();
  // by seed, so equals fall as they do in the draw and no swap changes them
  for (const member of [...members].sort((a, b) => a.seed - b.seed)) {
    const value = member[category];
    if (value) counts.set(value, (counts.get(value) ?? 0) + 1);
  }
  if (category === "nationality") {
    const most = Math.max(0, ...counts.values());
    const domestic = [...counts].find(([, count]) => count === most);
    if (domestic) counts.delete(domestic[0]);
  }
  const shared = [...counts]
    .filter(([, count]) => count > 1)
    .sort(([a, x], [b, y]) => y - x || a.localeCompare(b, "cs"));
  return {
    marks: new Map(shared.slice(0, MARKS).map(([value], index) => [value, index])),
    unmarked: Math.max(0, shared.length - MARKS),
  };
}
