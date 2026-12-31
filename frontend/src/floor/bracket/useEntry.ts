import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import {
  type BracketBout,
  type BracketMatch,
  type BracketShape,
  type BracketView,
  bracketApi,
} from "../floorApi";
import { type DraftFields, useDrafts } from "../useDrafts";
import {
  byScore,
  type Decision,
  type Draft,
  draftOf,
  type SideName,
  scoresOf,
  wonBy,
} from "./drafts";
import { nextOpen } from "./order";
import { refusalText } from "./refusal";

/** Where the entry is to go: a field of a match, or the match itself. */
export interface Target {
  round: number;
  position: number;
  part: "a" | "b" | "arrow-a" | "note" | "card";
  /** The match it goes on from. It stays put if the hands left that one. */
  from?: BracketMatch;
}

/** What a card does. They stay the same functions, so that typing into one card
 *  redraws that one and not the whole of a bracket of 128. */
export interface EntryActions {
  edit: (bout: BracketBout, fields: DraftFields<Draft>) => void;
  /** Enter: the higher score wins. */
  enter: (match: BracketMatch) => void;
  /** The arrow at a side's row; `goOn` when the keyboard chose it. */
  advance: (match: BracketMatch, side: SideName, goOn: boolean) => void;
  remove: (match: BracketMatch) => void;
}

export interface Entry {
  typed: (bout: BracketBout) => Draft | undefined;
  /** What is said at one bout: why it was refused, or what it lacks. */
  notice: { bout: number; text: string } | null;
  /** New with each move, so that the same place can be asked for again. */
  target: Target | null;
  goTo: (target: Target) => void;
  actions: EntryActions;
}

/** Results typed into the tree (spec floor-bracket, Results are typed into the
 *  tree). */
export function useEntry({
  slug,
  discipline,
  shape,
  replace,
}: {
  slug: string;
  discipline: number;
  shape: BracketShape | null;
  /** Show the bracket a save answered, where it is still this discipline's. */
  replace: (view: BracketView, about: unknown) => void;
}): Entry {
  const { t } = useTranslation();
  const drafts = useDrafts(draftOf);
  const [notice, setNotice] = useState<Entry["notice"]>(null);
  const [target, setTarget] = useState<{ discipline: number; to: Target } | null>(null);
  const goTo = (to: Target) => setTarget({ discipline, to });
  // one save after another, so that the last answer is the latest bracket
  const queue = useRef<Promise<unknown>>(Promise.resolve());
  const busy = useRef(new Set<number>());

  // coming back to a discipline does not move the hands again
  useEffect(() => {
    void discipline;
    return () => setTarget(null);
  }, [discipline]);

  async function save(
    match: BracketMatch,
    bout: BracketBout,
    ask: () => Promise<BracketView>,
    done: (view: BracketView) => void,
  ) {
    if (busy.current.has(bout.id)) return;
    busy.current.add(bout.id);
    setNotice(null);
    const answer = queue.current.then(ask);
    queue.current = answer.catch(() => {});
    try {
      const view = await answer;
      done(view);
      replace(view, discipline);
    } catch (error) {
      const text = refusalText(t, error, shape);
      setNotice({ bout: bout.id, text });
      // the bout can be typed into and sent again at once; that goes after
      // this reading, which would otherwise show the bracket before it
      busy.current.delete(bout.id);
      const read = queue.current.then(() => bracketApi.view(slug, discipline));
      queue.current = read.catch(() => {});
      await read.then(
        (view) => {
          const now = view.bracket?.matches.find(
            (m) => m.round === match.round && m.position === match.position,
          );
          if (now?.bout) {
            const { id } = now.bout;
            // what someone else recorded takes the place of what was typed
            drafts.dropStale([now.bout]);
            // the bout may have come back under another id: say it there,
            // unless it was typed into meanwhile
            setNotice((said) => (said?.bout === bout.id ? { bout: id, text } : said));
          }
          replace(view, discipline);
        },
        () => {},
      );
    } finally {
      busy.current.delete(bout.id);
    }
  }

  function act(match: BracketMatch, bout: BracketBout, decision: Decision, goOn: boolean) {
    const at = { round: match.round, position: match.position };
    if (decision.kind === "nothing") return;
    if (decision.kind === "ask") {
      const equal = decision.what === "winner" && scoresOf(drafts.of(bout)).kind === "both";
      setNotice({
        bout: bout.id,
        text: t(`floor.bracket.asks.${equal ? "equal" : decision.what}`),
      });
      const part =
        "side" in decision ? decision.side : decision.what === "note" ? "note" : "arrow-a";
      goTo({ ...at, part });
      return;
    }
    const sent = drafts.of(bout);
    void save(
      match,
      bout,
      () => bracketApi.record(slug, discipline, bout.id, decision.result),
      (view) => {
        drafts.saved(new Map([[bout.id, sent]]));
        const next =
          goOn && view.bracket ? nextOpen(view.bracket.size, view.bracket.matches, match) : null;
        if (next !== null) {
          goTo({ round: next.round, position: next.position, part: "a", from: match });
        }
      },
    );
  }

  const now: EntryActions = {
    edit: (bout, fields) => {
      if (notice?.bout === bout.id) setNotice(null);
      drafts.edit(bout, fields);
    },
    enter: (match) => {
      const { bout } = match;
      if (bout === null) return;
      act(match, bout, byScore(bout, drafts.of(bout), drafts.isUnsaved(bout)), true);
    },
    advance: (match, side, goOn) => {
      const { bout } = match;
      if (bout === null) return;
      act(match, bout, wonBy(bout, drafts.of(bout), side, drafts.isUnsaved(bout)), goOn);
    },
    remove: (match) => {
      const { bout } = match;
      if (bout === null) return;
      void save(
        match,
        bout,
        () => bracketApi.deleteResult(slug, discipline, bout.id, bout.version),
        (view) => {
          // the bout starts anew, whatever was typed over its result
          const stored = view.bracket?.matches.find((m) => m.bout?.id === bout.id);
          if (stored?.bout) drafts.dropStale([stored.bout]);
        },
      );
    },
  };
  const latest = useRef(now);
  useLayoutEffect(() => {
    latest.current = now;
  });
  const [actions] = useState<EntryActions>(() => ({
    edit: (...given) => latest.current.edit(...given),
    enter: (...given) => latest.current.enter(...given),
    advance: (...given) => latest.current.advance(...given),
    remove: (...given) => latest.current.remove(...given),
  }));

  return {
    typed: drafts.typed,
    notice,
    target: target?.discipline === discipline ? target.to : null,
    goTo,
    actions,
  };
}
