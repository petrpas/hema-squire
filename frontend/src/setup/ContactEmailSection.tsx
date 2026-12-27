import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { ApiError, api, type ContactEmail } from "../api";
import HelpHint from "../HelpHint";

/** Where fencers' replies to the tournament's messages go (spec
 *  `tournament-contact-email`, Setup says who will see the address).
 *
 *  Acts through its own controls and registers no saver, like the rest of
 *  `OTHER`: another address is a request its mailbox confirms, not a value a
 *  tab save could write. That fencers see the address stands in plain sight
 *  rather than in the hint, since it is a disclosure and not help. */
export function ContactEmailSection({ slug }: { slug: string }) {
  const { t } = useTranslation();
  const [contact, setContact] = useState<ContactEmail | null>(null);
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.contactEmail(slug).then(setContact, () => setError("loadFailed"));
  }, [slug]);

  async function act(change: () => Promise<ContactEmail>) {
    setBusy(true);
    setError(null);
    try {
      setContact(await change());
      setEmail("");
    } catch (err) {
      if (err instanceof ApiError && err.detail === "contact_email_is_squires") setError("squires");
      else if (err instanceof ApiError && err.status === 422) setError("invalid");
      else setError("failed");
    } finally {
      setBusy(false);
    }
  }

  function inForce({ email: address, is_default }: ContactEmail) {
    if (address === null) return t("setup.contactEmail.none");
    return t(is_default ? "setup.contactEmail.default" : "setup.contactEmail.set", {
      email: address,
    });
  }

  return (
    <section className="rail-card contact-email">
      <h2>
        {t("setup.contactEmail.title")}
        <HelpHint text={t("setup.contactEmail.hint")} />
      </h2>
      {contact && (
        <>
          <p className="contact-email-in-force">{inForce(contact)}</p>
          {contact.email !== null && <p className="rail-hint">{t("setup.contactEmail.visible")}</p>}
          {contact.pending !== null && (
            <p className="contact-email-pending">
              {t("setup.contactEmail.pending", { email: contact.pending })}
            </p>
          )}
          {(!contact.is_default || contact.pending !== null) && (
            <button
              type="button"
              className="secondary"
              disabled={busy}
              onClick={() => void act(() => api.resetContactEmail(slug))}
            >
              {t(
                contact.is_default
                  ? "setup.contactEmail.cancelPending"
                  : "setup.contactEmail.useDefault",
              )}
            </button>
          )}
        </>
      )}
      <form
        className="inline-form"
        noValidate
        onSubmit={(event) => {
          event.preventDefault();
          void act(() => api.requestContactEmail(slug, email.trim()));
        }}
      >
        <input
          type="email"
          autoComplete="off"
          value={email}
          aria-label={t("setup.contactEmail.label")}
          placeholder={t("setup.contactEmail.label")}
          aria-invalid={error === "squires" || error === "invalid" ? true : undefined}
          aria-describedby={error === null ? undefined : "contact-email-error"}
          onChange={(event) => setEmail(event.target.value)}
        />
        <button type="submit" className="secondary" disabled={busy || email.trim() === ""}>
          {busy ? t("setup.contactEmail.submitting") : t("setup.contactEmail.submit")}
        </button>
      </form>
      {error && (
        <p className="login-error" id="contact-email-error">
          {t(`setup.contactEmail.${error}`)}
        </p>
      )}
    </section>
  );
}
