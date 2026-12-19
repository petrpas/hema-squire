import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { type Account, api } from "../api";
import FieldError, { invalidProps } from "../FieldError";
import i18n from "../i18n";
import ClubField from "../nationality/ClubField";
import NationalityPicker from "../nationality/NationalityPicker";
import { useFieldValidation } from "../useFieldValidation";
import { apiErrors, checkString } from "../validation";
import EmailChangeDialog from "./EmailChangeDialog";
import PasswordDialog from "./PasswordDialog";

const IMPLEMENTED_LANGUAGES = Object.keys(i18n.options.resources ?? {});

/** What the picker shows for an account: the country its nationality names,
 *  whatever spelling it is stored in, or the spelling itself where none is
 *  read from it. */
function heldNationality(account: Account): string | null {
  return account.country ?? account.nationality;
}

export default function AccountSection({
  account,
  onUpdated,
}: {
  account: Account;
  onUpdated: (account: Account) => void;
}) {
  const { t } = useTranslation();
  const [displayName, setDisplayName] = useState(account.display_name);
  const [language, setLanguage] = useState(account.language);
  const [nationality, setNationality] = useState(heldNationality(account));
  const [club, setClub] = useState(account.club ?? "");
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // a quiet link rather than a section of its own: hardly anyone changes it
  const [changingPassword, setChangingPassword] = useState(false);
  const [passwordChanged, setPasswordChanged] = useState(false);
  const [changingEmail, setChangingEmail] = useState(false);
  const validation = useFieldValidation();

  useEffect(() => {
    setDisplayName(account.display_name);
    setLanguage(account.language);
    setNationality(heldNationality(account));
    setClub(account.club ?? "");
    validation.clearAll();
    setDirty(false);
  }, [account, validation.clearAll]);

  function displayNameCheck() {
    return checkString("display_name", "AccountUpdate.display_name", displayName, {
      required: true,
    });
  }

  async function save() {
    if (validation.validateAll([displayNameCheck]) > 0) return;
    setBusy(true);
    setError(null);
    try {
      // the nationality only where it was changed: an older spelling shown as
      // its country is not an edit, and saving the name must not rewrite it
      const nationalityChanged = nationality !== heldNationality(account);
      const updated = await api.updateAccount({
        display_name: displayName,
        language,
        club: club.trim() || null,
        ...(nationalityChanged ? { nationality } : {}),
      });
      onUpdated(updated);
      void i18n.changeLanguage(updated.language);
      setDirty(false);
    } catch (err) {
      const fieldErrors = apiErrors(err);
      if (fieldErrors.length > 0) {
        validation.applyApiErrors(fieldErrors);
      } else {
        setError(t("profile.account.saveFailed"));
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="rail-card">
      {/* beside the heading, in the quiet place a rarely used action takes */}
      <div className="rail-card-heading">
        <h2>{t("profile.account.title")}</h2>
        <button
          type="button"
          className="link-button change-password"
          onClick={() => {
            setPasswordChanged(false);
            setChangingPassword(true);
          }}
        >
          {t("profile.password.open")}
        </button>
      </div>
      <div className="param-fields">
        {/* a div rather than a label: the change link is interactive
            content, which a label may not wrap. The address is read-only and
            moves only through the link mailed to the new one (spec
            profile-page, Address change) */}
        <div className="param-field">
          <div className="field-label-row">
            <label htmlFor="account-email">{t("profile.account.email")}</label>
            <button type="button" className="link-button" onClick={() => setChangingEmail(true)}>
              {t("profile.email.open")}
            </button>
          </div>
          <input id="account-email" type="email" value={account.email} readOnly />
        </div>
        <label className="param-field">
          <span>{t("profile.account.displayName")}</span>
          <input
            value={displayName}
            onChange={(event) => {
              setDisplayName(event.target.value);
              setDirty(true);
              validation.clearIfValid("display_name", displayNameCheck);
            }}
            onBlur={() => validation.touch("display_name", displayNameCheck)}
            {...invalidProps("display_name", validation.errors.display_name)}
          />
          <FieldError field="display_name" error={validation.errors.display_name} />
        </label>
        {/* the account form's own two fields, for every account, bound to a
            HEMA Ratings profile or not (spec profile-page) */}
        <div className="param-field">
          <label htmlFor="account-nationality">{t("nationality.label")}</label>
          <NationalityPicker
            id="account-nationality"
            label={t("nationality.label")}
            value={nationality}
            onChange={(code) => {
              setNationality(code);
              setDirty(true);
            }}
          />
        </div>
        <div className="param-field">
          <label htmlFor="account-club">{t("club.label")}</label>
          <ClubField
            id="account-club"
            country={nationality}
            value={club}
            onChange={(value) => {
              setClub(value);
              setDirty(true);
            }}
          />
        </div>
        <label className="param-field">
          <span>{t("profile.account.language")}</span>
          <select
            value={language}
            onChange={(event) => {
              setLanguage(event.target.value);
              setDirty(true);
            }}
          >
            {IMPLEMENTED_LANGUAGES.map((code) => (
              <option key={code} value={code}>
                {t(`languages.${code}`)}
              </option>
            ))}
          </select>
        </label>
      </div>
      {error && <p className="login-error">{error}</p>}
      <button
        type="button"
        className="secondary param-save"
        onClick={() => void save()}
        disabled={!dirty || busy}
      >
        {t("rail.save")}
      </button>
      {passwordChanged && (
        <p className="rail-hint password-changed">{t("profile.password.changed")}</p>
      )}
      {changingEmail && (
        <EmailChangeDialog email={account.email} onClose={() => setChangingEmail(false)} />
      )}
      {changingPassword && (
        <PasswordDialog
          email={account.email}
          onClose={() => setChangingPassword(false)}
          onChanged={() => {
            setChangingPassword(false);
            setPasswordChanged(true);
          }}
        />
      )}
    </section>
  );
}
