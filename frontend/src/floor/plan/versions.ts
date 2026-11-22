import type { PlanState, StoredPlan, Variant, Variants } from "../floorApi";
import type { Standing } from "./VariantAction";

/** What makes two plans the same plan: each discipline's k and every
 *  activity's place. A variant asked for again is compared with the stored
 *  versions by it (design add-plan-workbench D10). */
export function signature(plan: Pick<Variant, "choices" | "activities">): string {
  const ks = plan.choices.map((c) => `${c.discipline_id}=${c.k}`).sort();
  const places = plan.activities.map((a) => `${a.id}@${a.piste_id}/${a.day}/${a.start}`).sort();
  return JSON.stringify([ks, places]);
}

/** A stored version drawn as a variant. */
export function asVariant(stored: StoredPlan, key: string): Variant {
  return {
    key,
    choices: stored.choices,
    metrics: stored.metrics,
    activities: stored.activities,
  };
}

/** The shown variant to the stored versions: the working one, the
 *  published one, or neither. */
export function standingOf(variant: Variant, plan: PlanState): Standing {
  const mine = signature(variant);
  if (plan.working !== null && signature(plan.working) === mine) return "working";
  if (plan.working === null && plan.published !== null && signature(plan.published) === mine)
    return "published";
  return "other";
}

/** The version that keeps a tab of its own beside the variants: the working
 *  version where it is none of them, else the published one where there is
 *  no working version and it is none of them (spec floor-plan, The working
 *  version stays). */
export function keptVersion(plan: PlanState, found: Variants | null): StoredPlan | null {
  const kept = plan.working ?? plan.published;
  if (kept === null) return null;
  const mine = signature(kept);
  const among = (found?.variants ?? []).some((v) => signature(v) === mine);
  return among ? null : kept;
}
