import type { TFunction } from "i18next";

import { ApiError } from "../../api";
import type { BracketShape } from "../floorApi";
import { boutOfCode } from "./labels";

/** Why a result, the confirmation or its reopening was refused, in words; the
 *  recorded bouts that stand in the way are named. */
export function refusalText(t: TFunction, error: unknown, shape: BracketShape | null): string {
  const detail = error instanceof ApiError ? error.detail : null;
  const failed = t("floor.bracket.refusals.failed");
  if (typeof detail === "string") {
    return t(`floor.bracket.refusals.${detail}`, { defaultValue: failed });
  }
  if (typeof detail !== "object" || detail === null || !("reason" in detail)) return failed;
  const items = "items" in detail && Array.isArray(detail.items) ? detail.items : [];
  return t(`floor.bracket.refusals.${String(detail.reason)}`, {
    bouts: items
      .map((code) => (shape === null ? String(code) : boutOfCode(t, shape, String(code))))
      .join(", "),
    defaultValue: failed,
  });
}
