import { IconDeviceFloppy } from "@tabler/icons-react";
import { useTranslation } from "react-i18next";

import RowAction from "../RowAction";
import type { DraftFields } from "../useDrafts";
import type { Draft } from "./drafts";

/** What is not every bout's: a side that did not turn up, and the note. Tab
 *  passes it by (spec floor-bracket, Results are typed into the tree). */
export function Exceptions({
  names,
  bout,
  draft,
  unsaved,
  onEdit,
  onSave,
}: {
  names: { a: string; b: string };
  /** The bout in full, for the fields' names. */
  bout: string;
  draft: Draft;
  unsaved: boolean;
  onEdit: (fields: DraftFields<Draft>) => void;
  onSave: () => void;
}) {
  const { t } = useTranslation();
  return (
    <div className="floor-match-exceptions">
      <select
        tabIndex={-1}
        aria-label={t("floor.bracket.walkoverOf", { bout })}
        value={draft.out ?? ""}
        onChange={(event) => {
          const { value } = event.target;
          onEdit({ out: value === "a" || value === "b" ? value : null });
        }}
      >
        <option value="">{t("floor.bracket.fenced")}</option>
        <option value="a">{t("floor.bracket.didNotFence", { name: names.a })}</option>
        <option value="b">{t("floor.bracket.didNotFence", { name: names.b })}</option>
      </select>
      <input
        type="text"
        tabIndex={-1}
        data-part="note"
        maxLength={200}
        aria-label={t("floor.bracket.noteOf", { bout })}
        placeholder={t("floor.bracket.note")}
        value={draft.note}
        onChange={(event) => onEdit({ note: event.target.value })}
        onKeyDown={(event) => {
          if (event.key !== "Enter") return;
          event.preventDefault();
          onSave();
        }}
      />
      {unsaved && (
        <RowAction
          icon={IconDeviceFloppy}
          label={t("floor.setup.save")}
          tabIndex={-1}
          onClick={onSave}
        />
      )}
    </div>
  );
}
