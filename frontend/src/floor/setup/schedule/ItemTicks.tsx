import { useTranslation } from "react-i18next";

import type { FloorDiscipline, LaneItem, SkeletonItem } from "../../floorApi";
import { ITEMS, itemsOf } from "./skeleton";

/** Which items a lane may hold: per discipline its pools, elimination and
 *  finals. An item may be ticked in several segments; it runs in any of them
 *  and ends in the last (spec floor-day-skeleton, Items are listed in
 *  segments, and the last listing is the deadline). A discipline that takes
 *  its pools over has no pools to tick. */
export function ItemTicks({
  items,
  disciplines,
  takesFrom,
  label,
  onChange,
}: {
  items: LaneItem[];
  disciplines: FloorDiscipline[];
  takesFrom: Map<number, number | null>;
  /** names the lane for a screen reader */
  label: string;
  onChange: (items: LaneItem[]) => void;
}) {
  const { t } = useTranslation();
  const has = (discipline: number, item: SkeletonItem) =>
    items.some((i) => i.discipline_id === discipline && i.item === item);

  function tick(discipline: number, item: SkeletonItem, on: boolean) {
    const rest = items.filter((i) => !(i.discipline_id === discipline && i.item === item));
    onChange(on ? [...rest, { discipline_id: discipline, item }] : rest);
  }

  return (
    <table className="sheet-table floor-items">
      <thead>
        <tr>
          <th scope="col">{t("floor.setup.serves.discipline")}</th>
          {ITEMS.map((item) => (
            <th key={item} scope="col">
              {t(`floor.setup.skeleton.item.${item}`)}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {disciplines.map((discipline) => {
          const own = itemsOf(takesFrom.get(discipline.id));
          return (
            <tr key={discipline.id}>
              <th scope="row">{discipline.name}</th>
              {ITEMS.map((item) => (
                <td key={item}>
                  {own.includes(item) ? (
                    <input
                      type="checkbox"
                      aria-label={`${label}: ${discipline.name}, ${t(`floor.setup.skeleton.item.${item}`)}`}
                      checked={has(discipline.id, item)}
                      onChange={(event) => tick(discipline.id, item, event.target.checked)}
                    />
                  ) : (
                    <span className="muted">—</span>
                  )}
                </td>
              ))}
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}
