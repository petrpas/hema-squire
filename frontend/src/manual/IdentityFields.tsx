import { useTranslation } from "react-i18next";

import FieldError, { invalidProps } from "../FieldError";
import type { FieldError as FieldErrorValue } from "../validation";
import { type Identity, identityChecks } from "./identity";

type Check = () => FieldErrorValue | null;

/** The person the hand entry names — the one who registered — with the moment
 *  they did, read on the tournament's own clock. */
export default function IdentityFields({
  identity,
  onChange,
  errors,
  touch,
  clearIfValid,
}: {
  identity: Identity;
  onChange: (patch: Partial<Identity>) => void;
  errors: Record<string, FieldErrorValue>;
  touch: (field: string, check: Check) => void;
  clearIfValid: (field: string, check: Check) => void;
}) {
  const { t } = useTranslation();
  const checks = identityChecks(identity);

  /** A checked text field: shown, changed, and checked on blur, its error
   *  clearing as soon as the value becomes valid. */
  function checked(field: keyof typeof checks, key: keyof Identity, label: string) {
    const check = checks[field];
    return (
      <label className="form-field">
        <span>{label}</span>
        <input
          value={identity[key]}
          onChange={(event) => {
            onChange({ [key]: event.target.value });
            clearIfValid(field, check);
          }}
          onBlur={() => touch(field, check)}
          {...invalidProps(field, errors[field])}
        />
        <FieldError field={field} error={errors[field]} />
      </label>
    );
  }

  return (
    <>
      {checked("name", "name", t("column.name"))}
      {checked("nationality", "nationality", t("column.nationality"))}
      {checked("club", "club", t("column.club"))}
      {checked("hr_id", "hrId", t("column.hr_id"))}

      <label className="form-field">
        <span>{t("manualEntry.email")}</span>
        <input
          value={identity.email}
          onChange={(event) => onChange({ email: event.target.value })}
          {...invalidProps("email", errors.email)}
        />
        <FieldError field="email" error={errors.email} />
      </label>

      <label className="form-field">
        <span>{t("column.registered_at")}</span>
        {/* the tournament's own clock, so a form received last week is
            entered with the moment it was received */}
        <input
          type="datetime-local"
          value={identity.registeredAt}
          onChange={(event) => onChange({ registeredAt: event.target.value })}
          {...invalidProps("registered_at", errors.registered_at)}
        />
        <FieldError field="registered_at" error={errors.registered_at} />
      </label>
    </>
  );
}
