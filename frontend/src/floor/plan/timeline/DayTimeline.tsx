import { type CSSProperties, useState } from "react";
import { useTranslation } from "react-i18next";

import { type Block, type Column, clockOf, rowsOf, toneOf } from "./model";

/** Editing the order on the Kostra tab; absent on a variant's tab. */
export interface TimelineEditing {
  onMove: (from: number, to: number) => void;
  onInsert: (at: number) => void;
  onAddLane: (index: number) => void;
}

function pct(value: number, from: number, span: number): string {
  return `${((value - from) / span) * 100}%`;
}

/** One day drawn left to right from its start to its end (spec floor-plan,
 *  The day is drawn as a timeline): an hour scale, each segment a column
 *  headed by its number and name, its lanes as rows, a ceremony as one
 *  block across them, windows as brackets under the scale. Static markup
 *  laid out in percentages of the day; the scroll keeps it readable. */
export function DayTimeline({
  columns,
  dayStart,
  dayEnd,
  order,
  selected,
  linked,
  flagged,
  reserveOf,
  editing,
  endLabel,
  onSelect,
  onLink,
}: {
  columns: Column[];
  /** minutes since midnight */
  dayStart: number;
  dayEnd: number;
  /** discipline ids in the tournament's order, for their colours */
  order: number[];
  selected: number;
  /** the item whose parts are marked */
  linked: string | null;
  /** segment indexes holding something to correct */
  flagged: ReadonlySet<number>;
  /** segment indexes where the variant calls a reserve referee */
  reserveOf: ReadonlySet<number>;
  editing?: TimelineEditing;
  /** the day's end as the variant plans it */
  endLabel?: string;
  onSelect: (index: number) => void;
  onLink: (itemKey: string | null) => void;
}) {
  const { t } = useTranslation();
  const [dragged, setDragged] = useState<number | null>(null);
  const from = dayStart;
  const to = Math.max(dayEnd, ...columns.map((c) => c.end));
  const span = Math.max(to - from, 60);
  const rows = Math.max(1, ...columns.map(rowsOf)) + (editing ? 1 : 0);
  const hours: number[] = [];
  for (let h = Math.ceil(from / 60) * 60; h <= to; h += 60) hours.push(h);
  const style = { "--timeline-hours": span / 60, "--timeline-rows": rows } as CSSProperties;

  function block(b: Block, column: Column) {
    const left = pct(b.start, column.start, Math.max(column.end - column.start, 1));
    const width = pct(b.end, b.start, Math.max(column.end - column.start, 1));
    const place = { left, width };
    if (b.kind === "slack" || b.kind === "range") {
      return (
        <div key={b.key} className={`floor-tl-block floor-tl-${b.kind}`} style={place}>
          {b.line}
        </div>
      );
    }
    const tone = b.disciplines[0] === undefined ? "" : toneOf(b.disciplines[0], order);
    const classes = [
      "floor-tl-block",
      `floor-tl-${b.kind}`,
      tone,
      b.others.length > 0 ? "floor-tl-split" : "",
      linked !== null && b.itemKey === linked ? "floor-tl-linked" : "",
    ];
    return (
      <button
        key={b.key}
        type="button"
        className={classes.filter((c) => c).join(" ")}
        style={place}
        onClick={() => {
          onSelect(column.index);
          onLink(b.itemKey === linked ? null : b.itemKey);
        }}
      >
        <span className="floor-tl-title">
          {b.title}
          {b.others.length > 0 && <span className="floor-tl-others"> → {b.others.join(", ")}</span>}
        </span>
        <span className="floor-tl-line">{b.line}</span>
      </button>
    );
  }

  return (
    <div className="floor-timeline-scroll">
      <div className="floor-timeline" style={style}>
        <div className="floor-tl-scale" aria-hidden="true">
          {hours.map((h) => (
            <span key={h} style={{ left: pct(h, from, span) }}>
              {clockOf(h)}
            </span>
          ))}
        </div>
        <div className="floor-tl-heads">
          {columns.map((column) => (
            <div
              key={column.index}
              className="floor-tl-head"
              style={{
                left: pct(column.start, from, span),
                width: pct(column.end, column.start, span),
              }}
            >
              <button
                type="button"
                className={column.index === selected ? "floor-tl-pick selected" : "floor-tl-pick"}
                aria-pressed={column.index === selected}
                draggable={editing !== undefined}
                onDragStart={editing ? () => setDragged(column.index) : undefined}
                onDragOver={editing ? (event) => event.preventDefault() : undefined}
                onDrop={
                  editing
                    ? () => {
                        if (dragged !== null && dragged !== column.index)
                          editing.onMove(dragged, column.index);
                        setDragged(null);
                      }
                    : undefined
                }
                onClick={() => onSelect(column.index)}
              >
                <span className="floor-tl-number">{column.index + 1}</span>{" "}
                <span className={column.end - column.start < 25 ? "visually-hidden" : ""}>
                  {column.name}
                </span>
              </button>
              <span className="floor-tl-times">
                {column.head ?? clockOf(column.start)}
                {column.idleBefore > 0 &&
                  ` · ${t("floor.plan.timeline.idle", { minutes: column.idleBefore })}`}
              </span>
              {flagged.has(column.index) && (
                <span className="floor-missing">{t("floor.plan.workbench.dayFlagged")}</span>
              )}
              {reserveOf.has(column.index) && (
                <span className="floor-missing">{t("floor.plan.workbench.referees.reserve")}</span>
              )}
              {editing && (
                <button
                  type="button"
                  className="floor-tl-insert"
                  title={t("floor.plan.timeline.insert")}
                  onClick={() => editing.onInsert(column.index)}
                >
                  +<span className="visually-hidden">{t("floor.plan.timeline.insert")}</span>
                </button>
              )}
            </div>
          ))}
        </div>
        <div className="floor-tl-body">
          {columns.map((column) => (
            <div
              key={column.index}
              className={column.index === selected ? "floor-tl-column selected" : "floor-tl-column"}
              style={{
                left: pct(column.start, from, span),
                width: pct(column.end, column.start, span),
              }}
            >
              {column.ceremony ? (
                <button
                  type="button"
                  className={
                    column.end - column.start < 25
                      ? "floor-tl-ceremony floor-tl-vertical"
                      : "floor-tl-ceremony"
                  }
                  onClick={() => onSelect(column.index)}
                >
                  <span className="floor-tl-title">{column.name}</span>
                  <span className="floor-tl-line">{column.note}</span>
                </button>
              ) : (
                column.lanes.map((lane, k) => (
                  // biome-ignore lint/suspicious/noArrayIndexKey: lanes are positional within a segment
                  <div key={k} className="floor-tl-lane">
                    {lane.tracks.map((track, j) => (
                      // biome-ignore lint/suspicious/noArrayIndexKey: tracks are positional within a lane
                      <div key={j} className="floor-tl-track">
                        {track.map((b) => block(b, column))}
                      </div>
                    ))}
                  </div>
                ))
              )}
              {editing && !column.ceremony && (
                <button
                  type="button"
                  className="floor-tl-add-lane"
                  onClick={() => {
                    onSelect(column.index);
                    editing.onAddLane(column.index);
                  }}
                >
                  {t("floor.plan.timeline.addLane")}
                </button>
              )}
            </div>
          ))}
          {endLabel !== undefined && <span className="floor-tl-end">{endLabel}</span>}
        </div>
        <div className="floor-tl-windows">
          {columns.flatMap((column) =>
            column.window === null
              ? []
              : [
                  <span
                    key={column.index}
                    className="floor-tl-window"
                    style={{
                      left: pct(column.window[0], from, span),
                      width: pct(column.window[1], column.window[0], span),
                    }}
                  >
                    <span className="floor-tl-window-label">
                      {t("floor.plan.timeline.window", {
                        name: column.name,
                        from: clockOf(column.window[0]),
                        to: clockOf(column.window[1]),
                      })}
                    </span>
                  </span>,
                ],
          )}
        </div>
      </div>
    </div>
  );
}
