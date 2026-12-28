import type { TFunction } from "i18next";

import { ApiError } from "../api";

/** What a refused Board request says, in words (backend `app/board`,
 *  `app/routers/board_api.py`). */
export function refusalText(t: TFunction, error: unknown): string {
  if (!(error instanceof ApiError)) return t("board.error.failed");
  const detail = error.detail;
  if (typeof detail === "string") {
    const key = `board.error.${detail}`;
    const text = t(key);
    return text === key ? t("board.error.failed") : text;
  }
  if (detail !== null && typeof detail === "object" && "code" in detail) {
    const refused = detail as {
      code: string;
      rows?: number[];
      names?: string[];
      missing?: string;
    };
    if (refused.code === "fencing_time_incomplete") {
      return t("board.error.fencingTimeIncomplete", { missing: refused.missing ?? "" });
    }
    if (refused.code === "same_person_twice") {
      return refused.rows
        ? t("board.error.samePersonRows", { rows: refused.rows.join(", ") })
        : t("board.error.samePersonNames", { names: (refused.names ?? []).join(", ") });
    }
  }
  return t("board.error.failed");
}

/** A moment as Board states who did what, in the page's language. */
export function momentText(iso: string, language: string): string {
  return new Date(iso).toLocaleString(language, { dateStyle: "short", timeStyle: "short" });
}
