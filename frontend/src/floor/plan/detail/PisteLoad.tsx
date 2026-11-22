import { useTranslation } from "react-i18next";

import type { FloorFormat, FloorPiste, PlanActivity } from "../../floorApi";
import { minutesOf } from "../timeline/model";

interface LoadRow {
  name: string;
  share: number;
}

function LoadRows({ label, rows }: { label: string; rows: LoadRow[] }) {
  return (
    <>
      <span className="floor-detail-label">{label}</span>
      <dl>
        {rows.map((row) => (
          <div key={row.name}>
            <dt>{row.name}</dt>
            <dd>
              <span className="floor-load-bar" aria-hidden="true">
                <span style={{ width: `${row.share}%` }} />
              </span>
              {row.share} %
            </dd>
          </div>
        ))}
      </dl>
    </>
  );
}

function share(used: number, capacity: number): number {
  return capacity <= 0 ? 0 : Math.min(100, Math.round((used / capacity) * 100));
}

/** The load of the selected segment (spec floor-plan, A segment's detail):
 *  each piste with the share of the segment's span it is in use, and, with
 *  officials planned, the referees and the main referees the same way — the
 *  referee-minutes its bouts need against the day's referees over the span,
 *  and the piste-minutes running against its main referees. */
export function PisteLoad({
  acts,
  start,
  end,
  pistes,
  formats,
  referees,
}: {
  acts: PlanActivity[];
  /** minutes since midnight */
  start: number;
  end: number;
  pistes: FloorPiste[];
  formats: FloorFormat[];
  /** the day's referees, where officials are planned */
  referees?: { available: number; main: number };
}) {
  const { t } = useTranslation();
  const span = Math.max(end - start, 1);
  const minutes = (a: PlanActivity) => minutesOf(a.end) - minutesOf(a.start);
  const used = [...new Set(acts.map((a) => a.piste_id))];
  const pisteRows = pistes
    .filter((p) => p.id !== null && used.includes(p.id))
    .map((p) => ({
      name: p.name,
      share: share(
        acts.filter((a) => a.piste_id === p.id).reduce((sum, a) => sum + minutes(a), 0),
        span,
      ),
    }));
  if (pisteRows.length === 0) return null;

  const need = (a: PlanActivity) => {
    const format = formats.find((f) => f.discipline_id === a.discipline_id);
    return a.kind === "pool" ? (format?.referees_pool ?? 1) : (format?.referees_elim ?? 1);
  };
  const running = acts.reduce((sum, a) => sum + minutes(a), 0);
  const refereeRows =
    referees === undefined
      ? []
      : [
          {
            name: t("floor.plan.detail.referees"),
            share: share(
              acts.reduce((sum, a) => sum + minutes(a) * need(a), 0),
              referees.available * span,
            ),
          },
          { name: t("floor.plan.detail.mains"), share: share(running, referees.main * span) },
        ];

  return (
    <div className="floor-lane-card floor-piste-load">
      <LoadRows label={t("floor.plan.detail.load")} rows={pisteRows} />
      {refereeRows.length > 0 && (
        <LoadRows label={t("floor.plan.detail.refereeLoad")} rows={refereeRows} />
      )}
    </div>
  );
}
