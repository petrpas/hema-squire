import { useTranslation } from "react-i18next";

import type { LanePiste } from "../../floorApi";

const TIERS = ["no", "regular", "reserve"] as const;
export type Tier = (typeof TIERS)[number];

export function tierOf(chosen: LanePiste[], piste: number): Tier {
  const found = chosen.find((p) => p.piste_id === piste);
  if (found === undefined) return "no";
  return found.reserve ? "reserve" : "regular";
}

/** The lane's pistes with one changed to a tier, in the pistes' order. */
export function withTier(
  chosen: LanePiste[],
  piste: number,
  tier: Tier,
  order: number[],
): LanePiste[] {
  const rest = chosen.filter((p) => p.piste_id !== piste);
  const next = tier === "no" ? rest : [...rest, { piste_id: piste, reserve: tier === "reserve" }];
  return next.sort((a, b) => order.indexOf(a.piste_id) - order.indexOf(b.piste_id));
}

/** One piste of a lane as a button cycling "ne" → "běžně" → "rezerva" →
 *  "ne" (spec floor-plan, The skeleton is edited on the Kostra tab). Each
 *  state is drawn differently and named in the accessible name. Read only,
 *  it is the same mark without the action. */
export function PisteToggle({
  name,
  tier,
  lane,
  elsewhere,
  onChange,
}: {
  name: string;
  tier: Tier;
  /** names the lane for a screen reader */
  lane: string;
  /** the other lane of the segment that uses this piste */
  elsewhere?: string;
  onChange?: (tier: Tier) => void;
}) {
  const { t } = useTranslation();
  const state = t(`floor.setup.serves.${tier}`);
  const label = `${lane}: ${t("floor.plan.skeleton.piste", { name })}, ${state}`;
  const className = `floor-piste floor-piste-${tier}`;
  if (onChange === undefined) {
    return (
      <span className={className} title={label}>
        {name}
        <span className="visually-hidden">{label}</span>
      </span>
    );
  }
  const next = TIERS[(TIERS.indexOf(tier) + 1) % TIERS.length] ?? "no";
  return (
    <button
      type="button"
      className={elsewhere !== undefined && tier === "no" ? `${className} elsewhere` : className}
      title={elsewhere === undefined ? label : `${label} (${elsewhere})`}
      aria-label={label}
      onClick={() => onChange(next)}
    >
      {name}
    </button>
  );
}
