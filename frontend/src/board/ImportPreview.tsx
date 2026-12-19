import { useState } from "react";
import { useTranslation } from "react-i18next";

import Modal from "../Modal";
import { COLUMN_ROLES, type ColumnRole, type Preview, type Replacing } from "./boardApi";
import ReplaceWarning from "./ReplaceWarning";

/** An uploaded table's columns under their proposed roles, before anything is
 *  stored: each role can be reassigned or the column ignored, and names can be
 *  read surname first (spec board-sources, A table is loaded only through its
 *  preview). A workbook of several sheets offers them to choose among; the
 *  caller previews the chosen one afresh and remounts this with it. Loading
 *  over a source states what it costs. */
export default function ImportPreview({
  fileName,
  preview,
  replacing,
  error,
  busy,
  onSheet,
  onConfirm,
  onClose,
}: {
  fileName: string;
  preview: Preview;
  replacing: Replacing | null;
  error: string | null;
  busy: boolean;
  onSheet: (sheet: string) => void;
  onConfirm: (roles: Record<string, ColumnRole>, surnameFirst: boolean) => void;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const [roles, setRoles] = useState<Record<string, ColumnRole>>(() =>
    Object.fromEntries(preview.columns.map((c) => [c.header, c.role])),
  );
  const [surnameFirst, setSurnameFirst] = useState(false);
  const rowsShown = Math.max(0, ...preview.columns.map((c) => c.samples.length));
  const named =
    Object.values(roles).includes("name") ||
    (Object.values(roles).includes("first_name") && Object.values(roles).includes("last_name"));

  return (
    <Modal onClose={onClose}>
      <div className="modal board-preview">
        <h2>{t("board.preview.title", { file: fileName })}</h2>
        {preview.sheets.length > 1 && (
          <label className="form-field">
            <span>{t("board.preview.sheet")}</span>
            <select
              value={preview.sheet ?? ""}
              disabled={busy}
              onChange={(event) => onSheet(event.target.value)}
            >
              {preview.sheets.map((sheet) => (
                <option key={sheet} value={sheet}>
                  {sheet}
                </option>
              ))}
            </select>
          </label>
        )}
        <p className="rail-hint">{t("board.preview.hint", { count: preview.rows })}</p>
        <div className="sheet-scroll">
          <table className="sheet-table">
            <thead>
              <tr>
                {preview.columns.map((column) => (
                  <th key={column.header}>
                    <div className="board-preview-header">{column.header}</div>
                    <select
                      aria-label={t("board.preview.roleOf", { column: column.header })}
                      value={roles[column.header] ?? "ignore"}
                      onChange={(event) =>
                        setRoles((current) => ({
                          ...current,
                          [column.header]: event.target.value as ColumnRole,
                        }))
                      }
                    >
                      {COLUMN_ROLES.map((role) => (
                        <option key={role} value={role}>
                          {t(`board.role.${role}`)}
                        </option>
                      ))}
                    </select>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {Array.from({ length: rowsShown }, (_, index) => (
                // the preview's rows have no identity but their position
                // biome-ignore lint/suspicious/noArrayIndexKey: a sample row is its position
                <tr key={index}>
                  {preview.columns.map((column) => (
                    <td
                      key={column.header}
                      className={roles[column.header] === "ignore" ? "muted" : undefined}
                    >
                      {column.samples[index] ?? ""}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <label className="rail-check">
          <input
            type="checkbox"
            checked={surnameFirst}
            onChange={(event) => setSurnameFirst(event.target.checked)}
          />
          {t("board.preview.surnameFirst")}
        </label>
        {!named && <p className="field-error">{t("board.error.no_name_column")}</p>}
        {replacing?.has_source && <ReplaceWarning replacing={replacing} />}
        {error && <p className="field-error">{error}</p>}
        <div className="modal-actions">
          <button type="button" className="secondary" onClick={onClose}>
            {t("common.cancel")}
          </button>
          <button
            type="button"
            className="btn-primary"
            disabled={!named || busy}
            onClick={() => onConfirm(roles, surnameFirst)}
          >
            {t("board.preview.load")}
          </button>
        </div>
      </div>
    </Modal>
  );
}
