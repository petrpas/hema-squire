import { useTranslation } from "react-i18next";

import type { FloorDiscipline, PinnedK, SkeletonDay } from "../../floorApi";
import { placeMissing } from "../missing";
import { PoolCountSelect } from "../PoolCountSelect";
import { itemsOf } from "../skeleton/skeleton";

/** Kostra's context box (spec floor-plan, Kostra's context box checks the
 *  skeleton): where each item is listed, in words ("úsek 3", "den 1, úsek
 *  3"), or "chybí", with each discipline's pool count as a fixed planner
 *  constraint of the draft; then each refusal of the last ask and each
 *  incomplete point, naming its segment. Nothing beyond these. */
export function SkeletonCheck({
  days,
  disciplines,
  takesFrom,
  errors,
  errorText,
  missing,
  k,
  counts,
  onK,
}: {
  days: SkeletonDay[];
  disciplines: FloorDiscipline[];
  takesFrom: Map<number, number | null>;
  /** the last refused save's field paths */
  errors: string[];
  errorText: (path: string) => string | null;
  /** what the stored skeleton leaves incomplete */
  missing: string[];
  /** the draft's pinned pool counts */
  k: PinnedK;
  /** the pool counts the planner considers, by discipline */
  counts: Record<string, number[]>;
  onK: (discipline: number, k: number | null) => void;
}) {
  const { t } = useTranslation();
  const names = new Map(disciplines.map((d) => [d.id, d.name]));
  const where = (day: number, segment: number) => {
    const name = days[day]?.segments[segment]?.name ?? "";
    return days.length > 1
      ? t("floor.plan.check.whereDay", { day: day + 1, number: segment + 1, name })
      : t("floor.plan.check.where", { number: segment + 1, name });
  };

  function listing(discipline: number, item: string): string | null {
    const out: string[] = [];
    for (const [d, day] of days.entries()) {
      const numbers = day.segments.flatMap((segment, s) =>
        segment.lanes.some((lane) =>
          lane.items.some((i) => i.discipline_id === discipline && i.item === item),
        )
          ? [s + 1]
          : [],
      );
      if (numbers.length === 0) continue;
      const segments = t("floor.plan.check.segments", {
        count: numbers.length,
        numbers: numbers.join(", "),
      });
      out.push(days.length > 1 ? t("floor.plan.check.day", { day: d + 1, segments }) : segments);
    }
    return out.length > 0 ? out.join("; ") : null;
  }

  const refusals = errors.flatMap((path) => {
    const text = errorText(path);
    if (text === null) return [];
    const [day, kind, segment] = path.split(".");
    if (kind === "segments" && segment !== undefined) {
      return [`${where(Number(day), Number(segment))}: ${text}`];
    }
    return [text];
  });
  const incomplete = placeMissing(t, missing, days, names).map((p) =>
    p.at === null ? p.text : `${where(p.at.day, p.at.segment)}: ${p.text}`,
  );

  return (
    <section className="floor-context" aria-label={t("floor.plan.check.title")}>
      <h3 className="floor-detail-label">{t("floor.plan.check.title")}</h3>
      <table className="sheet-table floor-check-table">
        <caption className="floor-detail-label">{t("floor.plan.check.listed")}</caption>
        <thead>
          <tr>
            <th scope="col">{t("floor.setup.serves.discipline")}</th>
            {(["pools", "elim", "finals"] as const).map((item) => (
              <th key={item} scope="col">
                {t(`floor.plan.workbench.itemName.${item}`)}
              </th>
            ))}
            <th scope="col">{t("floor.plan.check.k")}</th>
          </tr>
        </thead>
        <tbody>
          {disciplines.map((d) => {
            const own = itemsOf(takesFrom.get(d.id));
            return (
              <tr key={d.id}>
                <th scope="row">{d.name}</th>
                {(["pools", "elim", "finals"] as const).map((item) => {
                  if (!own.includes(item)) {
                    return (
                      <td key={item} className="muted">
                        —
                      </td>
                    );
                  }
                  const found = listing(d.id, item);
                  return (
                    <td key={item} className={found === null ? "floor-missing" : "floor-check-at"}>
                      {found ?? t("floor.plan.check.none")}
                    </td>
                  );
                })}
                <td>
                  {own.includes("pools") ? (
                    <PoolCountSelect
                      name={d.name}
                      value={k[String(d.id)] ?? null}
                      counts={counts[String(d.id)]}
                      onChange={(value) => onK(d.id, value)}
                    />
                  ) : (
                    <span className="muted">—</span>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      {refusals.length + incomplete.length > 0 ? (
        <ul className="floor-check-list">
          {refusals.map((text) => (
            <li key={`r-${text}`} className="floor-missing">
              {text}
            </li>
          ))}
          {incomplete.map((text) => (
            <li key={`i-${text}`} className="floor-missing">
              {text}
            </li>
          ))}
        </ul>
      ) : (
        <p className="muted">{t("floor.plan.check.fine")}</p>
      )}
    </section>
  );
}
