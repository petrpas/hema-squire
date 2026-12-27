import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { useLocation } from "react-router-dom";

import { ApiError, api, type ContactEmailLink } from "./api";

type State =
  | { kind: "loading" }
  | { kind: "ready"; link: ContactEmailLink }
  | { kind: "done"; link: ContactEmailLink }
  | { kind: "invalid" };

/** Following a tournament's contact address link (spec
 *  `tournament-contact-email`, Another address is confirmed from its mailbox).
 *
 *  Inspected first, consuming nothing, and confirmed only by the reader, so a
 *  mail scanner opening the link confirms no address. The reader may hold no
 *  account: nobody is signed in, and the screen ends on a statement. */
export default function ConfirmContact() {
  const { t } = useTranslation();
  const location = useLocation();
  const key = location.hash.slice(1);
  const [state, setState] = useState<State>({ kind: "loading" });
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (key === "") {
      setState({ kind: "invalid" });
      return;
    }
    api.inspectContactEmail(key).then(
      (link) => setState({ kind: "ready", link }),
      () => setState({ kind: "invalid" }),
    );
  }, [key]);

  async function confirm() {
    setBusy(true);
    setFailed(false);
    try {
      setState({ kind: "done", link: await api.confirmContactEmail(key) });
    } catch (err) {
      if (err instanceof ApiError && err.status === 410) setState({ kind: "invalid" });
      else setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  if (state.kind === "loading") return <p>{t("common.loading")}</p>;

  if (state.kind === "invalid") {
    return (
      <div className="workspace">
        <section className="rail-card dashed contact-confirm-dead">
          <p className="rail-hint">{t("confirmContact.invalid")}</p>
        </section>
      </div>
    );
  }

  const { email, tournament } = state.link;
  return (
    <div className="workspace">
      <section className="rail-card contact-confirm">
        <h2>{t("confirmContact.title")}</h2>
        <p className="rail-hint">
          {t(state.kind === "done" ? "confirmContact.done" : "confirmContact.meaning", {
            email,
            tournament,
          })}
        </p>
        {failed && <p className="login-error">{t("confirmContact.failed")}</p>}
        {state.kind === "ready" && (
          <button
            type="button"
            className="btn-primary"
            disabled={busy}
            onClick={() => void confirm()}
          >
            {busy ? t("confirmContact.confirming") : t("confirmContact.confirm")}
          </button>
        )}
      </section>
    </div>
  );
}
