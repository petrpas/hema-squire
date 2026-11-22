import { useTranslation } from "react-i18next";

import type { FloorPiste, PlanActivity } from "../../floorApi";
import { minutesOf } from "../timeline/model";

interface LoadRow {
  name: string;
  share: number;
}

function LoadRows({
  label,
  rows,
  names = false,
}: {
  label: string;
  rows: LoadRow[];
  /** rows named by a person, not a piste: a wider name column */
  names?: boolean;
}) {
  return (
    <>
      <span className="floor-detail-label">{label}</span>
      <dl className={names ? "floor-load-names" : undefined}>
        {rows.map((row) => (
          <div key={row.name}>
            <dt title={row.name}>{row.name}</dt>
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
 *  officials planned, each referee by name the same way, the most loaded
 *  first, a reserve marked. */
export function PisteLoad({
  acts,
  start,
  end,
  pistes,
  seated,
}: {
  acts: PlanActivity[];
  /** minutes since midnight */
  start: number;
  end: number;
  pistes: FloorPiste[];
  /** the referees seated in the segment, where officials are planned */
  seated?: { name: string; minutes: number; reserve?: boolean }[];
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

  const refereeRows = (seated ?? [])
    .map((r) => ({
      name: r.reserve ? `${r.name} · ${t("floor.plan.detail.reserve")}` : r.name,
      share: share(r.minutes, span),
    }))
    .sort((a, b) => b.share - a.share || a.name.localeCompare(b.name));

  return (
    <div className="floor-lane-card floor-piste-load">
      <LoadRows label={t("floor.plan.detail.load")} rows={pisteRows} />
      {refereeRows.length > 0 && (
        <LoadRows label={t("floor.plan.detail.refereeLoad")} rows={refereeRows} names />
      )}
    </div>
  );
}
