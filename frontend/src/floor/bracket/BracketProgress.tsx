import { useTranslation } from "react-i18next";

import type { BracketMatch, BracketShape } from "../floorApi";
import { boutName, roundName } from "./labels";
import { isRecorded } from "./order";

/** As many of the bouts still to be recorded are named; more would be a list
 *  of the tree. */
const NAMED = 4;

/** What the final standing waits for: how many bouts are recorded, round by
 *  round, and the last few by name, each leading to its bout (spec
 *  floor-bracket, The panel says what the final standing waits for). */
export function BracketProgress({
  shape,
  onOpen,
}: {
  shape: BracketShape;
  onOpen: (match: BracketMatch) => void;
}) {
  const { t } = useTranslation();
  const { size, matches } = shape;
  const count = (of: BracketMatch[]) => ({ done: of.filter(isRecorded).length, total: of.length });
  const third = matches.filter((match) => match.third);
  const rows = Array.from({ length: Math.log2(size) }, (_, round) => ({
    label: roundName(t, size, round),
    ...count(matches.filter((match) => match.round === round && !match.third)),
  }));
  if (third.length > 0) rows.push({ label: t("floor.bracket.third"), ...count(third) });
  const missing = matches.filter((match) => !isRecorded(match));

  return (
    <>
      <p>{t("floor.bracket.recorded", count(matches))}</p>
      <dl className="floor-bracket-progress">
        {rows.map(({ label, done, total }) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{t("floor.poolResults.progress", { done, total })}</dd>
          </div>
        ))}
      </dl>
      {missing.length > 0 && missing.length <= NAMED && (
        <div className="floor-bracket-missing">
          <p>{t("floor.bracket.missing")}</p>
          <ul>
            {missing.map((match) => (
              <li key={`${match.round}:${match.position}`}>
                <button type="button" className="link-button" onClick={() => onOpen(match)}>
                  {boutName(t, size, match)}
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </>
  );
}
