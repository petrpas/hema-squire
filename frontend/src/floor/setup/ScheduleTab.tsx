import { useState } from "react";
import { useTranslation } from "react-i18next";

import type { FloorDay, FloorDiscipline, FloorFormatOut, FloorPiste } from "../floorApi";
import { DayRow } from "./DayRow";
import { SkeletonDialog } from "./schedule/SkeletonDialog";
import {
  FieldNote,
  SectionCard,
  type SectionProps,
  useDraft,
  useErrorText,
  useKeyList,
  useSectionSave,
} from "./shared";

/** The tournament's days as a table: datum, od, do, kostra. Each day's
 *  skeleton (its segments, lengths, windows, pistes and items) is edited in a
 *  dialog (spec floor-setup, Days are the tournament's working windows; spec
 *  floor-day-skeleton). Where none is stored the offered day stands as a
 *  draft, with one segment holding everything. */
export function ScheduleTab({
  slug,
  onSaved,
  onDirty,
  days,
  disciplines,
  pistes,
  formats,
  multiDay,
}: SectionProps & {
  days: { stored: boolean; days: FloorDay[] };
  disciplines: FloorDiscipline[];
  pistes: FloorPiste[];
  formats: FloorFormatOut[];
  multiDay: boolean;
}) {
  const { t } = useTranslation();
  const [draft, setDraft, changed] = useDraft(days.days, "days", onDirty);
  const { errors, failed, saving, save } = useSectionSave(slug, "days", onSaved);
  const errorAt = useErrorText(errors);
  const dayKeys = useKeyList(days.days.length);
  const [editing, setEditing] = useState<number | null>(null);
  const takesFrom = new Map(formats.map((f) => [f.discipline_id, f.takes_pools_from]));
  // an offered default is saved as it stands, unchanged or not
  const dirty = changed || !days.stored;
  const open = editing === null ? undefined : draft[editing];

  function addDay() {
    const last = draft[draft.length - 1];
    const next = last ? nextDate(last.date) : new Date().toISOString().slice(0, 10);
    dayKeys.add();
    setDraft([...draft, { date: next, start: "09:00", end: "19:00", segments: [] }]);
  }

  return (
    <SectionCard
      title={t("floor.setup.days.title")}
      dirty={dirty}
      saving={saving}
      failed={failed}
      onSave={() => void save(draft)}
    >
      {!days.stored && <p className="muted">{t("floor.setup.days.offered")}</p>}
      <div className="floor-days-scroll">
        <table className="sheet-table floor-days">
          <colgroup>
            <col className="floor-days-date" />
            <col className="floor-days-time" />
            <col className="floor-days-time" />
            <col />
            <col className="floor-days-actions" />
          </colgroup>
          <thead>
            <tr>
              <th scope="col">{t("floor.setup.days.date")}</th>
              <th scope="col">{t("floor.setup.days.start")}</th>
              <th scope="col">{t("floor.setup.days.end")}</th>
              <th scope="col">{t("floor.setup.days.skeleton")}</th>
              <th scope="col">
                <span className="visually-hidden">{t("floor.setup.actions")}</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {draft.map((day, index) => (
              <DayRow
                key={dayKeys.keys[index]}
                day={day}
                errorAt={(field) => errorAt(`${index}.${field}`)}
                skeletonError={Object.keys(errors).some((f) => f.startsWith(`${index}.segments.`))}
                onChange={(next) => setDraft(draft.map((d, i) => (i === index ? next : d)))}
                onEdit={() => setEditing(index)}
                onRemove={
                  draft.length > 1
                    ? () => {
                        dayKeys.remove(index);
                        setDraft(draft.filter((_, i) => i !== index));
                      }
                    : undefined
                }
              />
            ))}
          </tbody>
        </table>
      </div>
      <FieldNote text={errorAt("days")} />
      {multiDay && (
        <button type="button" className="secondary" onClick={addDay}>
          {t("floor.setup.days.addDay")}
        </button>
      )}
      {open !== undefined && editing !== null && (
        <SkeletonDialog
          day={open}
          disciplines={disciplines}
          pistes={pistes}
          takesFrom={takesFrom}
          errorAt={(field) => errorAt(`${editing}.${field}`)}
          onChange={(next) => setDraft(draft.map((d, i) => (i === editing ? next : d)))}
          onClose={() => setEditing(null)}
        />
      )}
    </SectionCard>
  );
}

function nextDate(date: string): string {
  const next = new Date(`${date}T12:00:00Z`);
  next.setUTCDate(next.getUTCDate() + 1);
  return next.toISOString().slice(0, 10);
}
