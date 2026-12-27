import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { api, type MailMessageText } from "../api";
import { registeredMoment } from "../momentText";
import MessageState from "./MessageState";

/** One message, as plain text and with its attachments named (spec
 *  mail-console, A message is previewed as text). The note standing where a
 *  personal link was is part of the text the server kept: the link never
 *  reaches this screen. */
export default function MessagePreview({
  slug,
  id,
  timezone,
  reveal,
}: {
  slug: string;
  id: number;
  timezone: string | null;
  /** Narrow only: bring it into view, since it opens below the list. */
  reveal: boolean;
}) {
  const { t } = useTranslation();
  const [message, setMessage] = useState<MailMessageText | null>(null);
  const [failed, setFailed] = useState(false);
  const panel = useRef<HTMLElement | null>(null);

  useEffect(() => {
    let stale = false;
    api.mailMessage(slug, id).then(
      (loaded) => {
        if (!stale) setMessage(loaded);
      },
      () => {
        if (!stale) setFailed(true);
      },
    );
    return () => {
      stale = true;
    };
  }, [slug, id]);

  const loaded = message !== null;
  useEffect(() => {
    if (reveal && loaded) panel.current?.scrollIntoView({ block: "start" });
  }, [reveal, loaded]);

  if (message === null) {
    return (
      <p className={failed ? "field-error mail-preview" : "muted mail-preview"}>
        {failed ? t("mail.messageFailed") : t("common.loading")}
      </p>
    );
  }
  return (
    <article className="mail-preview" ref={panel}>
      <h3>{message.subject}</h3>
      <p className="mail-facts">
        <span className="mail-address">{t("mail.to", { address: message.recipient })}</span>
        <span className="mail-moment">{registeredMoment(message.created_at, timezone)}</span>
        <MessageState message={message} />
      </p>
      <div className="mail-text">{message.text}</div>
      {message.attachments.length > 0 && (
        <p className="mail-attachments">
          {t("mail.attachments", { names: message.attachments.join(", ") })}
        </p>
      )}
    </article>
  );
}
