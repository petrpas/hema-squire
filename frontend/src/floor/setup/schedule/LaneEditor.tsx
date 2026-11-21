import { IconX } from "@tabler/icons-react";
import { useTranslation } from "react-i18next";

import type { FloorDiscipline, FloorLane, FloorPiste } from "../../floorApi";
import { FieldNote } from "../shared";
import { ItemTicks } from "./ItemTicks";
import { PisteChoice } from "./PisteChoice";

/** One lane of a segment: its name where the segment is split, its pistes
 *  and its items (spec floor-day-skeleton, A segment may split into parallel
 *  lanes). An undivided segment is one unnamed lane. */
export function LaneEditor({
  lane,
  split,
  disciplines,
  pistes,
  takesFrom,
  elsewhere,
  errorAt,
  onChange,
  onRemove,
}: {
  lane: FloorLane;
  split: boolean;
  disciplines: FloorDiscipline[];
  pistes: FloorPiste[];
  takesFrom: Map<number, number | null>;
  elsewhere: Map<number, string>;
  /** a field's error, relative to the lane: `name`, `pistes.0` */
  errorAt: (field: string) => string | null;
  onChange: (lane: FloorLane) => void;
  onRemove?: () => void;
}) {
  const { t } = useTranslation();
  const label = lane.name || t("floor.setup.skeleton.lane");
  const pisteError =
    errorAt("pistes") ??
    lane.pistes.map((_, m) => errorAt(`pistes.${m}`)).find((text) => text !== null) ??
    null;
  const itemError =
    lane.items.map((_, m) => errorAt(`items.${m}`)).find((text) => text !== null) ?? null;

  return (
    <div className="floor-lane">
      {split && (
        <div className="floor-lane-head">
          <label>
            {t("floor.setup.skeleton.laneName")}
            <input
              value={lane.name ?? ""}
              maxLength={80}
              aria-invalid={errorAt("name") !== null}
              onChange={(event) => onChange({ ...lane, name: event.target.value })}
            />
          </label>
          {onRemove && (
            <button
              type="button"
              className="row-action"
              title={t("floor.setup.skeleton.removeLane")}
              onClick={onRemove}
            >
              <IconX size={16} stroke={1.5} aria-hidden="true" />
              <span className="visually-hidden">{t("floor.setup.skeleton.removeLane")}</span>
            </button>
          )}
          <FieldNote text={errorAt("name")} />
        </div>
      )}
      <div className="floor-lane-part">
        <span className="floor-lane-label">{t("floor.setup.skeleton.pistes")}</span>
        <PisteChoice
          chosen={lane.pistes}
          pistes={pistes}
          elsewhere={elsewhere}
          label={label}
          onChange={(chosen) => onChange({ ...lane, pistes: chosen })}
        />
        <FieldNote text={pisteError} />
      </div>
      <div className="floor-lane-part">
        <span className="floor-lane-label">{t("floor.setup.skeleton.items")}</span>
        <ItemTicks
          items={lane.items}
          disciplines={disciplines}
          takesFrom={takesFrom}
          label={label}
          onChange={(items) => onChange({ ...lane, items })}
        />
        <FieldNote text={itemError} />
      </div>
    </div>
  );
}
