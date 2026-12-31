import { useCallback, useEffect, useRef, useState } from "react";

/** Every fifteen seconds while the tab is open (spec floor-today, Přehled
 *  refreshes quietly). The data is swapped in place: nothing animates, and
 *  fields kept in the caller's own state are left alone. A failed refresh
 *  keeps the last data and reports when it was last fresh. */
export const POLL_MS = 15_000;

export function usePolled<T>(
  fetch: () => Promise<T>,
  /** What is shown: a change reads at once instead of at the next tick. */
  key: unknown = null,
): {
  data: T | null;
  failed: boolean;
  freshAt: Date | null;
  reload: () => void;
  /** Show what a save answered. A refresh asked for before it is older and is
   *  not shown any more; an answer about something else is not shown either. */
  replace: (next: T, about: unknown) => void;
} {
  const [data, setData] = useState<T | null>(null);
  const [failed, setFailed] = useState(false);
  const [freshAt, setFreshAt] = useState<Date | null>(null);
  const fetchRef = useRef(fetch);
  fetchRef.current = fetch;
  const keyRef = useRef(key);
  keyRef.current = key;
  // reads in the order they were asked for, and the last one shown
  const asked = useRef(0);
  const shown = useRef(0);

  const reload = useCallback(() => {
    asked.current += 1;
    const mine = asked.current;
    fetchRef.current().then(
      (next) => {
        if (mine < shown.current) return;
        shown.current = mine;
        setData(next);
        setFailed(false);
        setFreshAt(new Date());
      },
      () => setFailed(true),
    );
  }, []);

  const replace = useCallback((next: T, about: unknown) => {
    if (about !== keyRef.current) return;
    asked.current += 1;
    shown.current = asked.current;
    setData(next);
    setFreshAt(new Date());
  }, []);

  useEffect(() => {
    void key;
    // what was asked about the former key is not shown under this one
    shown.current = asked.current + 1;
    setData(null);
    reload();
    const timer = window.setInterval(reload, POLL_MS);
    return () => window.clearInterval(timer);
  }, [reload, key]);

  return { data, failed, freshAt, reload, replace };
}
