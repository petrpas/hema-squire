import { useTranslation } from "react-i18next";

import { useNarrow } from "../useNarrow";
import type { Order, TeamGroup } from "./deskModel";
import { EntrantState, stateClass } from "./EntrantState";
import { NameHeading } from "./NameHeading";
import { WithdrawAction } from "./WithdrawAction";

/** A team discipline: every team, present or not, with its lineup beneath it.
 *  The withdrawal is the team's and stands on its row alone (spec
 *  floor-checkin, Withdrawal is per entry and stays in the floor). */
export function TeamList({
  groups,
  closed,
  order,
  onOrder,
  onWithdraw,
}: {
  groups: TeamGroup[];
  closed: boolean;
  order: Order;
  onOrder: (next: Order) => void;
  onWithdraw: (entry: string, out: boolean) => void;
}) {
  const { t } = useTranslation();
  const narrow = useNarrow();

  if (groups.length === 0) return <p className="muted">{t("floor.checkin.nobody")}</p>;

  function standing({ team, enters }: TeamGroup): string {
    if (team.withdrawn) return t("floor.checkin.teamWithdrawn");
    if (enters) return t("floor.checkin.teamPresent");
    if (closed) return t("floor.checkin.teamNotIn");
    return t("floor.checkin.teamShort", { count: team.short_by });
  }

  return (
    <table className="sheet-table floor-desk">
      <thead>
        <tr>
          <NameHeading order={order} onOrder={onOrder} />
          {!narrow && <th scope="col">{t("floor.data.club")}</th>}
          <th scope="col" className="desk-standing">
            {t("floor.checkin.lineup")}
          </th>
          <th scope="col" className="desk-paid">
            {t("floor.checkin.paid")}
          </th>
          <th scope="col" className="col-actions">
            <span className="visually-hidden">{t("floor.checkin.actions")}</span>
          </th>
        </tr>
      </thead>
      {groups.map((group) => {
        const { team, fencers, arrived, enters } = group;
        return (
          <tbody key={team.key}>
            <tr
              className={["desk-team", stateClass({ withdrawn: team.withdrawn, enters })]
                .filter(Boolean)
                .join(" ")}
            >
              <th scope="rowgroup">
                <span className="desk-name">{team.name}</span>
              </th>
              {!narrow && <td />}
              <td className="desk-standing">
                <span className="desk-figure">
                  {arrived} / {fencers.length}
                </span>
                {`, ${standing(group)}`}
              </td>
              <td>{t(team.paid ? "export.yes" : "export.no")}</td>
              <td className="col-actions">
                <WithdrawAction
                  withdrawn={team.withdrawn}
                  arrived={arrived > 0}
                  closed={closed}
                  onWithdraw={(out) => onWithdraw(team.key, out)}
                />
              </td>
            </tr>
            {fencers.map(({ person, entry }) => (
              <tr key={person.key} className={stateClass(entry)}>
                <th scope="row" className="desk-fencer" colSpan={narrow ? 4 : undefined}>
                  <span className="desk-name">{person.name}</span>
                  <EntrantState entry={entry} />
                  {narrow && person.club && <span className="desk-club">{person.club}</span>}
                </th>
                {!narrow && (
                  <>
                    <td>{person.club}</td>
                    <td colSpan={3} />
                  </>
                )}
              </tr>
            ))}
          </tbody>
        );
      })}
    </table>
  );
}
