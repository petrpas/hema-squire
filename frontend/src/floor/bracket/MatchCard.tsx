import { IconTrash, IconUserX } from "@tabler/icons-react";
import { memo, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import NoteMarker from "../../NoteMarker";
import type { BracketBout, BracketMatch } from "../floorApi";
import RowAction from "../RowAction";
import { type Draft, draftOf, type SideName, unusual, winnerOf } from "./drafts";
import { Exceptions } from "./Exceptions";
import { boutCode, boutName } from "./labels";
import { SideRow } from "./SideRow";
import type { EntryActions } from "./useEntry";

/** One bout of the tree: its number, piste and planned start, and its two
 *  sides. What is said about it and what is not every bout's stand over what is
 *  below, so that the tree keeps its shape (design rework-floor-bracket-screen
 *  D2, D3). */
export const MatchCard = memo(function MatchCard({
  match,
  size,
  place,
  target,
  a,
  b,
  typed,
  notice,
  actions,
}: {
  match: BracketMatch;
  size: number;
  /** The piste and the planned start, where a schedule is planned. */
  place: string | null;
  /** The point target of this bout, where the format states one. */
  target: number | null;
  /** Who the sides are, or the bouts they wait for. */
  a: string;
  b: string;
  /** What was typed over the stored result. */
  typed: Draft | undefined;
  /** What is said at this bout: why it was refused, or what it lacks. */
  notice: string | null;
  /** Null in a proposal, where nothing can be recorded. */
  actions: EntryActions | null;
}) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const card = useRef<HTMLElement>(null);
  const bout = actions === null ? null : match.bout;
  const full = boutName(t, size, match);
  const names = { a, b };
  const draft = bout === null ? null : (typed ?? draftOf(bout));
  const unsaved = typed?.saved === false;
  const won = bout === null ? null : winnerOf(bout);
  const odd = bout === null || draft === null ? null : unusual(bout, draft, target);
  const excepted = open || (unsaved && draft !== null && draft.out !== null);

  const sideOf = (side: SideName, held: BracketBout, shown: Draft, active: EntryActions) => ({
    score: shown[side],
    out: shown.out === side,
    won: won === null ? null : won === side,
    onScore: (value: string) => active.edit(held, side === "a" ? { a: value } : { b: value }),
    onEnter: () => active.enter(match),
    onAdvance: (keyboard: boolean) => active.advance(match, side, keyboard),
    onOther: () =>
      card.current
        ?.querySelector<HTMLElement>(`[data-part="arrow-${side === "a" ? "b" : "a"}"] button`)
        ?.focus(),
  });

  const state = bout === null ? "waiting" : won === null ? "open" : "recorded";
  return (
    <article
      ref={card}
      className={`floor-match ${state}`}
      aria-label={full}
      data-match={`${match.round}:${match.position}`}
      tabIndex={-1}
    >
      <div className="floor-match-head">
        <span className="floor-match-code">{boutCode(t, size, match)}</span>
        <span className="floor-match-place">
          {unsaved ? t("floor.poolResults.unsaved") : place}
        </span>
        {odd !== null && (
          <NoteMarker
            kind="unusual"
            text={t(`floor.bracket.unusual.${odd}`, { target })}
            tabIndex={-1}
          />
        )}
        {won !== null && bout?.note && !excepted && (
          <NoteMarker kind="note" text={bout.note} tabIndex={-1} />
        )}
        {bout !== null && (
          <span className="row-actions">
            <RowAction
              icon={IconUserX}
              label={t("floor.bracket.exceptions")}
              tabIndex={-1}
              onClick={() => setOpen((was) => !was)}
            />
            {won !== null && (
              <RowAction
                icon={IconTrash}
                label={t("floor.bracket.delete")}
                tabIndex={-1}
                onClick={() => {
                  setOpen(false);
                  actions?.remove(match);
                }}
              />
            )}
          </span>
        )}
      </div>
      {(["a", "b"] as const).map((side) => (
        <SideRow
          key={side}
          side={side}
          of={match[side]}
          label={names[side]}
          bout={full}
          entry={
            bout === null || draft === null || actions === null
              ? null
              : sideOf(side, bout, draft, actions)
          }
        />
      ))}
      {(notice !== null || excepted) && (
        <div className="floor-match-below">
          {notice !== null && (
            <p className="floor-missing" role="alert">
              {notice}
            </p>
          )}
          {excepted && bout !== null && draft !== null && actions !== null && (
            <Exceptions
              names={names}
              bout={full}
              draft={draft}
              unsaved={unsaved}
              onEdit={(fields) => actions.edit(bout, fields)}
              onSave={() => {
                setOpen(false);
                actions.enter(match);
              }}
            />
          )}
        </div>
      )}
    </article>
  );
});
