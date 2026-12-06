import { useState } from "react";
import { useTranslation } from "react-i18next";

import type { PairHeld } from "../api";
import { pairKey } from "../exclusivity";
import Modal from "../Modal";
import type { DisciplineRow } from "./disciplineRows";
import { individualRows } from "./ExclusivityLine";
import type { ExclusionSet } from "./exclusionDraft";

/** Which individual disciplines may be entered together, as a triangular
 *  matrix (spec discipline-exclusivity, The organizer edits the pairs in a
 *  dialog; design add-discipline-exclusivity D5).
 *
 *  Two disciplines are one checkbox. More are a matrix: each pair below the
 *  diagonal is one checkbox, ticked where the pair may be entered at the same
 *  time, and the diagonal is ticked for good. Up to three, the columns are
 *  headed by the disciplines' names; beyond, rows are numbered and columns
 *  headed by the number. Each pair's checkbox names its pair in a popup. Unsaved rows
 *  are in it with their seed, and have no count of
 *  registrations holding them. Confirming writes to the section's draft only;
 *  the tab's save sends it. */
export default function ExclusivityDialog({
  rows,
  initial,
  pairsHeld,
  onConfirm,
  onClose,
}: {
  rows: readonly DisciplineRow[];
  initial: ExclusionSet;
  pairsHeld: readonly PairHeld[];
  onConfirm: (pairs: ExclusionSet) => void;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const individual = individualRows(rows);
  const [first, second] = individual;
  const [exclusive, setExclusive] = useState<Set<string>>(() => new Set(initial));

  // held counts are by slug, and only a saved row has one the server knows
  const heldBySlugs = new Map(pairsHeld.map((held) => [pairKey(held.a, held.b), held.count]));
  function heldCount(a: DisciplineRow, b: DisciplineRow): number {
    if (a.isNew || b.isNew) return 0;
    return heldBySlugs.get(pairKey(a.originalSlug, b.originalSlug)) ?? 0;
  }

  function toggle(key: string) {
    setExclusive((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });
  }

  const held = individual.flatMap((a, i) =>
    individual
      .slice(i + 1)
      .filter((b) => exclusive.has(pairKey(a.rowId, b.rowId)) && heldCount(a, b) > 0)
      .map((b) => ({ key: pairKey(a.rowId, b.rowId), a, b, count: heldCount(a, b) })),
  );

  return (
    <Modal onClose={onClose}>
      <div className="modal modal-wide">
        <h2>{t("setup.exclusivity.title")}</h2>
        <p className="rail-hint">{t("setup.exclusivity.lead")}</p>
        {first !== undefined && second !== undefined && individual.length === 2 ? (
          <SinglePair a={first} b={second} exclusive={exclusive} onToggle={toggle} />
        ) : (
          <Matrix rows={individual} exclusive={exclusive} onToggle={toggle} />
        )}
        {held.length > 0 && (
          <ul className="exclusivity-held">
            {held.map(({ key, a, b, count }) => (
              <li key={key}>{t("setup.exclusivity.held", { a: a.name, b: b.name, count })}</li>
            ))}
          </ul>
        )}
        <div className="modal-actions">
          <button type="button" className="secondary" onClick={onClose}>
            {t("common.cancel")}
          </button>
          <button type="button" className="btn-primary" onClick={() => onConfirm(exclusive)}>
            {t("setup.exclusivity.confirm")}
          </button>
        </div>
      </div>
    </Modal>
  );
}

/** Two disciplines: the matrix would be one cell, so it is one checkbox. */
function SinglePair({
  a,
  b,
  exclusive,
  onToggle,
}: {
  a: DisciplineRow;
  b: DisciplineRow;
  exclusive: ReadonlySet<string>;
  onToggle: (key: string) => void;
}) {
  const { t } = useTranslation();
  const key = pairKey(a.rowId, b.rowId);
  return (
    <label className="checkbox-line exclusivity-single">
      <input type="checkbox" checked={!exclusive.has(key)} onChange={() => onToggle(key)} />
      <span>{t("setup.exclusivity.single", { a: a.name, b: b.name })}</span>
    </label>
  );
}

/** Beyond this many disciplines the columns are headed by numbers. */
const NAMED_COLUMNS_MAX = 3;

function Matrix({
  rows,
  exclusive,
  onToggle,
}: {
  rows: readonly DisciplineRow[];
  exclusive: ReadonlySet<string>;
  onToggle: (key: string) => void;
}) {
  const { t } = useTranslation();
  const named = rows.length <= NAMED_COLUMNS_MAX;
  return (
    // scrolls sideways on a narrow screen rather than wrapping the matrix
    <div className="exclusivity-matrix-scroll">
      <table className="exclusivity-matrix">
        <thead>
          <tr>
            <th scope="col">{t("setup.exclusivity.discipline")}</th>
            {rows.map((row, j) => (
              <th key={row.rowId} scope="col" className="col-num">
                {named ? row.name : j + 1}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={row.rowId}>
              <th scope="row">
                {!named && <span className="exclusivity-number">{i + 1}</span>} {row.name}
              </th>
              {rows.map((other, j) => {
                if (j > i) return <td key={other.rowId} />;
                if (j === i) {
                  // a discipline combines with itself: ticked for good
                  return (
                    <td key={other.rowId} className="col-num">
                      <input type="checkbox" aria-label={row.name} checked disabled readOnly />
                    </td>
                  );
                }
                const key = pairKey(row.rowId, other.rowId);
                const pair = t("setup.exclusivity.pair", { a: other.name, b: row.name });
                return (
                  <td key={other.rowId} className="col-num">
                    {/* the pair the cell decides, in a popup on hover and focus;
                        the label already says it to a screen reader */}
                    <span className="exclusivity-cell">
                      <input
                        type="checkbox"
                        aria-label={pair}
                        checked={!exclusive.has(key)}
                        onChange={() => onToggle(key)}
                      />
                      <span aria-hidden="true" className="help-hint-box exclusivity-cell-pair">
                        {pair}
                      </span>
                    </span>
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
