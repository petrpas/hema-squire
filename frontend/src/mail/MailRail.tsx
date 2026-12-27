import { useState } from "react";
import { useTranslation } from "react-i18next";

import type { Discipline, MailRow } from "../api";
import CopyButton, { clipboardAvailable } from "../CopyButton";
import CopyAddressesDialog from "./CopyAddressesDialog";
import { addressesOf } from "./recipients";

/** The phase's one action: every listed address at once, for a mail client of
 *  the organizer's own (spec mail-console, Addresses can be copied). The
 *  counts are of the listed rows; the copy asks which discipline, where the
 *  tournament has any. */
export default function MailRail({
  listed,
  searched,
  disciplines,
  discipline,
}: {
  listed: MailRow[];
  /** What the search left, whatever discipline the list is narrowed to. */
  searched: MailRow[];
  disciplines: Pick<Discipline, "slug" | "name">[];
  discipline: string;
}) {
  const { t } = useTranslation();
  const [choosing, setChoosing] = useState(false);
  const { addresses, missing } = addressesOf(listed);
  const offered = disciplines.length > 0 ? addressesOf(searched).addresses : addresses;
  return (
    <section className="rail-card">
      <h2>{t("mail.addressesTitle")}</h2>
      <p>{t("mail.addressCount", { count: addresses.length })}</p>
      {missing > 0 && <p className="rail-hint">{t("mail.missingCount", { count: missing })}</p>}
      {offered.length > 0 && clipboardAvailable() && (
        <p className="mail-copy-all">
          {disciplines.length > 0 ? (
            <button type="button" className="secondary" onClick={() => setChoosing(true)}>
              {t("mail.copyAll")}
            </button>
          ) : (
            <CopyButton
              value={offered.join(", ")}
              label={t("mail.copyAll")}
              done={t("common.copied")}
              worded
            />
          )}
        </p>
      )}
      <p className="rail-hint">{t("mail.blindCopy")}</p>
      {choosing && (
        <CopyAddressesDialog
          rows={searched}
          disciplines={disciplines}
          initial={discipline}
          onClose={() => setChoosing(false)}
        />
      )}
    </section>
  );
}
