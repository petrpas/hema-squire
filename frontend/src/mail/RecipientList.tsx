import { useTranslation } from "react-i18next";

import type { Discipline, MailRow } from "../api";
import CopyButton from "../CopyButton";
import { rowNames } from "./recipients";

/** Who is written to: a registration a row, the names on the first line and the
 *  address Squire writes to on the second (spec mail-console, The Mail phase
 *  lists registrations with their addresses). */
export default function RecipientList({
  rows,
  total,
  selected,
  onSelect,
  search,
  onSearch,
  disciplines,
  discipline,
  onDiscipline,
  onAll,
}: {
  rows: MailRow[];
  /** How many there are before the search and the discipline. */
  total: number;
  selected: string | null;
  onSelect: (rowId: string) => void;
  search: string;
  onSearch: (value: string) => void;
  disciplines: Pick<Discipline, "slug" | "name">[];
  discipline: string;
  onDiscipline: (slug: string) => void;
  /** Narrow only: the way to the whole tournament's messages, which a wide
   *  screen shows beside the list without being asked. */
  onAll?: () => void;
}) {
  const { t } = useTranslation();
  return (
    <section className="mail-recipients">
      <h1>{t("mail.title")}</h1>
      <div className="form-field">
        <input
          value={search}
          aria-label={t("mail.search")}
          placeholder={t("mail.search")}
          onChange={(event) => onSearch(event.target.value)}
        />
      </div>
      {disciplines.length > 0 && (
        <div className="form-field">
          <select
            value={discipline}
            aria-label={t("mail.discipline")}
            onChange={(event) => onDiscipline(event.target.value)}
          >
            <option value="">{t("mail.everyDiscipline")}</option>
            {disciplines.map((offered) => (
              <option key={offered.slug} value={offered.slug}>
                {offered.name}
              </option>
            ))}
          </select>
        </div>
      )}
      {onAll !== undefined && (
        <button type="button" className="link-button mail-all" onClick={onAll}>
          {t("mail.allMessages")}
        </button>
      )}
      {rows.length === 0 ? (
        <p className="sheet-empty">{t(total === 0 ? "mail.noRows" : "mail.noMatch")}</p>
      ) : (
        <ul className="mail-list">
          {rows.map((row) => (
            <Recipient key={row.id} row={row} open={row.id === selected} onSelect={onSelect} />
          ))}
        </ul>
      )}
    </section>
  );
}

function Recipient({
  row,
  open,
  onSelect,
}: {
  row: MailRow;
  open: boolean;
  onSelect: (rowId: string) => void;
}) {
  const { t } = useTranslation();
  const { first, second } = rowNames(row);
  return (
    <li className={row.live ? "mail-row" : "mail-row mail-row-gone"}>
      <button
        type="button"
        className={open ? "mail-pick active" : "mail-pick"}
        aria-pressed={open}
        onClick={() => onSelect(row.id)}
      >
        <span>
          {first}
          {second !== "" && <span className="muted"> · {second}</span>}
          {!row.live && <span className="state-text"> · {t("mail.notLive")}</span>}
        </span>
        <span className={row.email === null ? "muted" : "mail-address"}>
          {row.email ?? t("mail.noAddress")}
        </span>
      </button>
      {row.email !== null && (
        <CopyButton value={row.email} label={t("mail.copyOne")} done={t("common.copied")} />
      )}
    </li>
  );
}
