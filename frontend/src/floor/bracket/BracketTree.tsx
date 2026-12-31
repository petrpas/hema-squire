import { type CSSProperties, useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";

import type { BracketMatch, BracketShape } from "../floorApi";
import { roundName, sideName } from "./labels";
import { MatchCard } from "./MatchCard";
import { inOrder } from "./order";
import type { Entry, Target } from "./useEntry";

/** Put the hands where the entry goes on, unless they have left the bout it
 *  goes on from meanwhile. */
function follow(tree: HTMLElement, target: Target) {
  const cardOf = (at: { round: number; position: number }) =>
    tree.querySelector<HTMLElement>(`[data-match="${at.round}:${at.position}"]`);
  const { activeElement } = document;
  if (
    target.from !== undefined &&
    activeElement !== null &&
    activeElement !== document.body &&
    !cardOf(target.from)?.contains(activeElement)
  ) {
    return;
  }
  const card = cardOf(target);
  if (card === null) return;
  const part = card.querySelector<HTMLElement>(`[data-part="${target.part}"]`);
  const found = part?.querySelector<HTMLElement>("button") ?? part ?? card;
  card.scrollIntoView?.({ block: "nearest", inline: "nearest" });
  found.focus({ preventScroll: true });
  if (found instanceof HTMLInputElement) found.select();
}

/** The whole bracket: a column for each round, every bout between the two that
 *  feed it, the same in a proposal, while it runs and once it is closed (spec
 *  floor-bracket, The bracket is drawn as a tree).
 *
 *  A bout's place is the grid's. In the document they stand in the order they
 *  are typed in, so Tab follows it (design rework-floor-bracket-screen D7). */
export function BracketTree({
  shape,
  name,
  placeOf,
  targetOf,
  entry,
}: {
  shape: BracketShape;
  name: (key: string) => string;
  placeOf: (match: BracketMatch) => string | null;
  targetOf: (match: BracketMatch) => number | null;
  entry: Entry | null;
}) {
  const { t } = useTranslation();
  const tree = useRef<HTMLDivElement>(null);
  const { size } = shape;
  const rounds = Math.log2(size);
  const target = entry?.target ?? null;

  useEffect(() => {
    if (tree.current !== null && target !== null) follow(tree.current, target);
  }, [target]);

  const drawn = new Set(shape.matches.map((m) => `${m.round}:${m.position}`));
  const third = shape.matches.find((match) => match.third);
  const card = (match: BracketMatch) => (
    <MatchCard
      match={match}
      size={size}
      place={placeOf(match)}
      target={targetOf(match)}
      a={sideName(t, size, match.a, name)}
      b={sideName(t, size, match.b, name)}
      typed={match.bout === null ? undefined : entry?.typed(match.bout)}
      notice={
        match.bout !== null && entry?.notice?.bout === match.bout.id ? entry.notice.text : null
      }
      actions={entry?.actions ?? null}
    />
  );

  return (
    <div className="floor-tree-scroll">
      <div
        ref={tree}
        className="floor-tree"
        style={{ "--rounds": rounds, "--places": size / 2 } as CSSProperties}
      >
        {Array.from({ length: rounds }, (_, round) => (
          <h3 key={roundName(t, size, round)} style={{ gridColumn: round + 1 }}>
            {roundName(t, size, round)}
          </h3>
        ))}
        {inOrder(size, shape.matches)
          .filter((match) => !match.third)
          .map((match) => {
            const span = 2 ** match.round;
            const feeders = [2 * match.position, 2 * match.position + 1];
            const classes = ["floor-tree-cell"];
            if (feeders.some((position) => drawn.has(`${match.round - 1}:${position}`))) {
              classes.push("fed");
            }
            const last = match.round === rounds - 1;
            if (last) classes.push("last");
            else classes.push(match.position % 2 === 0 ? "upper" : "lower");
            return (
              <div
                key={`${match.round}:${match.position}`}
                className={classes.join(" ")}
                style={{
                  gridColumn: match.round + 1,
                  // the first row is the rounds' names
                  gridRow: `${match.position * span + 2} / span ${span}`,
                }}
              >
                {card(match)}
                {last && third !== undefined && (
                  <div className="floor-tree-third">{card(third)}</div>
                )}
              </div>
            );
          })}
      </div>
    </div>
  );
}
