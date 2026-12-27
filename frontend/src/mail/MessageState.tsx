import { useTranslation } from "react-i18next";

import type { MailMessage } from "../api";

/** What is known of a message's delivery, in words. "Sent" is as far as it
 *  goes: the mail server accepted it, and nothing says it was delivered or read
 *  (spec mail-console, Messages are shown with their delivery state). */
export default function MessageState({
  message,
}: {
  message: Pick<MailMessage, "state" | "last_error">;
}) {
  const { t } = useTranslation();
  return (
    <>
      <span className={message.state === "failed" ? "mail-failed" : "state-text"}>
        {t(`mail.state.${message.state}`)}
      </span>
      {message.last_error !== null && (
        <span className="mail-error">{t("mail.lastError", { error: message.last_error })}</span>
      )}
    </>
  );
}
