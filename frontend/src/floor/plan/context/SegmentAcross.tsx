import { useTranslation } from "react-i18next";

import type { Pin, SegmentPlan, Variant } from "../../floorApi";
import { shortName } from "../timeline/model";
import { segmentOfActivity, segmentsOf } from "../timeline/variantColumns";

export interface ShownVariant {
  /** "V1", or "Prac." for the working version's own tab */
  short: string;
  variant: Variant;
}

/** The selected segment across every variant (spec floor-plan, The
 *  variant's context box): its planned times, each discipline's pools in it
 *  as "N ze M", marked where k is pinned, and the day's end; the shown
 *  variant's row marked. */
export function SegmentAcross({
  variants,
  shown,
  date,
  segmentId,
  index,
  names,
  pins,
}: {
  variants: ShownVariant[];
  shown: number;
  date: string;
  segmentId: number | null;
  /** the segment's index in the day, where it has no id */
  index: number;
  names: Map<number, string>;
  pins: Pin[];
}) {
  const { t } = useTranslation();
  const find = (variant: Variant): SegmentPlan | undefined => {
    const day = segmentsOf(variant).filter((s) => s.day === date);
    return (
      (segmentId === null ? undefined : day.find((s) => s.segment_id === segmentId)) ?? day[index]
    );
  };
  const rows = variants.map((v) => {
    const segment = find(v.variant);
    const here = segment
      ? v.variant.activities.filter(
          (a) => a.kind === "pool" && segmentOfActivity(a, segmentsOf(v.variant)) === segment,
        )
      : [];
    return { ...v, segment, here };
  });
  const disciplines = [...new Set(rows.flatMap((r) => r.here.map((a) => a.discipline_id)))];
  const pinned = new Set(pins.filter((p) => p.kind === "k").map((p) => p.target));
  const name = rows.find((r) => r.segment)?.segment?.name ?? "";

  return (
    <section className="floor-context" aria-label={t("floor.plan.across.title", { name })}>
      <h3 className="floor-detail-label">{t("floor.plan.across.title", { name })}</h3>
      <table className="sheet-table floor-across">
        <thead>
          <tr>
            <th scope="col">{t("floor.plan.across.variant")}</th>
            <th scope="col">{t("floor.plan.across.time")}</th>
            {disciplines.map((d) => (
              <th key={d} scope="col" title={names.get(d)}>
                {t("floor.plan.across.pools", { name: shortName(names.get(d) ?? String(d)) })}
              </th>
            ))}
            <th scope="col">{t("floor.plan.across.end")}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={row.short} className={i === shown ? "floor-across-shown" : undefined}>
              <th scope="row">{row.short}</th>
              <td>{row.segment ? `${row.segment.start}–${row.segment.end}` : "—"}</td>
              {disciplines.map((d) => {
                const k = row.variant.choices.find((c) => c.discipline_id === d)?.k ?? 0;
                const n = row.here.filter((a) => a.discipline_id === d).length;
                return (
                  <td key={d}>
                    {t("floor.plan.across.count", { here: n, total: k })}
                    {pinned.has(String(d)) && (
                      <span className="floor-pin-mark" title={t("floor.plan.detail.pinned")}>
                        {" "}
                        ●
                      </span>
                    )}
                  </td>
                );
              })}
              <td>{row.variant.metrics.last_end[date] ?? "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {pinned.size > 0 && <p className="muted">{t("floor.plan.across.pinNote")}</p>}
    </section>
  );
}
