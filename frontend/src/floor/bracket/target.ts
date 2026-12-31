import type { BracketMatch, BracketShape, FloorDiscipline, FloorFormat } from "../floorApi";

/** The points a bout goes to: the elimination's, or the final's own where the
 *  format states one. A team match has none to be held to: it is commonly over
 *  before its total is reached. */
export function targetOf(
  shape: BracketShape,
  match: BracketMatch,
  format: FloorFormat | undefined,
  discipline: FloorDiscipline,
): number | null {
  if (format === undefined || discipline.kind === "team") return null;
  const final = !match.third && match.round === Math.log2(shape.size) - 1;
  return (final ? format.points_final : null) ?? format.points_elim;
}
