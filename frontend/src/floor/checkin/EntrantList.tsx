import { useTranslation } from "react-i18next";

import { useNarrow } from "../useNarrow";
import type { Entrant, Order } from "./deskModel";
import { EntrantState, stateClass } from "./EntrantState";
import { NameHeading } from "./NameHeading";
import { WithdrawAction } from "./WithdrawAction";

/** An individual discipline: who of its entrants enters it (spec
 *  floor-checkin, A discipline's tab shows who enters it). */
export function EntrantList({
  entrants,
  closed,
  order,
  onOrder,
  onWithdraw,
}: {
  entrants: Entrant[];
  closed: boolean;
  order: Order;
  onOrder: (next: Order) => void;
  onWithdraw: (entry: string, out: boolean) => void;
}) {
  const { t } = useTranslation();
  const narrow = useNarrow();

  if (entrants.length === 0) return <p className="muted">{t("floor.checkin.nobody")}</p>;

  return (
    <table className="sheet-table floor-desk">
      <thead>
        <tr>
          <NameHeading order={order} onOrder={onOrder} />
          {!narrow && <th scope="col">{t("floor.data.club")}</th>}
          <th scope="col" className="desk-paid">
            {t("floor.checkin.paid")}
          </th>
          <th scope="col" className="col-actions">
            <span className="visually-hidden">{t("floor.checkin.actions")}</span>
          </th>
        </tr>
      </thead>
      <tbody>
        {entrants.map(({ person, entry }) => (
          <tr key={person.key} className={stateClass(entry)}>
            <th scope="row">
              <span className="desk-name">{person.name}</span>
              <EntrantState entry={entry} />
              {narrow && person.club && <span className="desk-club">{person.club}</span>}
            </th>
            {!narrow && <td>{person.club}</td>}
            <td>{t(entry.paid ? "export.yes" : "export.no")}</td>
            <td className="col-actions">
              <WithdrawAction
                withdrawn={entry.withdrawn}
                arrived={person.arrived}
                closed={closed}
                onWithdraw={(out) => onWithdraw(entry.entry_key, out)}
              />
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
