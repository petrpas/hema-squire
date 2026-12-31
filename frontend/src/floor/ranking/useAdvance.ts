import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { poolsApi } from "../floorApi";
import { refusalText } from "../pools/refusal";
import type { ViewProps } from "../pools/viewProps";
import { errorSentence, fieldErrors } from "../setup/shared";

/** How many advance in one of the disciplines these pools seed. */
export interface Count {
  discipline: number;
  name: string;
  advance: number;
  /** The most that can: those who continue, up to what a bracket holds. */
  most: number;
  /** Everyone, those who do not continue included. */
  total: number;
}

/** What was typed over a count. */
interface Typed {
  text: string;
  /** What was saved and the pools read since do not say yet. */
  saved: number | null;
  refusal: string | null;
}

export interface Advance {
  /** The discipline's own first, then those that take its pools over. */
  counts: Count[];
  typed: (count: Count) => Typed | undefined;
  edit: (count: Count, text: string) => void;
  save: (count: Count) => Promise<boolean>;
  /** Every number typed is saved; false where one was refused. What prints or
   *  closes waits for it (design choose-how-many-advance D6). */
  settle: () => Promise<boolean>;
}

function countsOf({ discipline, disciplineName, view }: ViewProps): Count[] {
  // the whole discipline, whoever of it the ranking lists already
  const total =
    view.teams === undefined
      ? (view.standings?.ranking ?? []).length + (view.waiting?.fencers ?? []).length
      : view.teams.length + (view.waiting?.teams ?? []).length;
  const advance = view.advance ?? total;
  const own = { discipline, name: disciplineName, advance, most: view.most ?? total, total };
  return [
    own,
    ...(view.taken_by ?? []).map(({ discipline_id, ...taken }) => ({
      discipline: discipline_id,
      ...taken,
    })),
  ];
}

/** The counts as they are typed on `ranking`. They stand above the refreshed
 *  view, so a refresh does not touch them (spec floor-pools, How many advance
 *  can be changed until the pools are closed). */
export function useAdvance(props: ViewProps): Advance {
  const { slug, view, onChanged } = props;
  const { t } = useTranslation();
  const [typed, setTyped] = useState<Record<number, Typed>>({});
  const latest = useRef(typed);
  useLayoutEffect(() => {
    latest.current = typed;
  });
  const running = useRef(new Map<number, { text: string; done: Promise<boolean> }>());

  // the pools were read again and say what was saved
  useEffect(() => {
    void view;
    setTyped((all) =>
      Object.fromEntries(
        Object.entries(all)
          .filter(([, { text, saved }]) => saved === null || text !== String(saved))
          .map(([id, one]) => [id, { ...one, saved: null }]),
      ),
    );
  }, [view]);

  function put(id: number, next: Typed | null) {
    setTyped((all) => {
      const { [id]: _, ...rest } = all;
      return next === null ? rest : { ...rest, [id]: next };
    });
  }

  async function send(id: number, text: string): Promise<boolean> {
    try {
      await poolsApi.setAdvance(slug, id, Number(text));
      setTyped((all) => {
        const now = all[id];
        return { ...all, [id]: { text: now?.text ?? text, saved: Number(text), refusal: null } };
      });
      return true;
    } catch (error) {
      const fields = fieldErrors(error);
      const refusal = (fields && errorSentence(t, fields, "advance")) ?? refusalText(t, error);
      setTyped((all) => {
        const now = all[id];
        // typed on meanwhile: what was refused is not there any more
        return now?.text === text ? { ...all, [id]: { ...now, refusal } } : all;
      });
      return false;
    } finally {
      onChanged();
    }
  }

  async function save(count: Count): Promise<boolean> {
    const id = count.discipline;
    const one = latest.current[id];
    const before = running.current.get(id);
    if (one === undefined) return before?.done ?? true;
    if (before?.text === one.text) return before.done;
    if (before === undefined) {
      // left empty or as it was: the format stays as it is
      const held = one.saved ?? count.advance;
      if (one.text.trim() === "" || Number(one.text) === held) {
        put(id, one.saved === null ? null : { ...one, text: String(held), refusal: null });
        return true;
      }
    }
    const { text } = one;
    const done = (before?.done ?? Promise.resolve(true)).then(() => send(id, text));
    const mine = { text, done };
    running.current.set(id, mine);
    const stored = await done;
    if (running.current.get(id) === mine) running.current.delete(id);
    return stored;
  }

  const counts = countsOf(props);
  return {
    counts,
    typed: (count) => typed[count.discipline],
    edit: (count, text) =>
      put(count.discipline, {
        text,
        saved: typed[count.discipline]?.saved ?? null,
        refusal: null,
      }),
    save,
    settle: async () => (await Promise.all(counts.map(save))).every(Boolean),
  };
}
