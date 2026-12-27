import { useTranslation } from "react-i18next";

import type { MailMessage, MailRow } from "../api";
import { registeredMoment } from "../momentText";
import MessageState from "./MessageState";
import { rowNames, sameAddress } from "./recipients";

/** The messages sent, newest first as they arrive: one registration's, or the
 *  whole tournament's where none is selected. */
export default function MessageList({
  messages,
  rows,
  selected,
  open,
  onOpen,
  timezone,
}: {
  messages: MailMessage[];
  rows: MailRow[];
  selected: MailRow | null;
  open: number | null;
  onOpen: (id: number) => void;
  timezone: string | null;
}) {
  const { t } = useTranslation();
  if (messages.length === 0) {
    return (
      <p className="sheet-empty">{t(selected === null ? "mail.noMessages" : "mail.noneSent")}</p>
    );
  }
  const byRegistration = new Map(rows.map((row) => [row.registration_id, row]));

  /** Whose message it is. In the whole list the registration's name says it;
   *  the address is added wherever it is not the one the row states, so a
   *  message to somebody who has since left the seat names them. */
  function addressee(message: MailMessage): string | null {
    const row =
      message.registration_id === null ? undefined : byRegistration.get(message.registration_id);
    const named = selected === null && row !== undefined ? rowNames(row).first : null;
    const address = sameAddress(row?.email ?? null, message.recipient) ? null : message.recipient;
    return [named, address].filter((part) => part !== null).join(" · ") || null;
  }

  return (
    <ul className="mail-list mail-message-list">
      {messages.map((message) => {
        const to = addressee(message);
        return (
          <li key={message.id} className="mail-row">
            <button
              type="button"
              className={message.id === open ? "mail-pick active" : "mail-pick"}
              aria-pressed={message.id === open}
              onClick={() => onOpen(message.id)}
            >
              <span>{message.subject}</span>
              {to !== null && <span className="mail-to">{to}</span>}
              <span className="mail-facts">
                <span className="mail-moment">
                  {registeredMoment(message.created_at, timezone)}
                </span>
                <MessageState message={message} />
              </span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}
