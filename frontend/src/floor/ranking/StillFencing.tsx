import { IconChevronDown, IconChevronRight } from "@tabler/icons-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import type { RankedProps } from "./RankedRows";
import { StopAction } from "./StopAction";

/** "Ještě šermují (9)": who the ranking above does not list yet, closed until
 *  the organizer opens it. An injured fencer is marked here (spec floor-pools,
 *  The ranking tab lists who has finished). */
export function StillFencing({
  waiting,
  stopped,
  name,
  onStop,
}: { waiting: readonly string[] } & Pick<RankedProps, "stopped" | "name" | "onStop">) {
  const { t, i18n } = useTranslation();
  const [open, setOpen] = useState(false);
  if (waiting.length === 0) return null;
  const Chevron = open ? IconChevronDown : IconChevronRight;
  const names = waiting
    .map((key) => ({ key, name: name(key) }))
    .sort((a, b) => a.name.localeCompare(b.name, i18n.language));
  return (
    <div className="floor-still-fencing">
      <button type="button" aria-expanded={open} onClick={() => setOpen((was) => !was)}>
        <Chevron size={12} stroke={1.5} aria-hidden />
        {t("floor.ranking.stillFencing", { count: waiting.length })}
      </button>
      {open && (
        <ul>
          {names.map((entrant) => {
            const out = stopped.includes(entrant.key);
            return (
              <li key={entrant.key}>
                <span>
                  {entrant.name}
                  {out && <span className="muted"> · {t("floor.ranking.stopped")}</span>}
                </span>
                {onStop && (
                  <StopAction stopped={out} onStop={(stop) => onStop(entrant.key, stop)} />
                )}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
