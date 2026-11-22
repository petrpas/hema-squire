import type { TFunction } from "i18next";
import { useTranslation } from "react-i18next";

import type {
  FloorLane,
  FloorPiste,
  Pin,
  PlanActivity,
  PlanChoice,
  SegmentPlan,
} from "../../floorApi";
import { ITEMS } from "../skeleton/skeleton";
import { clockOf, minutesOf } from "../timeline/model";
import { boutsOf, itemOf } from "../timeline/variantColumns";
import { PisteToggle, tierOf } from "./PisteToggle";

/** Pool sizes as "4 sk. po 6, 2 po 7". */
function poolSizes(t: TFunction, acts: PlanActivity[]): string {
  const counts = new Map<number, number>();
  for (const a of acts) counts.set(a.size, (counts.get(a.size) ?? 0) + 1);
  return [...counts.entries()]
    .sort((a, b) => a[0] - b[0])
    .map(([size, count]) => t("floor.plan.detail.poolsOf", { count, size }))
    .join(", ");
}

/** One lane of the selected segment on a variant's tab, read only (spec
 *  floor-plan, A segment's detail): its pistes and items as on Kostra, then
 *  per discipline what the planner made of it, a pin of its k, and where
 *  the rest of a split item runs. */
export function LaneResult({
  name,
  lane,
  acts,
  segmentEnd,
  pistes,
  names,
  choices,
  pins,
  homes,
  here,
  label,
  tone,
  busy,
  onGoto,
  onPin,
  onUnpin,
}: {
  name: string | null;
  /** the lane as the skeleton holds it, where it still does */
  lane: FloorLane | undefined;
  acts: PlanActivity[];
  /** minutes since midnight */
  segmentEnd: number;
  pistes: FloorPiste[];
  names: Map<number, string>;
  choices: PlanChoice[];
  pins: Pin[];
  homes: Map<string, SegmentPlan[]>;
  here: SegmentPlan;
  /** a segment as the organizer reads it, "úsek 4" */
  label: (segment: SegmentPlan) => string;
  tone: (discipline: number) => string;
  busy: boolean;
  onGoto: (segment: SegmentPlan) => void;
  onPin: (discipline: number, k: number) => void;
  onUnpin: (pin: number) => void;
}) {
  const { t } = useTranslation();
  const disciplines = [
    ...new Set([
      ...(lane?.items.map((i) => i.discipline_id) ?? []),
      ...acts.map((a) => a.discipline_id),
    ]),
  ];
  const laneEnd = acts.length > 0 ? Math.max(...acts.map((a) => minutesOf(a.end))) : segmentEnd;
  const shownName = name ?? t("floor.plan.detail.fencing");
  const first = disciplines[0];

  return (
    <div className={`floor-lane-card ${first === undefined ? "" : tone(first)}`}>
      <div className="floor-lane-card-head">
        <span className="floor-lane-card-title">{shownName}</span>
      </div>
      <div className="floor-piste-row">
        {pistes.map((piste) =>
          piste.id === null ? null : (
            <PisteToggle
              key={piste.id}
              name={piste.name}
              tier={lane === undefined ? "no" : tierOf(lane.pistes, piste.id)}
              lane={shownName}
            />
          ),
        )}
      </div>
      {disciplines.map((discipline) => {
        const mine = acts.filter((a) => a.discipline_id === discipline);
        const choice = choices.find((c) => c.discipline_id === discipline);
        const pin = pins.find((p) => p.kind === "k" && p.target === String(discipline));
        const ticked = ITEMS.filter(
          (item) =>
            lane?.items.some((i) => i.discipline_id === discipline && i.item === item) ??
            mine.some((a) => itemOf(a) === item),
        );
        const from = mine.length > 0 ? Math.min(...mine.map((a) => minutesOf(a.start))) : null;
        const to = mine.length > 0 ? Math.max(...mine.map((a) => minutesOf(a.end))) : null;
        const pools = mine.filter((a) => a.kind === "pool");
        const rounds = new Set(mine.filter((a) => itemOf(a) === "elim").map((a) => a.round));
        const finals = mine.filter((a) => itemOf(a) === "finals");
        const parts = [
          pools.length > 0 ? poolSizes(t, pools) : null,
          rounds.size > 0 ? t("floor.plan.detail.rounds", { count: rounds.size }) : null,
          finals.length > 0 ? t("floor.plan.detail.finals", { count: finals.length }) : null,
          mine.length > 0 ? t("floor.plan.timeline.bouts", { count: boutsOf(mine) }) : null,
        ].filter((x) => x !== null);
        const splits = ticked.flatMap((item) => {
          const places = homes.get(`${discipline}:${item}`) ?? [];
          return places.length > 1 ? [{ item, others: places.filter((p) => p !== here) }] : [];
        });
        return (
          <div key={discipline} className="floor-lane-discipline">
            <div className="floor-lane-discipline-head">
              <span className="floor-lane-discipline-name">{names.get(discipline)}</span>
              {ticked.map((item) => (
                <span key={item} className="floor-item-toggle on">
                  {t(`floor.plan.workbench.itemName.${item}`)}
                </span>
              ))}
            </div>
            <div className="floor-lane-result">
              <span className="floor-lane-result-figures">
                {parts.length > 0 ? parts.join(" · ") : t("floor.plan.detail.nothingHere")}
              </span>
              {choice !== undefined && choice.k > 0 && (
                <button
                  type="button"
                  className={pin === undefined ? "floor-pin" : "floor-pin pinned"}
                  disabled={busy || (pin !== undefined && pin.gate !== null)}
                  aria-pressed={pin !== undefined}
                  aria-label={t("floor.plan.detail.pinLabel", {
                    name: names.get(discipline) ?? "",
                    k: choice.k,
                  })}
                  onClick={() =>
                    pin === undefined ? onPin(discipline, choice.k) : onUnpin(pin.id)
                  }
                >
                  {pin === undefined ? t("floor.plan.detail.pin") : t("floor.plan.detail.pinned")}
                </button>
              )}
            </div>
            {from !== null && to !== null && (
              <p className="floor-lane-result-times">
                {clockOf(from)}–{clockOf(to)}
              </p>
            )}
            {splits.map(({ item, others }) =>
              others.map((other) => (
                <button
                  key={`${item}-${label(other)}`}
                  type="button"
                  className="link-button"
                  onClick={() => onGoto(other)}
                >
                  {t("floor.plan.detail.splitRest", {
                    item: t(`floor.plan.workbench.itemName.${item}`),
                    where: label(other),
                  })}
                </button>
              )),
            )}
          </div>
        );
      })}
      <p className="floor-lane-result-times">
        {segmentEnd > laneEnd
          ? t("floor.plan.timeline.slack", { minutes: segmentEnd - laneEnd })
          : t("floor.plan.detail.noSlack")}
      </p>
    </div>
  );
}
