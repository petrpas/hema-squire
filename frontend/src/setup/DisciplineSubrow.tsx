import { IconEdit } from "@tabler/icons-react";
import { useTranslation } from "react-i18next";

import FieldError from "../FieldError";
import HelpHint from "../HelpHint";
import QualificationLine from "../QualificationLine";
import type { FieldError as FieldErrorValue } from "../validation";
import type { DisciplineRow, RowField, RowFieldProps } from "./disciplineRows";

/** The second line of a discipline's Setup row: the settings each feature
 *  governs — roster bounds, time and place, qualification — and the ruleset,
 *  which every discipline takes, with the row's save refusal at its foot. */
export default function DisciplineSubrow({
  row,
  colSpan,
  showTeamBounds,
  showSchedule,
  showQualification,
  fieldProps,
  errors,
  onEditQualification,
}: {
  row: DisciplineRow;
  colSpan: number;
  /** The bounds belong to the team feature; a stored discipline keeps them
   *  and the completeness check keeps reading them (design D4). */
  showTeamBounds: boolean;
  /** A discipline's time and place are the tournament schedule; an extra
   *  service's own are not, and are offered in every mode (design D8). */
  showSchedule: boolean;
  /** Offered only while the qualification feature is on (spec
   *  tournament-features), on frozen disciplines too: conditions never
   *  freeze. */
  showQualification: boolean;
  fieldProps: (field: RowField) => RowFieldProps;
  errors: Record<string, FieldErrorValue | undefined>;
  onEditQualification: () => void;
}) {
  const { t } = useTranslation();
  const error = (field: RowField) => {
    const scoped = `${field}-${row.rowId}`;
    return <FieldError field={scoped} error={errors[scoped]} />;
  };

  return (
    <tr className="detail-subrow">
      <td colSpan={colSpan}>
        <div className="param-fields">
          {showTeamBounds && (
            <>
              <label className="param-field">
                <span>{t("setup.disciplines.teamMin")}</span>
                <input
                  className="cell-input"
                  type="text"
                  inputMode="numeric"
                  {...fieldProps("team_min")}
                />
                {error("team_min")}
              </label>
              <label className="param-field">
                <span>{t("setup.disciplines.teamMax")}</span>
                <input
                  className="cell-input"
                  type="text"
                  inputMode="numeric"
                  {...fieldProps("team_max")}
                />
                {error("team_max")}
              </label>
            </>
          )}
          {showSchedule && (
            <>
              <label className="param-field">
                <span>
                  {t("setup.disciplines.when")}
                  <HelpHint text={t("setup.disciplines.whenHint")} />
                </span>
                <input {...fieldProps("schedule_when")} />
                {error("schedule_when")}
              </label>
              <label className="param-field">
                <span>
                  {t("setup.disciplines.where")}
                  <HelpHint text={t("setup.disciplines.whereHint")} />
                </span>
                <input {...fieldProps("schedule_where")} />
                {error("schedule_where")}
              </label>
            </>
          )}
          <label className="param-field">
            <span>
              {t("setup.disciplines.ruleset")}
              <HelpHint text={t("setup.disciplines.rulesetHint")} />
            </span>
            <input {...fieldProps("ruleset")} />
            {/* inline markdown, like the tournament's location */}
            <span className="markdown-hint">{t("setup.inlineMarkdownHint")}</span>
            {error("ruleset")}
          </label>
        </div>
        {showQualification && (
          <div className="qualification-block">
            {row.qualification.length > 0 ? (
              // the control leads: where the table is wider than a narrow
              // screen, a control after a long sentence would sit past its edge
              <>
                <button
                  type="button"
                  className="row-action"
                  title={t("setup.disciplines.qualificationEdit")}
                  onClick={onEditQualification}
                >
                  <IconEdit size={16} stroke={1.5} />
                </button>
                <QualificationLine criteria={row.qualification} />
              </>
            ) : (
              <button type="button" className="link-button" onClick={onEditQualification}>
                + {t("setup.disciplines.qualificationAdd")}
              </button>
            )}
          </div>
        )}
        {row.error && <span className="login-error">{row.error}</span>}
      </td>
    </tr>
  );
}
