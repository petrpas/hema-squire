import { IconChevronRight } from "@tabler/icons-react";
import type { KeyboardEvent } from "react";
import { useTranslation } from "react-i18next";

import type { BracketSide } from "../floorApi";
import RowAction from "../RowAction";
import type { SideName } from "./drafts";

/** One side of a bout: its seed, who stands there, the score and the arrow
 *  that sends them on (design rework-floor-bracket-screen D3, D4). */
export function SideRow({
  side,
  of,
  label,
  bout,
  entry,
}: {
  side: SideName;
  of: BracketSide;
  /** The name, or the bout the side waits for. */
  label: string;
  /** The bout in full, for the field's name. */
  bout: string;
  /** Null where nothing can be recorded. */
  entry: {
    score: string;
    /** They did not turn up: there is no score to type. */
    out: boolean;
    /** null until the bout is recorded */
    won: boolean | null;
    onScore: (value: string) => void;
    onEnter: () => void;
    onAdvance: (keyboard: boolean) => void;
    /** Up and down go from one arrow to the other. */
    onOther: () => void;
  } | null;
}) {
  const { t } = useTranslation();
  const known = of.key !== null;
  const classes = ["floor-side"];
  if (!known) classes.push("waits");
  if (entry?.won === true) classes.push("won");
  if (entry?.won === false) classes.push("lost");

  function onKeyDown(event: KeyboardEvent) {
    if (event.key !== "Enter") return;
    event.preventDefault();
    entry?.onEnter();
  }

  return (
    <div className={classes.join(" ")}>
      <span className="floor-side-seed">{of.seed}</span>
      <span className="floor-side-name" title={label}>
        {label}
      </span>
      {entry !== null &&
        (entry.out ? (
          <span className="floor-side-out">{t("floor.bracket.absent")}</span>
        ) : (
          <input
            type="number"
            inputMode="numeric"
            min={0}
            max={999}
            data-part={side}
            aria-label={t("floor.bracket.scoreOf", { bout, name: label })}
            value={entry.score}
            onChange={(event) => entry.onScore(event.target.value)}
            onKeyDown={onKeyDown}
          />
        ))}
      {entry !== null && (
        <span className="floor-side-arrow" data-part={`arrow-${side}`}>
          <RowAction
            icon={IconChevronRight}
            label={t("floor.bracket.advances", { name: label })}
            tabIndex={-1}
            pressed={entry.won === true}
            // a click by the keyboard counts no presses of the mouse
            onClick={(event) => entry.onAdvance(event.detail === 0)}
            onKeyDown={(event) => {
              if (event.key !== "ArrowDown" && event.key !== "ArrowUp") return;
              event.preventDefault();
              entry.onOther();
            }}
          />
        </span>
      )}
    </div>
  );
}
