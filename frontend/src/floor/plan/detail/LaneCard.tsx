import { IconX } from "@tabler/icons-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import type { FloorDiscipline, FloorLane, FloorPiste, SkeletonItem } from "../../floorApi";
import { FieldNote } from "../../setup/shared";
import { itemsOf } from "../skeleton/skeleton";
import { PisteToggle, tierOf, withTier } from "./PisteToggle";

/** One lane of the selected segment on the Kostra tab: its name where the
 *  segment is split, its pistes cycling through their tiers, and its
 *  disciplines, each with its items as toggles (spec floor-plan, The
 *  skeleton is edited on the Kostra tab). Removing the only lane leaves a
 *  ceremony. */
export function LaneCard({
  lane,
  split,
  disciplines,
  takesFrom,
  pistes,
  elsewhere,
  order,
  errorAt,
  onChange,
  onRemove,
}: {
  lane: FloorLane;
  split: boolean;
  disciplines: FloorDiscipline[];
  takesFrom: Map<number, number | null>;
  pistes: FloorPiste[];
  /** piste id → the other lane of this segment that uses it */
  elsewhere: Map<number, string>;
  /** tone class per discipline */
  order: (discipline: number) => string;
  errorAt: (field: string) => string | null;
  onChange: (lane: FloorLane) => void;
  onRemove: () => void;
}) {
  const { t } = useTranslation();
  const [added, setAdded] = useState<number[]>([]);
  const label = lane.name || t("floor.plan.skeleton.lane");
  const pisteOrder = pistes.flatMap((p) => (p.id === null ? [] : [p.id]));
  const listed = disciplines.filter(
    (d) => lane.items.some((i) => i.discipline_id === d.id) || added.includes(d.id),
  );
  const rest = disciplines.filter((d) => !listed.includes(d));
  const first = lane.items[0]?.discipline_id;
  const has = (discipline: number, item: SkeletonItem) =>
    lane.items.some((i) => i.discipline_id === discipline && i.item === item);

  function tick(discipline: number, item: SkeletonItem) {
    const others = lane.items.filter((i) => !(i.discipline_id === discipline && i.item === item));
    const on = !has(discipline, item);
    onChange({ ...lane, items: on ? [...others, { discipline_id: discipline, item }] : others });
  }

  const pisteError =
    errorAt("pistes") ??
    lane.pistes.map((_, m) => errorAt(`pistes.${m}`)).find((text) => text !== null) ??
    null;
  const itemError =
    lane.items.map((_, m) => errorAt(`items.${m}`)).find((text) => text !== null) ?? null;

  return (
    <div className={`floor-lane-card ${first === undefined ? "" : order(first)}`}>
      <div className="floor-lane-card-head">
        {split ? (
          <input
            aria-label={t("floor.plan.skeleton.laneName")}
            value={lane.name ?? ""}
            maxLength={80}
            aria-invalid={errorAt("name") !== null}
            onChange={(event) => onChange({ ...lane, name: event.target.value })}
          />
        ) : (
          <span className="floor-lane-card-title">{t("floor.plan.detail.fencing")}</span>
        )}
        <button
          type="button"
          className="row-action"
          title={t("floor.plan.skeleton.removeLane")}
          onClick={onRemove}
        >
          <IconX size={16} stroke={1.5} aria-hidden="true" />
          <span className="visually-hidden">{t("floor.plan.skeleton.removeLane")}</span>
        </button>
      </div>
      <FieldNote text={errorAt("name")} />
      {pistes.length === 0 ? (
        <p className="muted">{t("floor.plan.skeleton.noPistes")}</p>
      ) : (
        <fieldset className="floor-piste-row">
          <legend className="visually-hidden">{t("floor.plan.skeleton.pistes")}</legend>
          {pistes.map((piste) =>
            piste.id === null ? null : (
              <PisteToggle
                key={piste.id}
                name={piste.name}
                tier={tierOf(lane.pistes, piste.id)}
                lane={label}
                elsewhere={elsewhere.get(piste.id)}
                onChange={(tier) =>
                  piste.id !== null &&
                  onChange({ ...lane, pistes: withTier(lane.pistes, piste.id, tier, pisteOrder) })
                }
              />
            ),
          )}
        </fieldset>
      )}
      <FieldNote text={pisteError} />
      {listed.map((discipline) => (
        <fieldset key={discipline.id} className="floor-lane-discipline">
          <legend>{discipline.name}</legend>
          {itemsOf(takesFrom.get(discipline.id)).map((item) => (
            <button
              key={item}
              type="button"
              className="floor-item-toggle"
              aria-pressed={has(discipline.id, item)}
              aria-label={`${label}: ${discipline.name}, ${t(`floor.plan.workbench.itemName.${item}`)}`}
              onClick={() => tick(discipline.id, item)}
            >
              {t(`floor.plan.workbench.itemName.${item}`)}
            </button>
          ))}
        </fieldset>
      ))}
      <FieldNote text={itemError} />
      {rest.length > 0 && (
        <select
          className="floor-lane-add-discipline"
          aria-label={t("floor.plan.detail.addDiscipline")}
          value=""
          onChange={(event) => {
            const id = Number(event.target.value);
            if (id) setAdded([...added, id]);
          }}
        >
          <option value="">{t("floor.plan.detail.addDiscipline")}</option>
          {rest.map((d) => (
            <option key={d.id} value={d.id}>
              {d.name}
            </option>
          ))}
        </select>
      )}
    </div>
  );
}
