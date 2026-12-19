import { type FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";

import { boardApi, type DisciplineBoard } from "./boardApi";
import { refusalText } from "./refusal";

/** Adding a fencer, or a team, by hand: the row starts unplaced and is
 *  picked into the standing like any other (spec board-standing). */
export default function AddFencerCard({
  slug,
  discipline,
  onChanged,
}: {
  slug: string;
  discipline: DisciplineBoard;
  onChanged: () => void;
}) {
  const { t } = useTranslation();
  const [name, setName] = useState("");
  const [club, setClub] = useState("");
  const [nationality, setNationality] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await boardApi.order(slug, discipline.slug, {
        op: "add",
        name,
        club: club.trim() || null,
        nationality: nationality.trim() || null,
      });
      setName("");
      setClub("");
      setNationality("");
      onChanged();
    } catch (failure) {
      setError(refusalText(t, failure));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="rail-card board-add" onSubmit={(event) => void submit(event)}>
      <h2>{discipline.team ? t("board.add.titleTeam") : t("board.add.title")}</h2>
      <label>
        {t("board.add.name")}
        <input value={name} maxLength={200} onChange={(event) => setName(event.target.value)} />
      </label>
      <label>
        {t("board.add.club")}
        <input value={club} maxLength={200} onChange={(event) => setClub(event.target.value)} />
      </label>
      <label>
        {t("board.add.nationality")}
        <input
          value={nationality}
          maxLength={100}
          onChange={(event) => setNationality(event.target.value)}
        />
      </label>
      <button type="submit" className="secondary param-save" disabled={busy || !name.trim()}>
        {t("board.add.submit")}
      </button>
      {error && <p className="field-error">{error}</p>}
    </form>
  );
}
