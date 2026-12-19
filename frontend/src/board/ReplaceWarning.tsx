import { useTranslation } from "react-i18next";

import type { Replacing } from "./boardApi";

/** What loading over a discipline's source costs: its hand order, and on a
 *  published discipline the public standing at once (spec board-sources, A new
 *  source drops the hand order and keeps the person corrections). */
export default function ReplaceWarning({ replacing }: { replacing: Replacing }) {
  const { t } = useTranslation();
  return (
    <div className="board-warning">
      <p>{t("board.replace.drops", { count: replacing.order_rules })}</p>
      <p>{t("board.replace.keeps")}</p>
      {replacing.published && <p>{t("board.replace.public")}</p>}
    </div>
  );
}
