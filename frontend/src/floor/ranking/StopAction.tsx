import { IconArrowBackUp, IconUserX } from "@tabler/icons-react";
import { useTranslation } from "react-i18next";

import RowAction from "../RowAction";

/** Marks one entrant "Nepokračuje", or takes the mark back (spec floor-pools,
 *  An entrant may be marked as not continuing). */
export function StopAction({
  stopped,
  onStop,
}: {
  stopped: boolean;
  onStop: (stop: boolean) => void;
}) {
  const { t } = useTranslation();
  return (
    <RowAction
      icon={stopped ? IconArrowBackUp : IconUserX}
      label={t(stopped ? "floor.ranking.resume" : "floor.ranking.stop")}
      onClick={() => onStop(!stopped)}
    />
  );
}
