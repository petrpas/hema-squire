import { type Icon, IconFileImport, IconListNumbers, IconUsers } from "@tabler/icons-react";

/** Board's tabs, in their fixed order (spec board-console, Three tabs in a
 *  rail of icons). */
export const BOARD_TABS = ["sources", "standing", "people"] as const;

export type BoardTab = (typeof BOARD_TABS)[number];

export const TAB_ICONS: Record<BoardTab, Icon> = {
  sources: IconFileImport,
  standing: IconListNumbers,
  people: IconUsers,
};

/** The tabs that work on one discipline and choose it from a strip, the
 *  choice kept across them. */
export const STEP_TABS: ReadonlySet<BoardTab> = new Set(["sources", "standing"]);

/** Where an address naming no tab, or none that exists, lands. */
export const DEFAULT_TAB: BoardTab = "standing";

export function isBoardTab(value: string | undefined): value is BoardTab {
  return value !== undefined && (BOARD_TABS as readonly string[]).includes(value);
}
