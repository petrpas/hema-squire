import { useTranslation } from "react-i18next";

import { canBeListed } from "../extraItems";
import FieldError from "../FieldError";
import HelpHint from "../HelpHint";
import type { FieldError as FieldErrorValue } from "../validation";
import type { ExtraFieldProps, ExtraRow } from "./extraItemRows";
import { isActionCategory, splitChoices } from "./shared";

/** The second line of an extra item's Setup row: when and where it happens,
 *  whether its attendees are listed publicly, the remark and the option, with
 *  the row's save refusal at its foot. */
export default function ExtraItemSubrow({
  row,
  colSpan,
  fieldProps,
  errors,
  onPatch,
}: {
  row: ExtraRow;
  colSpan: number;
  fieldProps: ExtraFieldProps;
  errors: Record<string, FieldErrorValue | undefined>;
  onPatch: (patch: Partial<ExtraRow>) => void;
}) {
  const { t } = useTranslation();
  return (
    <tr className="detail-subrow">
      <td colSpan={colSpan}>
        <div className="param-fields">
          {isActionCategory(row.category) && (
            <>
              <label className="param-field">
                <span>{t("setup.extras.when")}</span>
                <input
                  {...fieldProps("schedule_when", row.schedule_when ?? "", (value) => ({
                    schedule_when: value,
                  }))}
                />
                <FieldError
                  field={`schedule_when-${row.rowId}`}
                  error={errors[`schedule_when-${row.rowId}`]}
                />
              </label>
              <label className="param-field">
                <span>{t("setup.extras.where")}</span>
                <input
                  {...fieldProps("schedule_where", row.schedule_where ?? "", (value) => ({
                    schedule_where: value,
                  }))}
                />
                <FieldError
                  field={`schedule_where-${row.rowId}`}
                  error={errors[`schedule_where-${row.rowId}`]}
                />
              </label>
            </>
          )}
          {canBeListed(row.category) && (
            <label className="checkbox-line">
              <input
                type="checkbox"
                checked={row.public_roster}
                onChange={(event) => onPatch({ public_roster: event.target.checked })}
              />
              <span>
                {t("setup.extras.publicRoster")}
                <HelpHint text={t("setup.extras.publicRosterHint")} />
              </span>
            </label>
          )}
          <label className="param-field">
            <span>{t("setup.extras.remark")}</span>
            <input
              {...fieldProps("remark", row.remark ?? "", (value) => ({
                remark: value,
              }))}
            />
            <FieldError field={`remark-${row.rowId}`} error={errors[`remark-${row.rowId}`]} />
          </label>
          <label className="param-field">
            <span>
              {t("setup.extras.optionLabel")}
              <HelpHint text={t("setup.extras.optionLabelHint")} />
            </span>
            <input
              {...fieldProps("option_label", row.option_label ?? "", (value) => ({
                option_label: value,
              }))}
            />
            <FieldError
              field={`option_label-${row.rowId}`}
              error={errors[`option_label-${row.rowId}`]}
            />
          </label>
          {row.option_label && (
            <label className="param-field">
              <span>
                {t("setup.extras.optionChoices")}
                <HelpHint text={t("setup.extras.optionChoicesHint")} />
              </span>
              <input
                value={row.optionChoicesText}
                onChange={(event) =>
                  onPatch({
                    optionChoicesText: event.target.value,
                    option_choices: splitChoices(event.target.value),
                  })
                }
              />
            </label>
          )}
        </div>
        {row.error && <span className="login-error">{row.error}</span>}
      </td>
    </tr>
  );
}
