import { useTranslation } from "react-i18next";

import type { SheetReading } from "../floorApi";
import type { Progress } from "../pools/progress";
import { useNarrow } from "../useNarrow";

export interface PoolEntry {
  number: number;
  /** Named where a schedule is planned. */
  piste: string | null;
  progress: Progress;
  unsaved: boolean;
  /** What became of the photo of its sheet, where one was sent. */
  reading: SheetReading["state"] | undefined;
}

const READING = { reading: "beingRead", ready: "toCheck", failed: "notRead" } as const;

/** The discipline's pools, each with how far it is; below the canonical
 *  breakpoint a select (design split-pool-results D8). */
export function PoolList({
  entries,
  open,
  onOpen,
}: {
  entries: PoolEntry[];
  open: number;
  onOpen: (number: number) => void;
}) {
  const { t } = useTranslation();
  const narrow = useNarrow();

  const facts = ({ piste, progress, unsaved, reading }: PoolEntry) =>
    [
      piste === null ? null : t("floor.pools.piste", { name: piste }),
      t("floor.poolResults.progress", { done: progress.done, total: progress.total }),
      progress.complete ? t("floor.poolResults.complete") : null,
      reading === undefined ? null : t(`floor.poolResults.${READING[reading]}`),
      unsaved ? t("floor.poolResults.unsaved") : null,
    ]
      .filter((fact) => fact !== null)
      .join(" · ");

  if (narrow) {
    return (
      <select
        className="floor-entry-select"
        aria-label={t("floor.poolResults.pools")}
        value={open}
        onChange={(event) => onOpen(Number(event.target.value))}
      >
        {entries.map((entry) => (
          <option key={entry.number} value={entry.number}>
            {`${t("floor.pools.pool", { number: entry.number })} · ${facts(entry)}`}
          </option>
        ))}
      </select>
    );
  }
  return (
    <nav className="floor-entry-list" aria-label={t("floor.poolResults.pools")}>
      {entries.map((entry) => (
        <button
          key={entry.number}
          type="button"
          className={entry.number === open ? "active" : ""}
          aria-current={entry.number === open}
          onClick={() => onOpen(entry.number)}
        >
          <span>{t("floor.pools.pool", { number: entry.number })}</span>
          <span className="muted">{facts(entry)}</span>
        </button>
      ))}
    </nav>
  );
}
