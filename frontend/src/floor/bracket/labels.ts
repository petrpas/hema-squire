import type { TFunction } from "i18next";

import type { BracketShape, BracketSide } from "../floorApi";

/** How many stand in the round: 2 in the final, 16 in the round of 16. */
export function sizeOf(size: number, round: number): number {
  return size / 2 ** round;
}

export function roundName(t: TFunction, size: number, round: number): string {
  return t(`floor.bracket.rounds.${sizeOf(size, round)}`);
}

interface Named {
  round: number;
  number: number;
  third?: boolean;
}

/** The bout in full, "Čtvrtfinále 3", as the panel and the fields name it. */
export function boutName(t: TFunction, size: number, match: Named): string {
  if (match.third) return t("floor.bracket.third");
  return t(`floor.bracket.bouts.${sizeOf(size, match.round)}`, { n: match.number });
}

/** The bout in short, "OF 3", as its card and those waiting for it do. */
export function boutCode(t: TFunction, size: number, match: Named): string {
  if (match.third) return t("floor.bracket.third");
  return t(`floor.bracket.codes.${sizeOf(size, match.round)}`, { n: match.number });
}

/** Who a side is, or the bout it waits for: "vítěz OF 3". */
export function sideName(
  t: TFunction,
  size: number,
  side: BracketSide,
  name: (key: string) => string,
): string {
  if (side.key !== null) return name(side.key);
  if (side.waits === null) return "";
  return t(side.waits.loser ? "floor.bracket.loserOf" : "floor.bracket.winnerOf", {
    bout: boutCode(t, size, side.waits),
  });
}

/** The bout a refusal names by its code: "r3:1", or "third". */
export function boutOfCode(t: TFunction, shape: BracketShape, code: string): string {
  if (code === "third") return t("floor.bracket.third");
  const [round = 1, position = 1] = code.slice(1).split(":").map(Number);
  const match = shape.matches.find((m) => m.round === round - 1 && m.position === position - 1);
  return match === undefined ? code : boutName(t, shape.size, match);
}
