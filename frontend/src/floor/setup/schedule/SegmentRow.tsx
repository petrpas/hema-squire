import { IconArrowDown, IconArrowUp, IconTrash } from "@tabler/icons-react";
import { useTranslation } from "react-i18next";

import type { FloorDiscipline, FloorLane, FloorPiste, FloorSegment } from "../../floorApi";
import { NumberField } from "../NumberField";
import { FieldNote, useKeyList } from "../shared";
import { LaneEditor } from "./LaneEditor";
import { editedLanes, emptyLane } from "./skeleton";

/** One segment of the day: its name, its length (fixed, or a range), an
 *  optional window it lies inside, and its lanes (spec floor-day-skeleton, A
 *  day is an ordered sequence of segments). With nothing ticked it is a
 *  ceremony or a break, and needs a length. */
export function SegmentRow({
  segment,
  number,
  first,
  last,
  disciplines,
  pistes,
  takesFrom,
  errorAt,
  onChange,
  onMove,
  onRemove,
}: {
  segment: FloorSegment;
  number: number;
  first: boolean;
  last: boolean;
  disciplines: FloorDiscipline[];
  pistes: FloorPiste[];
  takesFrom: Map<number, number | null>;
  /** a field's error, relative to the segment: `name`, `lanes.0.pistes` */
  errorAt: (field: string) => string | null;
  onChange: (segment: FloorSegment) => void;
  onMove: (by: -1 | 1) => void;
  onRemove: () => void;
}) {
  const { t } = useTranslation();
  const lanes = editedLanes(segment);
  const laneKeys = useKeyList(lanes.length);
  const fixed = segment.fixed !== null;
  const split = lanes.length > 1;

  function setLanes(next: FloorLane[]) {
    onChange({ ...segment, lanes: next });
  }

  function setMode(toFixed: boolean) {
    onChange(
      toFixed
        ? { ...segment, fixed: segment.min ?? segment.max ?? 60, min: null, max: null }
        : { ...segment, fixed: null, min: segment.fixed, max: null },
    );
  }

  function splitLanes() {
    laneKeys.add();
    const named = lanes.map((lane, i) => ({
      ...lane,
      name: lane.name || t("floor.setup.skeleton.laneNumber", { number: i + 1 }),
    }));
    setLanes([
      ...named,
      emptyLane(t("floor.setup.skeleton.laneNumber", { number: lanes.length + 1 })),
    ]);
  }

  // a piste one lane uses is named beside it in the others
  function elsewhere(index: number): Map<number, string> {
    const out = new Map<number, string>();
    lanes.forEach((lane, i) => {
      if (i === index) return;
      for (const p of lane.pistes) out.set(p.piste_id, lane.name ?? "");
    });
    return out;
  }

  return (
    <fieldset className="floor-segment">
      <legend className="visually-hidden">
        {t("floor.setup.skeleton.segmentNumber", { number })}
      </legend>
      <div className="floor-segment-head">
        <span className="floor-segment-number">{number}.</span>
        <label className="floor-segment-name">
          {t("floor.setup.skeleton.name")}
          <input
            value={segment.name}
            maxLength={80}
            aria-invalid={errorAt("name") !== null}
            onChange={(event) => onChange({ ...segment, name: event.target.value })}
          />
          <FieldNote text={errorAt("name")} />
        </label>
        <div className="row-actions">
          <IconButton
            label={t("floor.setup.pistes.moveUp")}
            disabled={first}
            onClick={() => onMove(-1)}
          >
            <IconArrowUp size={16} stroke={1.5} aria-hidden="true" />
          </IconButton>
          <IconButton label={t("floor.setup.moveDown")} disabled={last} onClick={() => onMove(1)}>
            <IconArrowDown size={16} stroke={1.5} aria-hidden="true" />
          </IconButton>
          <IconButton label={t("floor.setup.skeleton.remove")} onClick={onRemove}>
            <IconTrash size={16} stroke={1.5} aria-hidden="true" />
          </IconButton>
        </div>
      </div>
      <div className="floor-segment-times">
        <fieldset className="floor-ticks">
          <legend>{t("floor.setup.skeleton.length")}</legend>
          <label>
            <input type="radio" checked={fixed} onChange={() => setMode(true)} />
            {t("floor.setup.skeleton.fixed")}
          </label>
          <label>
            <input type="radio" checked={!fixed} onChange={() => setMode(false)} />
            {t("floor.setup.skeleton.range")}
          </label>
        </fieldset>
        {fixed ? (
          <NumberField
            label={t("floor.setup.skeleton.minutes")}
            value={segment.fixed}
            min={1}
            max={1440}
            error={errorAt("fixed")}
            onChange={(value) => onChange({ ...segment, fixed: value ?? 1 })}
          />
        ) : (
          <>
            <NumberField
              label={t("floor.setup.skeleton.min")}
              value={segment.min}
              min={1}
              max={1440}
              error={errorAt("fixed") ?? errorAt("min")}
              onChange={(value) => onChange({ ...segment, min: value })}
            />
            <NumberField
              label={t("floor.setup.skeleton.max")}
              value={segment.max}
              min={1}
              max={1440}
              error={errorAt("max")}
              onChange={(value) => onChange({ ...segment, max: value })}
            />
          </>
        )}
        <label>
          {t("floor.setup.skeleton.windowStart")}
          <input
            type="time"
            value={segment.window_start ?? ""}
            aria-invalid={errorAt("window_start") !== null}
            onChange={(event) => onChange({ ...segment, window_start: event.target.value || null })}
          />
          <FieldNote text={errorAt("window_start")} />
        </label>
        <label>
          {t("floor.setup.skeleton.windowEnd")}
          <input
            type="time"
            value={segment.window_end ?? ""}
            aria-invalid={errorAt("window_end") !== null}
            onChange={(event) => onChange({ ...segment, window_end: event.target.value || null })}
          />
          <FieldNote text={errorAt("window_end")} />
        </label>
      </div>
      <div className={split ? "floor-lanes floor-lanes-split" : "floor-lanes"}>
        {lanes.map((lane, k) => (
          <LaneEditor
            key={laneKeys.keys[k]}
            lane={lane}
            split={split}
            disciplines={disciplines}
            pistes={pistes}
            takesFrom={takesFrom}
            elsewhere={elsewhere(k)}
            errorAt={(field) => errorAt(`lanes.${k}.${field}`)}
            onChange={(next) => setLanes(lanes.map((l, i) => (i === k ? next : l)))}
            onRemove={
              split
                ? () => {
                    laneKeys.remove(k);
                    const rest = lanes.filter((_, i) => i !== k);
                    // one lane left is the segment undivided again
                    setLanes(rest.length === 1 ? rest.map((l) => ({ ...l, name: null })) : rest);
                  }
                : undefined
            }
          />
        ))}
      </div>
      <button type="button" className="link-button" onClick={splitLanes}>
        {split ? t("floor.setup.skeleton.addLane") : t("floor.setup.skeleton.split")}
      </button>
    </fieldset>
  );
}

function IconButton({
  label,
  disabled = false,
  onClick,
  children,
}: {
  label: string;
  disabled?: boolean;
  onClick: () => void;
  children: React.ReactNode;
}) {
  return (
    <button
      type="button"
      className="row-action"
      title={label}
      disabled={disabled}
      onClick={onClick}
    >
      {children}
      <span className="visually-hidden">{label}</span>
    </button>
  );
}
