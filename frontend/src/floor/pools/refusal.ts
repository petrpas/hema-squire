import type { TFunction } from "i18next";

import { ApiError } from "../../api";

function listed(value: unknown): string {
  return Array.isArray(value) ? value.join(", ") : "";
}

/** Why the draw or a swap was refused, in words. A refusal over fencers or
 *  teams names them, and a draw's the waves their members may not enter (spec floor-draw,
 *  A team is spread evenly over the pools). */
export function refusalText(t: TFunction, error: unknown): string {
  const detail = error instanceof ApiError ? error.detail : null;
  const fallback = { defaultValue: t("floor.plan.failed") };
  if (typeof detail === "string") return t(`floor.pools.refusals.${detail}`, fallback);
  if (typeof detail !== "object" || detail === null || !("reason" in detail)) {
    return t("floor.pools.refusals.failed");
  }
  const items = "items" in detail ? detail.items : null;
  const named =
    typeof items === "object" && items !== null && "teams" in items && "waves" in items
      ? { teams: listed(items.teams), waves: listed(items.waves) }
      : { teams: listed(items), names: listed(items) };
  return t(`floor.pools.refusals.${String(detail.reason)}`, { ...fallback, ...named });
}
