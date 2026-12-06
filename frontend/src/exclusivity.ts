import type { DisciplineGender, DisciplineKind, DisciplineMaterial, ExclusivePair } from "./api";
import { listLocale } from "./qualification";

/** What the seed reads of a discipline: its classification and kind. */
export type Classified = {
  kind: DisciplineKind;
  weapon: string;
  gender: DisciplineGender;
  material: DisciplineMaterial;
};

/** The seed rule: men's and women's divisions of one weapon and one material
 *  (spec discipline-exclusivity, Men's and women's divisions of one weapon are
 *  seeded as exclusive). An open discipline has no opposite and tiers of one
 *  classification combine. The backend's `exclusivity.opposed`, mirrored so
 *  Setup can seed a row it has not saved yet; both are tested over one table. */
export function opposed(a: Classified, b: Classified): boolean {
  return (
    a.kind === "individual" &&
    b.kind === "individual" &&
    a.weapon === b.weapon &&
    a.material === b.material &&
    ((a.gender === "M" && b.gender === "W") || (a.gender === "W" && b.gender === "M"))
  );
}

/** The others a row is seeded as exclusive with. */
export function seedFor<T extends Classified>(row: T, others: readonly T[]): T[] {
  return others.filter((other) => other !== row && opposed(row, other));
}

/** One key per unordered pair, so a pair reads the same from either side. */
export function pairKey(a: string, b: string): string {
  return a < b ? `${a}\u0000${b}` : `${b}\u0000${a}`;
}

/** The selected disciplines `slug` cannot join (spec discipline-exclusivity,
 *  The registration form greys a discipline that cannot join the selection):
 *  each forms an exclusive pair with it that the registration being amended
 *  does not already hold. `held` is that registration's individual
 *  disciplines, empty for a new one. A selected row blocks nothing of its own:
 *  whatever it pairs with is the other row's to be greyed. */
export function blockers(
  slug: string,
  selected: readonly string[],
  pairs: readonly ExclusivePair[],
  held: ReadonlySet<string>,
): string[] {
  if (selected.includes(slug)) return [];
  const exclusive = new Set(pairs.map(([a, b]) => pairKey(a, b)));
  return selected.filter(
    (other) =>
      other !== slug && exclusive.has(pairKey(slug, other)) && !(held.has(slug) && held.has(other)),
  );
}

/** Names joined as a list in the reader's language ("A, B a C"). */
export function joinNames(names: readonly string[], lang: string): string {
  return new Intl.ListFormat(listLocale(lang), { type: "conjunction" }).format(names);
}

/** The pairs a refused submission names (`exclusive_disciplines`), or null
 *  when the refusal is about something else. Arrives only where the pairs
 *  changed while the form was open (spec discipline-exclusivity). */
export function exclusiveRefusal(detail: unknown): ExclusivePair[] | null {
  if (typeof detail !== "object" || detail === null) return null;
  const pairs = (detail as { exclusive_disciplines?: unknown }).exclusive_disciplines;
  if (!Array.isArray(pairs)) return null;
  return pairs.filter(
    (pair): pair is ExclusivePair =>
      Array.isArray(pair) &&
      pair.length === 2 &&
      typeof pair[0] === "string" &&
      typeof pair[1] === "string",
  );
}
