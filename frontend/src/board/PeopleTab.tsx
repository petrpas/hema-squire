import { IconArrowBackUp, IconSearch } from "@tabler/icons-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import type { HRProfile } from "../api";
import { TabLayout } from "../console/TabLayout";
import EditableCell from "../EditableCell";
import HRSearchPicker from "../HRSearch";
import Modal from "../Modal";
import { type Board, type BoardPerson, boardApi, type PersonField } from "./boardApi";
import JournalCard from "./JournalCard";
import { refusalText } from "./refusal";

/** Osoby: every person and team of the tournament's results, their
 *  corrections, and the corrections that find nobody (spec board-standing,
 *  Person corrections apply everywhere and survive sources). */
export default function PeopleTab({
  slug,
  board,
  onChanged,
}: {
  slug: string;
  board: Board;
  onChanged: () => void;
}) {
  const { t } = useTranslation();
  const [error, setError] = useState<string | null>(null);
  const [lookup, setLookup] = useState<BoardPerson | null>(null);
  const [busy, setBusy] = useState(false);
  const names = new Map(board.disciplines.map((d) => [d.slug, d.name]));

  async function act(work: () => Promise<unknown>) {
    setBusy(true);
    setError(null);
    try {
      await work();
      onChanged();
    } catch (failure) {
      setError(refusalText(t, failure));
    } finally {
      setBusy(false);
    }
  }

  const correct = (person: BoardPerson, field: PersonField, value: string | number | null) =>
    act(() => boardApi.correct(slug, person.key, field, value));

  function cell(person: BoardPerson, field: Exclude<PersonField, "hr_id">) {
    const values = person.values[field];
    const shown = values.filter((v) => v !== null).join(" / ");
    const rule = person.rules[field];
    return (
      <td className={values.length > 1 ? "board-disagree" : undefined}>
        <div className="board-cell">
          <EditableCell
            display={shown}
            label={t(`board.people.${field}`)}
            value={values.length === 1 ? values[0] : ""}
            onSave={(value) => void correct(person, field, value)}
          />
          {values.length > 1 && <span className="muted">{t("board.people.disagree")}</span>}
          {rule !== undefined && (
            <button
              type="button"
              className="row-action"
              disabled={busy}
              title={t("board.people.undo")}
              aria-label={t("board.people.undoField", { field: t(`board.people.${field}`) })}
              onClick={() => void act(() => boardApi.deleteRule(slug, rule))}
            >
              <IconArrowBackUp size={16} stroke={1.5} />
            </button>
          )}
        </div>
      </td>
    );
  }

  const persons = board.persons;
  return (
    <TabLayout tabName={t("board.tabs.people")} panel={<JournalCard slug={slug} board={board} />}>
      <div className="board-body">
        {error && <p className="field-error board-notice">{error}</p>}
        {persons.length === 0 ? (
          <p className="board-message muted">{t("board.people.none")}</p>
        ) : (
          <div className="sheet-scroll">
            <table className="sheet-table board-table">
              <thead>
                <tr>
                  <th>{t("board.people.name")}</th>
                  <th>{t("board.people.club")}</th>
                  <th>{t("board.people.nationality")}</th>
                  <th>{t("board.people.hr_id")}</th>
                  <th>{t("board.people.disciplines")}</th>
                </tr>
              </thead>
              <tbody>
                {persons.map((person) => {
                  const hrRule = person.rules.hr_id;
                  const hr = person.values.hr_id.filter((v) => v !== null).join(" / ");
                  const sourceNames = person.source_names.filter(
                    (n) => !person.values.name.includes(n),
                  );
                  return (
                    <tr key={person.key}>
                      {cell(person, "name")}
                      {cell(person, "club")}
                      {cell(person, "nationality")}
                      <td>
                        <div className="board-cell">
                          <span className="hr-number">{hr}</span>
                          {!person.team && (
                            <button
                              type="button"
                              className="row-action"
                              disabled={busy}
                              title={t("board.people.lookup")}
                              aria-label={t("board.people.lookupNamed", {
                                name: person.values.name[0] ?? "",
                              })}
                              onClick={() => setLookup(person)}
                            >
                              <IconSearch size={16} stroke={1.5} />
                            </button>
                          )}
                          {hrRule !== undefined && (
                            <button
                              type="button"
                              className="row-action"
                              disabled={busy}
                              title={t("board.people.undo")}
                              aria-label={t("board.people.undoField", {
                                field: t("board.people.hr_id"),
                              })}
                              onClick={() => void act(() => boardApi.deleteRule(slug, hrRule))}
                            >
                              <IconArrowBackUp size={16} stroke={1.5} />
                            </button>
                          )}
                        </div>
                        {sourceNames.length > 0 && (
                          <div className="muted board-source-name">
                            {t("board.people.sourceName", { names: sourceNames.join(", ") })}
                          </div>
                        )}
                      </td>
                      <td>
                        {person.disciplines.map((slugOf) => names.get(slugOf) ?? slugOf).join(", ")}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {board.orphaned.length > 0 && (
          <section className="board-section">
            <h2>{t("board.people.orphaned")}</h2>
            <p className="rail-hint">{t("board.people.orphanedHint")}</p>
            <ul className="board-history">
              {board.orphaned.map((orphan) => (
                <li key={orphan.rule_id}>
                  {t("board.people.orphan", {
                    key: orphan.key,
                    field: t(`board.people.${orphan.field}`),
                    value: orphan.value ?? "—",
                  })}{" "}
                  <button
                    type="button"
                    className="button-quiet"
                    disabled={busy}
                    onClick={() => void act(() => boardApi.deleteRule(slug, orphan.rule_id))}
                  >
                    {t("board.people.deleteOrphan")}
                  </button>
                </li>
              ))}
            </ul>
          </section>
        )}

        {lookup !== null && (
          <Modal onClose={() => setLookup(null)}>
            <div className="modal">
              <h2>{t("board.people.lookupTitle", { name: lookup.values.name[0] ?? "" })}</h2>
              <HRSearchPicker
                initialQuery={String(lookup.source_names[0] ?? "")}
                busy={busy}
                onCancel={() => setLookup(null)}
                onConfirm={(profile: HRProfile) => {
                  const person = lookup;
                  setLookup(null);
                  void correct(person, "hr_id", profile.hr_id);
                }}
              />
            </div>
          </Modal>
        )}
      </div>
    </TabLayout>
  );
}
