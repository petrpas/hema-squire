import { IconArrowBackUp, IconUserX } from "@tabler/icons-react";
import { useTranslation } from "react-i18next";

import RowAction from "../RowAction";

/** The end of a row: the withdrawal where somebody has arrived to be
 *  withdrawn, the undo in its place once withdrawn, and neither once the
 *  discipline is closed (spec floor-checkin, Withdrawal is per entry). */
export function WithdrawAction({
  withdrawn,
  arrived,
  closed,
  onWithdraw,
}: {
  withdrawn: boolean;
  arrived: boolean;
  closed: boolean;
  onWithdraw: (out: boolean) => void;
}) {
  const { t } = useTranslation();
  if (closed) return null;
  if (withdrawn) {
    return (
      <RowAction
        icon={IconArrowBackUp}
        label={t("floor.checkin.undoWithdraw")}
        onClick={() => onWithdraw(false)}
      />
    );
  }
  if (!arrived) return null;
  return (
    <RowAction
      icon={IconUserX}
      label={t("floor.checkin.withdraw")}
      onClick={() => onWithdraw(true)}
    />
  );
}
