import { type ReactNode, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { api, type Discipline, type Mail } from "../api";
import { useNarrow } from "../useNarrow";
import MailRail from "./MailRail";
import MessageList from "./MessageList";
import MessagePreview from "./MessagePreview";
import RecipientList from "./RecipientList";
import { filterRows, rowNames } from "./recipients";

/** The Mail phase: who is written to, what Squire sent them, and their
 *  addresses to take elsewhere (spec mail-console). Nothing is written here.
 *
 *  Three columns, the list, the messages above the open one, and the rail
 *  (design add-mail-tab D7). On a narrow screen the list and the messages take
 *  each other's place. */
export default function MailPhase({
  slug,
  timezone,
  disciplines,
  revision,
  renderRail,
}: {
  slug: string;
  timezone: string | null;
  disciplines: Pick<Discipline, "slug" | "name">[];
  /** Bumped by the console whenever the tournament changed elsewhere. */
  revision: number;
  renderRail: (panel: ReactNode) => ReactNode;
}) {
  const { t } = useTranslation();
  const narrow = useNarrow();
  const [mail, setMail] = useState<Mail | null>(null);
  const [failed, setFailed] = useState(false);
  const [search, setSearch] = useState("");
  const [narrowedTo, setDiscipline] = useState("");
  const [selected, setSelected] = useState<string | null>(null);
  const [openMessage, setOpenMessage] = useState<number | null>(null);
  // narrow only: whether the messages stand in the list's place
  const [reading, setReading] = useState(false);

  useEffect(() => {
    let stale = false;
    api.mail(slug).then(
      (loaded) => {
        if (stale) return;
        setMail(loaded);
        setFailed(false);
      },
      () => {
        if (!stale) setFailed(true);
      },
    );
    return () => {
      stale = true;
    };
  }, [slug, revision]);

  if (mail === null) {
    return (
      <main className="sheet-area">
        <p className="sheet-empty">{failed ? t("mail.loadFailed") : t("common.loading")}</p>
      </main>
    );
  }

  // a single discipline is no choice: narrowing to it would change nothing
  const choices = disciplines.length > 1 ? disciplines : [];
  // one that is no longer offered must not go on narrowing the list unseen
  const discipline = choices.some((choice) => choice.slug === narrowedTo) ? narrowedTo : "";
  const searched = filterRows(mail.rows, search, "");
  const listed = filterRows(searched, "", discipline);
  const row = mail.rows.find((candidate) => candidate.id === selected) ?? null;
  // a row no registration stands behind has been written nothing, and must not
  // claim the messages whose registration is gone
  const messages =
    row === null
      ? mail.messages
      : mail.messages.filter(
          (message) =>
            row.registration_id !== null && message.registration_id === row.registration_id,
        );

  function show(rowId: string | null, inPlace: boolean) {
    setSelected(rowId);
    setOpenMessage(null);
    setReading(inPlace);
  }

  return (
    <>
      <main className="mail-phase">
        {(!narrow || !reading) && (
          <RecipientList
            rows={listed}
            total={mail.rows.length}
            selected={selected}
            onSelect={(rowId) => show(rowId, true)}
            search={search}
            onSearch={setSearch}
            disciplines={choices}
            discipline={discipline}
            onDiscipline={setDiscipline}
            onAll={narrow ? () => show(null, true) : undefined}
          />
        )}
        {(!narrow || reading) && (
          <section className="mail-messages">
            <div className="mail-messages-head">
              <h2>{row === null ? t("mail.allMessages") : rowNames(row).first}</h2>
              {narrow ? (
                <button type="button" className="link-button" onClick={() => show(null, false)}>
                  {t("mail.back")}
                </button>
              ) : (
                row !== null && (
                  <button type="button" className="link-button" onClick={() => show(null, false)}>
                    {t("mail.allMessages")}
                  </button>
                )
              )}
            </div>
            <MessageList
              messages={messages}
              rows={mail.rows}
              selected={row}
              open={openMessage}
              onOpen={setOpenMessage}
              timezone={timezone}
            />
            {openMessage !== null && (
              <MessagePreview
                key={openMessage}
                slug={slug}
                id={openMessage}
                timezone={timezone}
                reveal={narrow}
              />
            )}
          </section>
        )}
      </main>
      {renderRail(
        <MailRail
          listed={listed}
          searched={searched}
          disciplines={choices}
          discipline={discipline}
        />,
      )}
    </>
  );
}
