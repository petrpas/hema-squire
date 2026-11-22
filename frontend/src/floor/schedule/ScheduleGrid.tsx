import { useTranslation } from "react-i18next";

import type { Change, FloorLane, FloorSetup, PlanActivity, SegmentPlan } from "../floorApi";

const STEP = 5;

function minutes(clock: string): number {
  const [hours = "0", mins = "0"] = clock.split(":");
  return Number(hours) * 60 + Number(mins);
}

/** An activity's short label: discipline, then pool number or round. */
export function activityLabel(activity: PlanActivity, slug: string): string {
  if (activity.kind === "pool") return `${slug} ${activity.ordinal}`;
  if (activity.id.endsWith(":third")) return `${slug} 3.`;
  return activity.final ? `${slug} F` : `${slug} R${activity.round}·${activity.ordinal}`;
}

/** One day as piste × time, five minutes a column, an activity spanning its
 *  columns. Above the pistes a band names each segment over its planned
 *  span; a segment without items crosses every piste row; planned slack and
 *  idle time are outlined and named. Static markup; a change is stated in
 *  words beside its outline, so colour is never the only signal (design
 *  add-floor-planner D9, add-day-skeleton D10). */
export function ScheduleGrid({
  day,
  activities,
  removed,
  changes,
  segments = [],
  lanes = [],
  setup,
  officials,
}: {
  day: string;
  activities: PlanActivity[];
  /** The published version's activities the working one drops. */
  removed: PlanActivity[];
  changes: Change[];
  /** the shown version's segments as planned; none in a plan made before them */
  segments?: SegmentPlan[];
  /** the lanes of the day's skeleton: which pistes it lists, regular or reserve */
  lanes?: FloorLane[];
  setup: FloorSetup;
  /** The officials of each activity's block, by activity id. */
  officials?: Map<string, string>;
}) {
  const { t } = useTranslation();
  const today = activities.filter((a) => a.day === day);
  const gone = removed.filter((a) => a.day === day);
  const all = [...today, ...gone];
  const spans = segments.filter((s) => s.day === day);
  if (all.length === 0 && spans.length === 0) {
    return <p className="muted">{t("floor.schedule.empty")}</p>;
  }

  const times = [
    ...all.flatMap((a) => [minutes(a.start), minutes(a.end)]),
    ...spans.flatMap((s) => [minutes(s.start) - s.idle_before, minutes(s.end)]),
  ];
  const from = Math.floor(Math.min(...times) / 60) * 60;
  const to = Math.ceil(Math.max(...times) / 60) * 60;
  const columns = Math.max((to - from) / STEP, 1);
  // the pistes the day's segments list, and any an activity stands on;
  // reserve where the day uses them only as reserve
  const regular = new Set(
    lanes.flatMap((l) => l.pistes.filter((p) => !p.reserve).map((p) => p.piste_id)),
  );
  const listed = new Set(lanes.flatMap((l) => l.pistes.map((p) => p.piste_id)));
  const used = new Set(all.map((a) => a.piste_id));
  const reserve = (piste: FloorSetup["pistes"][number]) =>
    piste.id === null || !regular.has(piste.id);
  const pistes = setup.pistes
    .filter((piste) => piste.id !== null && (used.has(piste.id) || listed.has(piste.id)))
    .sort(
      (a, b) =>
        Number(reserve(a)) - Number(reserve(b)) ||
        setup.pistes.indexOf(a) - setup.pistes.indexOf(b),
    );
  // a whole-column span, its start rounded down and its end up: times need
  // not fall on the five-minute columns (a pool of 89 minutes ends at 10:29),
  // and a fractional line is invalid CSS that drops the whole placement
  const span = (start: number, end: number) => {
    const first = Math.floor((start - from) / STEP);
    const last = Math.ceil((end - from) / STEP);
    return `${first + 2} / span ${Math.max(last - first, 1)}`;
  };
  // segments abut: their spans round to the nearest column, so one ending
  // at 16:03 and the next starting there share a line rather than overlap
  const band = (start: number, end: number) => {
    const first = Math.round((start - from) / STEP);
    const last = Math.round((end - from) / STEP);
    return `${first + 2} / span ${Math.max(last - first, 1)}`;
  };
  // the band takes the row under the hours where there are segments
  const firstPiste = spans.length > 0 ? 3 : 2;
  const pisteRows = `${firstPiste} / span ${Math.max(pistes.length, 1)}`;
  const slugs = new Map(setup.disciplines.map((d) => [d.id, d.slug]));
  const mark = new Map(changes.map((c) => [c.activity, c.kind]));
  const hours: number[] = [];
  for (let h = from; h < to; h += 60) hours.push(h);

  return (
    <div className="floor-grid-band">
      <div
        className="floor-grid"
        style={{ gridTemplateColumns: `5.5rem repeat(${columns}, minmax(0.6rem, 1fr))` }}
      >
        <span className="floor-grid-corner" />
        {hours.map((h) => (
          <span
            key={h}
            className="floor-grid-hour"
            style={{ gridColumn: `${(h - from) / STEP + 2} / span ${60 / STEP}` }}
          >
            {`${String(h / 60).padStart(2, "0")}:00`}
          </span>
        ))}
        {spans.length > 0 && <span className="floor-grid-corner" style={{ gridRow: 2 }} />}
        {spans.map((segment) => (
          <span
            key={`band-${segment.start}-${segment.name}`}
            className="floor-grid-segment"
            style={{ gridRow: 2, gridColumn: band(minutes(segment.start), minutes(segment.end)) }}
            title={`${segment.name} ${segment.start}–${segment.end}`}
          >
            {segment.name}
            {segment.lanes.length > 0 && (
              <span className="muted"> ({segment.lanes.join(" | ")})</span>
            )}
          </span>
        ))}
        {spans
          .filter((segment) => !segment.has_items)
          .map((segment) => (
            <span
              key={`ceremony-${segment.start}-${segment.name}`}
              className="floor-grid-ceremony"
              style={{
                gridRow: pisteRows,
                gridColumn: band(minutes(segment.start), minutes(segment.end)),
              }}
            >
              {segment.name}
            </span>
          ))}
        {spans
          .filter((segment) => segment.has_items && segment.end > segment.content_end)
          .map((segment) => (
            <span
              key={`slack-${segment.start}-${segment.name}`}
              className="floor-grid-slack"
              style={{
                gridRow: pisteRows,
                gridColumn: band(minutes(segment.content_end), minutes(segment.end)),
              }}
            >
              {t("floor.schedule.slack")}
            </span>
          ))}
        {spans
          .filter((segment) => segment.idle_before > 0)
          .map((segment) => (
            <span
              key={`idle-${segment.start}-${segment.name}`}
              className="floor-grid-idle"
              style={{
                gridRow: pisteRows,
                gridColumn: band(
                  minutes(segment.start) - segment.idle_before,
                  minutes(segment.start),
                ),
              }}
            >
              {t("floor.schedule.idle")}
            </span>
          ))}
        {pistes.map((piste, row) => {
          const line = row + firstPiste;
          const here = all.filter((a) => a.piste_id === piste.id);
          return [
            <span key={`p-${piste.id}`} className="floor-grid-piste" style={{ gridRow: line }}>
              {piste.name}
              {reserve(piste) && <span className="muted"> {t("floor.schedule.reserve")}</span>}
            </span>,
            ...here.map((activity) => {
              const kind = gone.includes(activity) ? "removed" : mark.get(activity.id);

              const label = activityLabel(activity, slugs.get(activity.discipline_id) ?? "");
              const content = (
                <>
                  {label}
                  {officials?.get(activity.id) && (
                    <span className="floor-grid-officials"> · {officials.get(activity.id)}</span>
                  )}
                  {kind && (
                    <span className="floor-grid-mark"> {t(`floor.schedule.change.${kind}`)}</span>
                  )}
                </>
              );
              const cell = {
                className: `floor-grid-activity${kind ? ` floor-grid-${kind}` : ""}`,
                style: {
                  gridRow: line,
                  gridColumn: span(minutes(activity.start), minutes(activity.end)),
                },
                title: `${label} ${activity.start}–${activity.end}`,
              };
              return (
                <span key={`${kind ?? "a"}-${activity.id}`} {...cell}>
                  {content}
                </span>
              );
            }),
          ];
        })}
      </div>
    </div>
  );
}
