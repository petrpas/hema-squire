import { useState } from "react";
import { useTranslation } from "react-i18next";

import Modal from "../Modal";
import { boardApi, type DisciplineBoard } from "./boardApi";
import { refusalText } from "./refusal";

/** Publishing and withdrawing the discipline's standing, and dropping its hand
 *  order (spec board-publication; board-standing, The organizer orders by
 *  hand). */
export default function PublishCard({
  slug,
  discipline,
  onChanged,
}: {
  slug: string;
  discipline: DisciplineBoard;
  onChanged: () => void;
}) {
  const { t } = useTranslation();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [dropping, setDropping] = useState(false);

  async function act(work: () => Promise<unknown>) {
    setBusy(true);
    setError(null);
    try {
      await work();
      onChanged();
    } catch (failure) {
      setError(refusalText(t, failure));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <section className="rail-card">
        <h2>{t("board.publish.title", { discipline: discipline.name })}</h2>
        <p className="rail-hint">
          {discipline.published ? t("board.publish.isPublic") : t("board.publish.isPrivate")}
        </p>
        {discipline.published ? (
          <button
            type="button"
            className="btn-danger param-save"
            disabled={busy}
            onClick={() => void act(() => boardApi.withdraw(slug, discipline.slug))}
          >
            {t("board.publish.withdraw")}
          </button>
        ) : (
          <button
            type="button"
            className="btn-primary param-save"
            disabled={busy || discipline.placed.length === 0}
            onClick={() => void act(() => boardApi.publish(slug, discipline.slug))}
          >
            {t("board.publish.publish")}
          </button>
        )}
        {discipline.order_rules > 0 && (
          <button
            type="button"
            className="secondary param-save"
            disabled={busy}
            onClick={() => setDropping(true)}
          >
            {t("board.publish.dropOrder")}
          </button>
        )}
        {error && <p className="field-error">{error}</p>}
      </section>
      {dropping && (
        <Modal onClose={() => setDropping(false)}>
          <div className="modal">
            <h2>{t("board.publish.dropTitle", { discipline: discipline.name })}</h2>
            <p>{t("board.publish.dropBody", { count: discipline.order_rules })}</p>
            {discipline.published && <p>{t("board.replace.public")}</p>}
            <div className="modal-actions">
              <button type="button" className="secondary" onClick={() => setDropping(false)}>
                {t("common.cancel")}
              </button>
              <button
                type="button"
                className="btn-danger"
                disabled={busy}
                onClick={() => {
                  setDropping(false);
                  void act(() => boardApi.dropOrder(slug, discipline.slug));
                }}
              >
                {t("board.publish.dropConfirm")}
              </button>
            </div>
          </div>
        </Modal>
      )}
    </>
  );
}
