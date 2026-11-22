import { IconArrowDown, IconArrowUp, IconTrash } from "@tabler/icons-react";
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";

import type { FloorPiste, PisteUse } from "../floorApi";
import {
  dayLabel,
  FieldNote,
  SectionCard,
  type SectionProps,
  useDraft,
  useErrorText,
  useSectionSave,
} from "./shared";

/** The pistes in their display order, each with the segments that use it,
 *  regular or reserve, and its finals tick (spec floor-setup, Pistes and their
 *  availability).
 *  Which piste serves what is the skeleton's to say; a piste no segment
 *  lists stays free for the floor. */
export function PistesTab({
  slug,
  onSaved,
  onDirty,
  pistes,
}: SectionProps & { pistes: FloorPiste[] }) {
  const { t, i18n } = useTranslation();
  const [draft, setDraft, dirty] = useDraft(pistes, "pistes", onDirty);
  const { errors, failed, saving, save } = useSectionSave(slug, "pistes", onSaved);
  const errorAt = useErrorText(errors);

  function usesText(uses: PisteUse[]): string {
    const days = new Set(uses.map((u) => u.date));
    return uses
      .map((u) => {
        const where = u.lane ? `${u.segment} (${u.lane})` : u.segment;
        const when = days.size > 1 ? `${dayLabel(u.date, i18n.language)} ` : "";
        return u.reserve
          ? `${when}${where} – ${t("floor.setup.serves.reserve")}`
          : `${when}${where}`;
      })
      .join(", ");
  }

  function patch(index: number, fields: Partial<FloorPiste>) {
    setDraft(draft.map((piste, i) => (i === index ? { ...piste, ...fields } : piste)));
  }

  function move(index: number, by: -1 | 1) {
    const other = index + by;
    const a = draft[index];
    const b = draft[other];
    if (a === undefined || b === undefined) return;
    const next = [...draft];
    next[index] = b;
    next[other] = a;
    setDraft(next);
  }

  const free = draft
    .filter((piste) => piste.id !== null && (piste.uses ?? []).length === 0)
    .map((piste) => piste.name);

  return (
    <SectionCard
      title={t("floor.setup.pistes.title")}
      hideTitle
      dirty={dirty}
      saving={saving}
      failed={failed}
      onSave={() =>
        void save(draft.map(({ id, name, finals }) => ({ id, name, finals: finals ?? false })))
      }
    >
      <div className="floor-days-scroll">
        <table className="sheet-table floor-pistes">
          {/* fixed columns; what is left goes to the disciplines */}
          <colgroup>
            <col className="floor-pistes-name" />
            <col className="floor-pistes-finals" />
            <col />
            <col className="floor-pistes-actions" />
          </colgroup>
          <thead>
            <tr>
              <th scope="col">{t("floor.setup.pistes.name")}</th>
              <th scope="col">{t("floor.setup.pistes.finals")}</th>
              <th scope="col">{t("floor.setup.pistes.uses")}</th>
              <th scope="col">
                <span className="visually-hidden">{t("floor.setup.actions")}</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {draft.map((piste, index) => (
              <tr key={piste.id ?? `new-${index}`}>
                <td>
                  <input
                    value={piste.name}
                    maxLength={80}
                    aria-label={t("floor.setup.pistes.name")}
                    onChange={(event) => patch(index, { name: event.target.value })}
                  />
                  <FieldNote text={errorAt(`${index}.name`)} />
                </td>
                <td>
                  <input
                    type="checkbox"
                    checked={piste.finals ?? false}
                    aria-label={t("floor.setup.pistes.finalsOf", { name: piste.name })}
                    onChange={(event) => patch(index, { finals: event.target.checked })}
                  />
                </td>
                <td className="floor-days-text">
                  {usesText(piste.uses ?? []) || t("floor.setup.pistes.free")}
                </td>
                <td>
                  <div className="row-actions">
                    <RowIcon
                      label={t("floor.setup.pistes.moveUp")}
                      disabled={index === 0}
                      onClick={() => move(index, -1)}
                    >
                      <IconArrowUp size={16} stroke={1.5} aria-hidden="true" />
                    </RowIcon>
                    <RowIcon
                      label={t("floor.setup.moveDown")}
                      disabled={index === draft.length - 1}
                      onClick={() => move(index, 1)}
                    >
                      <IconArrowDown size={16} stroke={1.5} aria-hidden="true" />
                    </RowIcon>
                    <RowIcon
                      label={t("floor.setup.pistes.remove")}
                      onClick={() => setDraft(draft.filter((_, i) => i !== index))}
                    >
                      <IconTrash size={16} stroke={1.5} aria-hidden="true" />
                    </RowIcon>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {free.length > 0 && (
        <p className="muted">{t("floor.setup.pistes.freeNote", { names: free.join(", ") })}</p>
      )}
      <FieldNote text={errorAt("pistes")} />
      <button
        type="button"
        className="secondary"
        onClick={() => setDraft([...draft, { id: null, name: String(draft.length + 1) }])}
      >
        {t("floor.setup.pistes.add")}
      </button>
    </SectionCard>
  );
}

/** An icon button of a row, named for a screen reader and on hover. */
function RowIcon({
  label,
  disabled = false,
  onClick,
  children,
}: {
  label: string;
  disabled?: boolean;
  onClick: () => void;
  children: ReactNode;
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
