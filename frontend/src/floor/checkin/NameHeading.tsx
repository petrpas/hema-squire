import { useTranslation } from "react-i18next";

import type { Order } from "./deskModel";

/** The name column's heading: says which name the list goes by, and switches
 *  to the other (spec floor-checkin, The desk is ordered by surname or by
 *  first name). */
export function NameHeading({ order, onOrder }: { order: Order; onOrder: (next: Order) => void }) {
  const { t } = useTranslation();
  return (
    <th scope="col" aria-sort="ascending">
      <button
        type="button"
        className="sort-header"
        onClick={() => onOrder(order === "surname" ? "first" : "surname")}
      >
        {t(order === "surname" ? "floor.checkin.bySurname" : "floor.checkin.byFirst")}
      </button>
    </th>
  );
}
