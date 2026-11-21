import { useTranslation } from "react-i18next";

import type { FloorPiste, LanePiste } from "../../floorApi";

const TIERS = ["no", "regular", "reserve"] as const;
type Tier = (typeof TIERS)[number];

/** Which pistes a lane uses, each "ne", "běžně" or "rezerva" (spec
 *  floor-day-skeleton). A reserve piste is planned on only where the segment
 *  cannot fit its maximum without it. A piste another lane of the segment
 *  uses is named so. */
export function PisteChoice({
  chosen,
  pistes,
  elsewhere,
  label,
  onChange,
}: {
  chosen: LanePiste[];
  pistes: FloorPiste[];
  /** piste id → the other lane of this segment that uses it */
  elsewhere: Map<number, string>;
  /** names the lane for a screen reader */
  label: string;
  onChange: (chosen: LanePiste[]) => void;
}) {
  const { t } = useTranslation();

  function tierOf(piste: number): Tier {
    const found = chosen.find((p) => p.piste_id === piste);
    if (found === undefined) return "no";
    return found.reserve ? "reserve" : "regular";
  }

  function choose(piste: number, tier: Tier) {
    const rest = chosen.filter((p) => p.piste_id !== piste);
    const next = tier === "no" ? rest : [...rest, { piste_id: piste, reserve: tier === "reserve" }];
    const order = pistes.map((p) => p.id);
    onChange(next.sort((a, b) => order.indexOf(a.piste_id) - order.indexOf(b.piste_id)));
  }

  if (pistes.length === 0) return <p className="muted">{t("floor.setup.skeleton.noPistes")}</p>;

  return (
    <div className="floor-piste-choice">
      {pistes.map((piste) => {
        if (piste.id === null) return null;
        const id = piste.id;
        const other = elsewhere.get(id);
        return (
          <label key={id}>
            <span>{piste.name}</span>
            <select
              aria-label={`${label}: ${t("floor.setup.skeleton.piste", { name: piste.name })}`}
              value={tierOf(id)}
              onChange={(event) => {
                const tier = TIERS.find((x) => x === event.target.value);
                if (tier !== undefined) choose(id, tier);
              }}
            >
              {TIERS.map((tier) => (
                <option key={tier} value={tier}>
                  {t(`floor.setup.serves.${tier}`)}
                </option>
              ))}
            </select>
            {other !== undefined && tierOf(id) === "no" && <span className="muted">{other}</span>}
          </label>
        );
      })}
    </div>
  );
}
