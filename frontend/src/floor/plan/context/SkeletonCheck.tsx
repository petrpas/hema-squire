import { useTranslation } from "react-i18next";

import type { FloorDiscipline, SkeletonDay } from "../../floorApi";
import { placeMissing } from "../missing";
import { itemsOf } from "../skeleton/skeleton";

/** Kostra's context box (spec floor-plan, Kostra's context box checks the
 *  skeleton): where each item is listed, as day and segment numbers, or
 *  "chybí"; then each refusal of the last ask and each incomplete point,
 *  naming its segment. Nothing beyond these. */
export function SkeletonCheck({
  days,
  disciplines,
  takesFrom,
  errors,
  errorText,
  missing,
}: {
  days: SkeletonDay[];
  disciplines: FloorDiscipline[];
  takesFrom: Map<number, number | null>;
  /** the last refused save's field paths */
  errors: string[];
  errorText: (path: string) => string | null;
  /** what the stored skeleton leaves incomplete */
  missing: string[];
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
      if (numbers.length > 0) out.push(`D${d + 1} · ${numbers.join(", ")}`);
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
