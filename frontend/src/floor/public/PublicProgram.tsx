import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { type ProgramItem, type PublicProgramData, publicFloorApi } from "../floorApi";

/** An item's label as a translation key and its values. */
function itemLabel(item: ProgramItem): [string, Record<string, number>] {
  if (item.kind === "pool") return ["floor.public.pool", { number: item.ordinal }];
  if (item.final) return ["floor.public.final", {}];
  return ["floor.public.round", { round: item.round }];
}

const NOTHING: PublicProgramData = { segments: [], disciplines: [] };

/** Program: the published plan, first each day's segments with their
 *  planned starts, then by discipline its times in the tournament's zone and
 *  its slip once the day runs (spec floor-public). */
export function PublicProgram({ slug }: { slug: string }) {
  const { t } = useTranslation();
  const [data, setData] = useState<PublicProgramData | null>(null);
  useEffect(() => {
    publicFloorApi.program(slug).then(setData, () => setData(NOTHING));
  }, [slug]);
  if (data === null) return <p>{t("common.loading")}</p>;
  const days = [...new Set(data.segments.map((s) => s.day))];
  return (
    <div className="floor-public">
      {days.length > 0 && (
        <section>
          <h2>{t("floor.public.day")}</h2>
          <table className="sheet-table">
            <tbody>
              {data.segments.map((segment) => (
                <tr key={`${segment.day}-${segment.start}-${segment.name}`}>
                  {days.length > 1 && <td>{segment.day}</td>}
                  <td>{segment.start}</td>
                  <th scope="row">{segment.name}</th>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
      {data.disciplines.map((discipline) => (
        <section key={discipline.slug}>
          <h2>
            {discipline.discipline}
            {discipline.slip !== null && discipline.slip > 0 && (
              <span className="muted"> {t("floor.public.slip", { count: discipline.slip })}</span>
            )}
          </h2>
          <table className="sheet-table">
            <tbody>
              {discipline.items.map((item) => (
                <tr key={`${item.kind}-${item.round}-${item.ordinal}-${item.start}`}>
                  <td>{item.day}</td>
                  <td>
                    {item.start}–{item.end}
                  </td>
                  <th scope="row">{t(...itemLabel(item))}</th>
                  <td>{item.piste}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      ))}
    </div>
  );
}
