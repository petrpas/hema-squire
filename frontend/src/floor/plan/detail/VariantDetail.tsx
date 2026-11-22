import { useTranslation } from "react-i18next";

import type {
  FloorFormat,
  FloorPiste,
  FloorSegment,
  Pin,
  SegmentPlan,
  Variant,
} from "../../floorApi";
import { minutesOf } from "../timeline/model";
import { segmentOfActivity, segmentsOf } from "../timeline/variantColumns";
import { LaneResult } from "./LaneResult";
import { PisteLoad } from "./PisteLoad";

/** The selected segment's detail on a variant's tab, read only and laid out
 *  as on Kostra (spec floor-plan, A segment's detail): length and window as
 *  entered and as planned, each lane's result with a pin of its
 *  disciplines' k, and the load of its pistes. */
export function VariantDetail({
  plan,
  segment,
  variant,
  number,
  count,
  pistes,
  formats,
  names,
  pins,
  homes,
  label,
  tone,
  busy,
  onEdit,
  onGoto,
  onPin,
  onUnpin,
}: {
  plan: SegmentPlan;
  /** the segment as the skeleton now holds it, where it still does */
  segment: FloorSegment | undefined;
  variant: Variant;
  number: number;
  count: number;
  pistes: FloorPiste[];
  formats: FloorFormat[];
  names: Map<number, string>;
  pins: Pin[];
  homes: Map<string, SegmentPlan[]>;
  label: (segment: SegmentPlan) => string;
  tone: (discipline: number) => string;
  busy: boolean;
  onEdit: () => void;
  onGoto: (segment: SegmentPlan) => void;
  onPin: (discipline: number, k: number) => void;
  onUnpin: (pin: number) => void;
}) {
  const { t } = useTranslation();
  const start = minutesOf(plan.start);
  const end = minutesOf(plan.end);
  const acts = variant.activities.filter((a) => segmentOfActivity(a, segmentsOf(variant)) === plan);

  let entered = t("floor.plan.detail.entered.planner");
  if (segment?.fixed != null) {
    entered = t("floor.plan.detail.entered.fixed", { minutes: segment.fixed });
  } else if (segment?.min != null && segment.max != null) {
    entered = t("floor.plan.detail.entered.range", { min: segment.min, max: segment.max });
  } else if (segment?.min != null) {
    entered = t("floor.plan.detail.entered.atLeast", { minutes: segment.min });
  } else if (segment?.max != null) {
    entered = t("floor.plan.detail.entered.atMost", { minutes: segment.max });
  }
  const window =
    segment?.window_start || segment?.window_end
      ? `${segment.window_start ?? ""}–${segment.window_end ?? ""}`
      : t("floor.plan.detail.entered.noWindow");
  const laneCount = plan.has_items ? Math.max(plan.lanes.length, 1) : 0;

  return (
    <section className="floor-detail" aria-label={t("floor.plan.detail.title")}>
      <div className="floor-detail-head">
        <span className="floor-detail-label">
          {t("floor.plan.detail.number", { number, count })}
        </span>
        <span className="floor-detail-name">{plan.name}</span>
        <span className="floor-detail-readonly">{t("floor.plan.detail.readOnly")}</span>
        <button type="button" className="link-button floor-detail-edit" onClick={onEdit}>
          {t("floor.plan.detail.edit")}
        </button>
      </div>
      <dl className="floor-detail-params">
        <div className="floor-detail-param">
          <dt className="floor-detail-label">{t("floor.plan.skeleton.length")}</dt>
          <dd>
            {entered} → <span className="floor-detail-planned">{end - start} min</span>
          </dd>
        </div>
        <div className="floor-detail-param">
          <dt className="floor-detail-label">{t("floor.plan.skeleton.window")}</dt>
          <dd>
            {window} →{" "}
            <span className="floor-detail-planned">
              {plan.start}–{plan.end}
            </span>
          </dd>
        </div>
      </dl>
      {laneCount > 0 && (
        <div className="floor-lane-cards">
          {Array.from({ length: laneCount }, (_, k) => (
            <LaneResult
              // biome-ignore lint/suspicious/noArrayIndexKey: lanes are positional within a segment
              key={k}
              name={plan.lanes[k] ?? null}
              lane={segment?.lanes[k]}
              acts={acts.filter((a) => (a.lane ?? 0) === k)}
              segmentEnd={end}
              pistes={pistes}
              names={names}
              choices={variant.choices}
              pins={pins}
              homes={homes}
              here={plan}
              label={label}
              tone={tone}
              busy={busy}
              onGoto={onGoto}
              onPin={onPin}
              onUnpin={onUnpin}
            />
          ))}
          <PisteLoad
            acts={acts}
            start={start}
            end={end}
            pistes={pistes}
            formats={formats}
            referees={(variant.metrics.referees ?? []).find((r) => r.day === plan.day)}
          />
        </div>
      )}
    </section>
  );
}
