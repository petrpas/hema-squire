import { IconPlus } from "@tabler/icons-react";
import { useTranslation } from "react-i18next";

import Modal from "../../../Modal";
import type { FloorDay, FloorDiscipline, FloorPiste, FloorSegment } from "../../floorApi";
import { swapped, useKeyList, weekday } from "../shared";
import { SegmentRow } from "./SegmentRow";
import { emptyLane } from "./skeleton";

/** One day's skeleton, edited in a dialog: its segments in order, each with
 *  its length, window, pistes and items (spec floor-day-skeleton). What is
 *  edited is the Rozvrh tab's draft: closing saves nothing. */
export function SkeletonDialog({
  day,
  disciplines,
  pistes,
  takesFrom,
  errorAt,
  onChange,
  onClose,
}: {
  day: FloorDay;
  disciplines: FloorDiscipline[];
  pistes: FloorPiste[];
  takesFrom: Map<number, number | null>;
  /** a field's error, relative to the day: `segments.0.name` */
  errorAt: (field: string) => string | null;
  onChange: (day: FloorDay) => void;
  onClose: () => void;
}) {
  const { t, i18n } = useTranslation();
  const keys = useKeyList(day.segments.length);

  function setSegments(segments: FloorSegment[]) {
    onChange({ ...day, segments });
  }

  function add() {
    keys.add();
    setSegments([
      ...day.segments,
      {
        name: t("floor.setup.skeleton.newSegment"),
        fixed: null,
        min: null,
        max: null,
        window_start: null,
        window_end: null,
        lanes: [emptyLane()],
      },
    ]);
  }

  const title = `${weekday(day.date, i18n.language)} ${new Date(
    `${day.date}T12:00:00`,
  ).toLocaleDateString(i18n.language, { day: "numeric", month: "numeric", year: "numeric" })}`;

  return (
    <Modal onClose={onClose}>
      <div className="modal modal-wide floor-skeleton-dialog">
        <h2>{title}</h2>
        <p className="muted">{t("floor.setup.skeleton.note")}</p>
        {day.segments.length === 0 && <p className="muted">{t("floor.setup.skeleton.empty")}</p>}
        {day.segments.map((segment, j) => (
          <SegmentRow
            key={keys.keys[j]}
            segment={segment}
            number={j + 1}
            first={j === 0}
            last={j === day.segments.length - 1}
            disciplines={disciplines}
            pistes={pistes}
            takesFrom={takesFrom}
            errorAt={(field) => errorAt(`segments.${j}.${field}`)}
            onChange={(next) => setSegments(day.segments.map((s, i) => (i === j ? next : s)))}
            onMove={(by) => {
              keys.move(j, by);
              setSegments(swapped(day.segments, j, by));
            }}
            onRemove={() => {
              keys.remove(j);
              setSegments(day.segments.filter((_, i) => i !== j));
            }}
          />
        ))}
        <button type="button" className="link-button floor-day-add" onClick={add}>
          <IconPlus size={14} stroke={1.5} aria-hidden="true" />
          {t("floor.setup.skeleton.add")}
        </button>
        <div className="modal-actions floor-day-actions">
          <button type="button" className="btn-primary" onClick={onClose}>
            {t("floor.setup.done")}
          </button>
        </div>
      </div>
    </Modal>
  );
}
