import { useState } from "react";
import { useTranslation } from "react-i18next";

import { type ApiToken, api } from "../api";
import Modal from "../Modal";

/** Revoking a token, confirmed (spec `profile-page`, Revocation is
 *  confirmed). The way out reads "Back", not "Cancel": in Czech both that and
 *  the revocation would read "Zrušit". It cannot be undone: whatever holds the token is refused from
 *  its next request, and the remedy is a new token. */
export default function RevokeTokenDialog({
  token,
  onRevoked,
  onClose,
}: {
  token: ApiToken;
  onRevoked: (token: ApiToken) => void;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  async function revoke() {
    setBusy(true);
    setFailed(false);
    try {
      onRevoked(await api.revokeApiToken(token.id));
    } catch {
      setFailed(true);
      setBusy(false);
    }
  }

  return (
    <Modal onClose={onClose}>
      <div className="modal">
        <h2>{t("profile.api.revokeDialog.title", { name: token.name })}</h2>
        <p>{t("profile.api.revokeDialog.body")}</p>
        {failed && <p className="login-error">{t("profile.api.revokeDialog.failed")}</p>}
        <div className="modal-actions">
          <button type="button" className="secondary" onClick={onClose} disabled={busy}>
            {t("common.back")}
          </button>
          <button
            type="button"
            className="btn-danger"
            onClick={() => void revoke()}
            disabled={busy}
          >
            {t("profile.api.revokeDialog.confirm")}
          </button>
        </div>
      </div>
    </Modal>
  );
}
