import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { type Account, type ApiToken, api } from "../api";
import ApiConnect from "./ApiConnect";
import ApiTokenRow from "./ApiTokenRow";
import NewTokenDialog from "./NewTokenDialog";
import RevokeTokenDialog from "./RevokeTokenDialog";

/** The account's personal access tokens (spec `profile-page`, The API tab
 *  manages personal access tokens): every one it still has, those that ended
 *  in the last 90 days included, a way to make one and a way to end one, and
 *  below them how to use one (`ApiConnect`).
 *
 *  A token made here reaches the rest of this page only as its row: the full
 *  token lives in the creation dialog's own state and goes with it. */
export default function ApiTab({ account }: { account: Account }) {
  const { t } = useTranslation();
  const [tokens, setTokens] = useState<ApiToken[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [creating, setCreating] = useState(false);
  const [revoking, setRevoking] = useState<ApiToken | null>(null);

  useEffect(() => {
    api.apiTokens().then(setTokens, () => setFailed(true));
  }, []);

  function replace(token: ApiToken) {
    setTokens((current) => (current ?? []).map((row) => (row.id === token.id ? token : row)));
  }

  return (
    <>
      <section className="rail-card">
        <h2>{t("profile.api.title")}</h2>
        <p>{t("profile.api.summary")}</p>
        <div>
          <button type="button" className="secondary" onClick={() => setCreating(true)}>
            {t("profile.api.create")}
          </button>
        </div>
        {failed ? (
          <p className="login-error">{t("profile.api.loadFailed")}</p>
        ) : tokens === null ? (
          <p>{t("common.loading")}</p>
        ) : tokens.length === 0 ? (
          <p className="rail-hint">{t("profile.api.none")}</p>
        ) : (
          <ul className="api-tokens">
            {tokens.map((token) => (
              <ApiTokenRow
                key={token.id}
                token={token}
                language={account.language}
                onRevoke={() => setRevoking(token)}
              />
            ))}
          </ul>
        )}
      </section>
      <ApiConnect />
      {creating && (
        <NewTokenDialog
          email={account.email}
          onCreated={(token) => setTokens((current) => [token, ...(current ?? [])])}
          onClose={() => setCreating(false)}
        />
      )}
      {revoking && (
        <RevokeTokenDialog
          token={revoking}
          onRevoked={(token) => {
            replace(token);
            setRevoking(null);
          }}
          onClose={() => setRevoking(null)}
        />
      )}
    </>
  );
}
