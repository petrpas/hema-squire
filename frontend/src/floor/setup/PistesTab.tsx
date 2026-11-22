import { IconArrowDown, IconArrowUp, IconTrash } from "@tabler/icons-react";
import { useTranslation } from "react-i18next";

import HelpHint from "../../HelpHint";
import type { FloorPiste } from "../floorApi";
import {
  FieldNote,
  RowIcon,
  SectionCard,
  type SectionProps,
  useDraft,
  useErrorText,
  useSectionSave,
} from "./shared";

/** The pistes in their display order, each with its finals tick (spec
 *  floor-setup, Pistes and their availability). Setup states only what the
 *  organizer sets: where a piste is used is the Plan tab's skeleton, and is
 *  not shown back here (waterfall). A piste a segment lists is still not
 *  removed; the refusal names the segments. */
export function PistesTab({
  slug,
  onSaved,
  onDirty,
  pistes,
}: SectionProps & { pistes: FloorPiste[] }) {
  const { t } = useTranslation();
  const [draft, setDraft, dirty] = useDraft(pistes, "pistes", onDirty);
  const { errors, failed, saving, save } = useSectionSave(slug, "pistes", onSaved);
  const errorAt = useErrorText(errors);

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
          {/* fixed columns; what is left goes to the name */}
          <colgroup>
            <col />
            <col className="floor-pistes-finals" />
            <col className="floor-pistes-actions" />
          </colgroup>
          <thead>
            <tr>
              <th scope="col">{t("floor.setup.pistes.name")}</th>
              <th scope="col">
                {t("floor.setup.pistes.finals")}
                <HelpHint text={t("floor.setup.pistes.finalsHint")} align="center" />
              </th>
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
