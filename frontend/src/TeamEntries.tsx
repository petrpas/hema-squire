import { IconX } from "@tabler/icons-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import type { Discipline, TournamentDetail } from "./api";
import DotJoined from "./DotJoined";
import { formatMoneyWithEur } from "./money";
import QualificationLine from "./QualificationLine";

/** A team as a registration names it: its discipline and its name. `id` is
 *  carried for an amendment, which keeps an existing team by it. */
export interface TeamDraft {
  id?: number;
  slug: string;
  name: string;
}

/** The teams a registration enters, per team discipline: the discipline's fee
 *  per team and roster bounds, the teams named so far, each removable, and a
 *  name input that adds one more. A team is entered by its name alone; its
 *  roster is filled afterwards (spec team-disciplines).
 *
 *  The half-typed names are its own; the named teams are the caller's, who
 *  submits them. */
export default function TeamEntries({
  disciplines,
  teams,
  onChange,
  money,
}: {
  /** The tournament's team disciplines, in their order. */
  disciplines: Discipline[];
  teams: TeamDraft[];
  onChange: (next: TeamDraft[]) => void;
  money: Pick<TournamentDetail, "local_currency" | "eur_payments_enabled">;
}) {
  const { t } = useTranslation();
  const [newName, setNewName] = useState<Record<string, string>>({});

  function add(slug: string) {
    const name = (newName[slug] ?? "").trim();
    if (!name) return;
    onChange([...teams, { slug, name }]);
    setNewName((prev) => ({ ...prev, [slug]: "" }));
  }

  function remove(index: number) {
    onChange(teams.filter((_, i) => i !== index));
  }

  return (
    <div className="checklist">
      {disciplines.map((d) => {
        const fee = d.fee === null ? "—" : formatMoneyWithEur(d.fee, d.fee_eur, money);
        return (
          <div key={d.slug} className="team-discipline-block">
            <div className="detail-row">
              <strong>{d.name}</strong>
              <DotJoined
                parts={[
                  d.fee === null ? "—" : t("form.teams.perTeamFee", { amount: fee }),
                  t("form.teams.rosterBounds", { min: d.team_min, max: d.team_max }),
                ]}
              />
            </div>
            {d.qualification.length > 0 && (
              <div className="detail-extra">
                <QualificationLine criteria={d.qualification} />
              </div>
            )}
            {teams.map((team, index) =>
              team.slug === d.slug ? (
                // biome-ignore lint/suspicious/noArrayIndexKey: a list rebuilt from props; position is the only identity these rows have
                <div key={index} className="checklist-row team-row">
                  <span className="checklist-name">{team.name}</span>
                  <span className="checklist-price">{fee}</span>
                  <button
                    type="button"
                    className="row-action"
                    title={t("actions.delete")}
                    onClick={() => remove(index)}
                  >
                    <IconX size={16} stroke={1.5} />
                  </button>
                </div>
              ) : null,
            )}
            <div className="team-add-row">
              <input
                value={newName[d.slug] ?? ""}
                placeholder={t("form.teams.namePlaceholder")}
                onChange={(event) =>
                  setNewName((prev) => ({ ...prev, [d.slug]: event.target.value }))
                }
              />
              <button
                type="button"
                className="secondary"
                disabled={!(newName[d.slug] ?? "").trim()}
                onClick={() => add(d.slug)}
              >
                {t("form.teams.add")}
              </button>
            </div>
          </div>
        );
      })}
    </div>
  );
}
