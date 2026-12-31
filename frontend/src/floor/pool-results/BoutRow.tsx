import { IconDeviceFloppy } from "@tabler/icons-react";
import { useTranslation } from "react-i18next";
import NoteMarker from "../../NoteMarker";
import type { PoolBout } from "../floorApi";
import RowAction from "../RowAction";
import type { DraftFields } from "../useDrafts";
import { type Draft, isUnusual, resultOf } from "./drafts";
import type { BoutCheck } from "./reading";

/** One bout: both fencers on the sides the paper has them, their scores, the
 *  mark for a bout not fenced and the note. An unusual score has a marker
 *  beside it. Under them what a photo of the sheet leaves to compare with the
 *  paper.
 *
 *  Tab goes from score to score, as the paper is copied; the rest of the row is
 *  the exception and stays out of its way (spec floor-pools, Results are
 *  entered one pool at a time). */
export function BoutRow({
  bout,
  draft,
  target,
  check,
  unsaved,
  name,
  locked,
  onEdit,
  onSave,
}: {
  bout: PoolBout;
  draft: Draft;
  /** The point target of a pool bout, where the format states one. */
  target: number | null;
  check: BoutCheck | undefined;
  unsaved: boolean;
  name: (key: string) => string;
  locked: boolean;
  onEdit: (fields: DraftFields<Draft>) => void;
  onSave: () => void;
}) {
  const { t } = useTranslation();
  const remarks = [...(check?.doubts ?? []), ...(check?.recorded ? [check.recorded] : [])];

  const score = (side: "a" | "b") => (
    <input
      type="number"
      inputMode="numeric"
      min={0}
      max={99}
      className={`floor-bout-score-${side}`}
      aria-label={t("floor.poolResults.scoreOf", { n: bout.ordinal, name: name(bout[side]) })}
      // a bout not fenced has no score; what was typed returns with the mark off
      value={draft.none ? "" : draft[side]}
      disabled={locked || draft.none}
      onChange={(event) =>
        onEdit(side === "a" ? { a: event.target.value } : { b: event.target.value })
      }
    />
  );

  return (
    <li className="floor-bout">
      <span className="floor-bout-number">{bout.ordinal}.</span>
      <span className="floor-bout-a">{name(bout.a)}</span>
      {score("a")}
      {score("b")}
      <span className="floor-bout-mark">
        {isUnusual(draft, target) && (
          <NoteMarker
            kind="unusual"
            text={t("floor.poolResults.unusual", { target })}
            tabIndex={-1}
          />
        )}
      </span>
      <span className="floor-bout-b">{name(bout.b)}</span>
      <label className="floor-bout-none">
        <input
          type="checkbox"
          tabIndex={-1}
          checked={draft.none}
          disabled={locked}
          onChange={(event) => onEdit({ none: event.target.checked })}
        />
        {t("floor.pools.noBout")}
      </label>
      <input
        type="text"
        tabIndex={-1}
        className="floor-bout-note"
        maxLength={200}
        aria-label={t("floor.poolResults.noteOf", { n: bout.ordinal })}
        placeholder={locked ? undefined : t("floor.poolResults.note")}
        value={draft.note}
        disabled={locked}
        onChange={(event) => onEdit({ note: event.target.value })}
      />
      <span className="floor-bout-save">
        {!locked && unsaved && resultOf(draft) !== null && (
          <RowAction
            icon={IconDeviceFloppy}
            label={t("floor.setup.save")}
            tabIndex={-1}
            onClick={onSave}
          />
        )}
      </span>
      {remarks.length > 0 && (
        <p className={`floor-bout-check${check?.doubts.length ? "" : " quiet"}`}>
          {remarks.join(" ")}
        </p>
      )}
    </li>
  );
}
