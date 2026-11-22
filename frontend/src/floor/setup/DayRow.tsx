import { IconTrash } from "@tabler/icons-react";
import { useTranslation } from "react-i18next";

import type { FloorDay } from "../floorApi";
import { FieldNote, weekday } from "./shared";

/** One day as a table row: its date, start and end. A refusal naming a
 *  segment of the day's skeleton names it beside the time. */
export function DayRow({
  day,
  errorAt,
  onChange,
  onRemove,
}: {
  day: FloorDay;
  errorAt: (field: string) => string | null;
  onChange: (day: FloorDay) => void;
  /** Absent for the last day standing: a tournament keeps at least one. */
  onRemove?: () => void;
}) {
  const { t, i18n } = useTranslation();

  return (
    <tr>
      <td>
        <div className="floor-day-date">
          <span className="floor-weekday">{weekday(day.date, i18n.language)}</span>
          <input
            type="date"
            aria-label={t("floor.setup.days.date")}
            value={day.date}
            aria-invalid={errorAt("date") !== null}
            onChange={(event) => onChange({ ...day, date: event.target.value })}
          />
        </div>
        <FieldNote text={errorAt("date")} />
      </td>
      <td>
        <input
          type="time"
          aria-label={t("floor.setup.days.start")}
          value={day.start}
          aria-invalid={errorAt("start") !== null}
          onChange={(event) => onChange({ ...day, start: event.target.value })}
        />
        <FieldNote text={errorAt("start")} />
      </td>
      <td>
        <input
          type="time"
          aria-label={t("floor.setup.days.end")}
          value={day.end}
          aria-invalid={errorAt("end") !== null}
          onChange={(event) => onChange({ ...day, end: event.target.value })}
        />
        <FieldNote text={errorAt("end")} />
      </td>
      <td>
        <div className="row-actions">
          {onRemove && (
            <button
              type="button"
              className="row-action"
              title={t("floor.setup.days.removeDay")}
              onClick={onRemove}
            >
              <IconTrash size={16} stroke={1.5} aria-hidden="true" />
              <span className="visually-hidden">{t("floor.setup.days.removeDay")}</span>
            </button>
          )}
        </div>
      </td>
    </tr>
  );
}
