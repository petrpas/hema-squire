import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { type Board, boardApi, type JournalEntry } from "./boardApi";
import { momentText } from "./refusal";

/** Board's journal, newest first: every rule made and deleted, by whom and
 *  when (spec board-standing, Board's changes are journaled). Read again
 *  whenever the board changes. */
export default function JournalCard({ slug, board }: { slug: string; board: Board }) {
  const { t, i18n } = useTranslation();
  const [entries, setEntries] = useState<JournalEntry[] | null>(null);

  useEffect(() => {
    boardApi.journal(slug).then(setEntries, () => setEntries([]));
  }, [slug, board]);

  return (
    <section className="rail-card">
      <h2>{t("board.journal.title")}</h2>
      {entries === null ? (
        <p className="rail-hint">{t("common.loading")}</p>
      ) : entries.length === 0 ? (
        <p className="rail-hint">{t("board.journal.empty")}</p>
      ) : (
        <ul className="board-journal">
          {entries.slice(0, 200).map((entry) => (
            <li key={`${entry.rule_id}-${entry.action}-${entry.at}`}>
              <span className="muted">{momentText(entry.at, i18n.language)}</span>{" "}
              {t(`board.journal.${entry.action}`)} · {describe(t, entry, board)} · {entry.actor}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function describe(
  t: (key: string, options?: Record<string, unknown>) => string,
  entry: JournalEntry,
  board: Board,
) {
  // the rule names a person by key and a discipline by slug; the journal says
  // both as the board shows them now, falling back to what the rule holds
  const personName = (key: string) =>
    board.persons.find((p) => p.key === key)?.values.name[0] ?? key;
  const payload = entry.payload;
  if (entry.kind === "board_person_field") {
    return t("board.journal.person", {
      name: personName(entry.target),
      field: t(`board.people.${String(payload.field)}`),
      value: payload.value ?? "—",
    });
  }
  const [slug = ""] = entry.target.split(":");
  const discipline = board.disciplines.find((d) => d.slug === slug)?.name ?? slug;
  // a pick places the row next and names no position
  const op = payload.op === "place" && payload.position == null ? "placeNext" : String(payload.op);
  return t(`board.journal.order.${op}`, {
    discipline,
    position: payload.position ?? "",
    name: payload.name ?? personName(entry.target.slice(slug.length + 1)),
  });
}
