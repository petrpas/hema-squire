import { useState } from "react";
import { useTranslation } from "react-i18next";

import { ApiError, type ApiToken, api, type TokenArea, type TokenLevelChoice } from "../api";
import CopyButton from "../CopyButton";
import { FIELD_CONSTRAINTS } from "../constraints";
import Modal from "../Modal";

const VALIDITIES = [30, 90, 365];
const LEVELS: TokenLevelChoice[] = ["off", "read", "write"];
const AREAS: TokenArea[] = ["setup", "data"];

/** `Nový token…` (spec `profile-page`, api-tokens): the name, how long it
 *  lasts, what it may touch and the password, and then the token, once.
 *
 *  The password is asked although the browser is signed in: a session that
 *  falls into the wrong hands lasts hours, a token made from it a year. A
 *  wrong one is refused in place, as on the password change. The token itself
 *  is held only in this dialog's state, so closing it leaves no copy on the
 *  page; the list learns of the token as a row with its hint. */
export default function NewTokenDialog({
  email,
  onCreated,
  onClose,
}: {
  email: string;
  onCreated: (token: ApiToken) => void;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const [name, setName] = useState("");
  const [validity, setValidity] = useState(90);
  const [levels, setLevels] = useState<Record<TokenArea, TokenLevelChoice>>({
    setup: "off",
    data: "off",
  });
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [made, setMade] = useState<string | null>(null);
  const nothingGranted = levels.setup === "off" && levels.data === "off";

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (nothingGranted) {
      setError(t("profile.api.form.nothing"));
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const created = await api.createApiToken({
        name: name.trim(),
        validity_days: validity,
        setup: levels.setup,
        data: levels.data,
        password,
      });
      setMade(created.token);
      onCreated(created.created);
    } catch (err) {
      const code = err instanceof ApiError ? err.detail : null;
      setError(
        code === "wrong_password"
          ? t("profile.password.wrong")
          : code === "token_without_permission"
            ? t("profile.api.form.nothing")
            : t("profile.api.form.failed"),
      );
    } finally {
      setBusy(false);
    }
  }

  if (made !== null) {
    return (
      <Modal onClose={onClose}>
        <div className="modal">
          <h2>{t("profile.api.made.title")}</h2>
          <p>{t("profile.api.made.once")}</p>
          <p className="api-token-secret">
            <code>{made}</code>
            <CopyButton
              value={made}
              label={t("profile.api.made.copy")}
              done={t("profile.api.made.copied")}
            />
          </p>
          <div className="modal-actions">
            <button type="button" className="btn-primary" onClick={onClose}>
              {t("common.close")}
            </button>
          </div>
        </div>
      </Modal>
    );
  }

  return (
    <Modal onClose={onClose}>
      <form className="modal" onSubmit={submit}>
        <h2>{t("profile.api.form.title")}</h2>
        <input name="email" type="email" autoComplete="username" value={email} readOnly hidden />
        <div className="form-fields">
          <label className="form-field">
            <span>{t("profile.api.form.name")}</span>
            <input
              name="token-name"
              value={name}
              onChange={(event) => setName(event.target.value)}
              required
              maxLength={FIELD_CONSTRAINTS["ApiTokenIn.name"]?.maxLength}
              autoComplete="off"
              autoFocus
            />
          </label>
          <label className="form-field">
            <span>{t("profile.api.form.validity")}</span>
            <select value={validity} onChange={(event) => setValidity(Number(event.target.value))}>
              {VALIDITIES.map((days) => (
                <option key={days} value={days}>
                  {t(`profile.api.form.days.${days}`)}
                </option>
              ))}
            </select>
          </label>
          {AREAS.map((area) => (
            <fieldset key={area} className="api-token-level">
              <legend>{t(`profile.api.area.${area}`)}</legend>
              <p className="rail-hint">{t(`profile.api.form.areaHint.${area}`)}</p>
              <div className="currency-mode-control">
                {LEVELS.map((level) => (
                  <label key={level} className="qualification-option">
                    <input
                      type="radio"
                      name={`token-${area}`}
                      checked={levels[area] === level}
                      onChange={() => setLevels({ ...levels, [area]: level })}
                    />
                    {t(`profile.api.levelChoice.${level}`)}
                  </label>
                ))}
              </div>
            </fieldset>
          ))}
          <label className="form-field">
            <span>{t("profile.api.form.password")}</span>
            <input
              name="current-password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
            />
          </label>
        </div>
        {error && <p className="login-error">{error}</p>}
        <div className="modal-actions">
          <button type="button" className="secondary" onClick={onClose} disabled={busy}>
            {t("common.cancel")}
          </button>
          <button type="submit" className="btn-primary" disabled={busy}>
            {t("profile.api.form.submit")}
          </button>
        </div>
      </form>
    </Modal>
  );
}
