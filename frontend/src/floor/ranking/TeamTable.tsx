import { Fragment } from "react";
import { useTranslation } from "react-i18next";

import type { RankedTeam } from "../floorApi";
import { PlaceName } from "./PlaceName";
import { type RankedProps, RankedRows } from "./RankedRows";

/** "5.0" and "4.67": a figure always reads as an average. */
function average(figure: number): string {
  return figure.toLocaleString("en", { minimumFractionDigits: 1, maximumFractionDigits: 2 });
}

/** A team discipline's teams in the order that seeds the bracket, each with
 *  the places its figure averages (spec floor-bracket, Team disciplines
 *  eliminate teams). */
export function TeamTable({
  rows,
  members,
  ...ranked
}: RankedProps & {
  rows: RankedTeam[];
  /** The members' keys in the order of their ranking, which the places count. */
  members: readonly string[];
}) {
  const { t } = useTranslation();
  return (
    <div className="floor-ranking-scroll">
      <table className="sheet-table floor-ranking">
        <thead>
          <tr>
            <th scope="col">#</th>
            <th scope="col">{t("floor.ranking.team")}</th>
            <th scope="col">{t("floor.ranking.figure")}</th>
            <th scope="col">{t("floor.ranking.places")}</th>
            <th scope="col">
              <span className="visually-hidden">{t("floor.ranking.action")}</span>
            </th>
          </tr>
        </thead>
        <RankedRows
          rows={rows}
          columns={2}
          figures={(row) => (
            <>
              <td>{average(row.figure)}</td>
              <td>
                {row.places.map((place, index) => {
                  const member = members[place - 1];
                  return (
                    <Fragment key={place}>
                      {index > 0 && ", "}
                      {member === undefined ? (
                        place
                      ) : (
                        <PlaceName place={place} name={ranked.name(member)} />
                      )}
                    </Fragment>
                  );
                })}
              </td>
            </>
          )}
          {...ranked}
        />
      </table>
    </div>
  );
}
