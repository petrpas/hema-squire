import { useState } from "react";
import { useTranslation } from "react-i18next";

import type { Discipline, MailRow } from "../api";
import CopyButton from "../CopyButton";
import Modal from "../Modal";
import { addressesOf, filterRows } from "./recipients";

/** Whose addresses to copy: everyone's or one discipline's, each with how many
 *  that is (spec mail-console, Addresses can be copied). Opens on the
 *  discipline the list is narrowed to, so what is on screen is what is copied
 *  unless another is chosen. `rows` are those the search left. */
export default function CopyAddressesDialog({
  rows,
  disciplines,
  initial,
  onClose,
}: {
  rows: MailRow[];
  disciplines: Pick<Discipline, "slug" | "name">[];
  initial: string;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const [chosen, setChosen] = useState(initial);
  const options = [{ slug: "", name: t("mail.everyDiscipline") }, ...disciplines].map((option) => ({
    ...option,
    ...addressesOf(filterRows(rows, "", option.slug)),
  }));
  const choice = options.find((option) => option.slug === chosen);

  return (
    <Modal onClose={onClose}>
      <div className="modal">
        <h2>{t("mail.copyAll")}</h2>
        <fieldset className="form-field mail-copy-choice">
          <legend>{t("mail.discipline")}</legend>
          {options.map((option) => (
            <label key={option.slug} className="mail-copy-option">
              <input
                type="radio"
                name="mail-copy-discipline"
                checked={option.slug === chosen}
                onChange={() => setChosen(option.slug)}
              />
              <span>{option.name}</span>
              <span className="mail-copy-count">{option.addresses.length}</span>
            </label>
          ))}
        </fieldset>
        {choice !== undefined && choice.missing > 0 && (
          <p className="rail-hint">{t("mail.missingCount", { count: choice.missing })}</p>
        )}
        <p className="rail-hint">{t("mail.blindCopy")}</p>
        <div className="modal-actions">
          {choice !== undefined && choice.addresses.length > 0 && (
            <CopyButton
              key={chosen}
              value={choice.addresses.join(", ")}
              label={t("common.copy")}
              done={t("common.copied")}
              worded
            />
          )}
          <button type="button" className="secondary" onClick={onClose}>
            {t("common.close")}
          </button>
        </div>
      </div>
    </Modal>
  );
}
