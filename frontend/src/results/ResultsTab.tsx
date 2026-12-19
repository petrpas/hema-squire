import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { isRejectedCredential } from "../api";
import { boardApi, type ResultEntry, type Results } from "../board/boardApi";
import NationalityCell from "../entrants/NationalityCell";
import { HrIdCell } from "../entrants/rosterCells";
import NotFound from "../NotFound";
import { results as resultsPath } from "../routes";
import { useCredential } from "../session";
import { useTabBand } from "../useTabBand";

/** The detail page's Výsledky tab: each published discipline at its own
 *  address, in the tournament's order, its standing with places, names,
 *  clubs and flags (spec board-publication). Shared places print the same
 *  number; nothing about registrations or payments is drawn. */
export default function ResultsTab({
  slug,
  discipline,
}: {
  slug: string;
  /** The discipline the address names; where it names none, the first. */
  discipline: string | undefined;
}) {
  const { t } = useTranslation();
  const [results, setResults] = useState<Results | null>(null);
  const [failed, setFailed] = useState(false);
  const credential = useCredential();

  useEffect(() => {
    boardApi.results(slug).then(setResults, (err) => {
      if (!isRejectedCredential(err)) setFailed(true);
    });
  }, [slug, credential]);

  const shown =
    discipline === undefined
      ? results?.disciplines[0]
      : results?.disciplines.find((candidate) => candidate.slug === discipline);
  const band = useTabBand(shown === undefined ? "" : resultsPath(slug, shown.slug));

  if (failed) return <NotFound />;
  if (results === null) return <p>{t("common.loading")}</p>;
  // an address naming a standing that is not published names no screen (spec routing)
  if (shown === undefined) return <NotFound />;

  return (
    <section className="entrants results">
      <nav className="stage-control stage-control-band stage-control-pill entrants-band" ref={band}>
        {results.disciplines.map((candidate) => (
          <Link
            key={candidate.slug}
            to={resultsPath(slug, candidate.slug)}
            className={candidate === shown ? "active" : ""}
            aria-current={candidate === shown ? "page" : undefined}
          >
            {candidate.name}
          </Link>
        ))}
      </nav>
      <div className="sheet-scroll entrants-scroll">
        <table className="sheet-table entrants-table results-table">
          <colgroup>
            <col className="col-w-gutter" />
            <col />
            <col className="col-w-nat" />
            <col className="col-w-club" />
            {!shown.team && <col className="col-w-hr" />}
          </colgroup>
          <thead>
            <tr>
              <th className="col-gutter">{t("results.place")}</th>
              <th>{shown.team ? t("entrants.team") : t("export.column.name")}</th>
              <th className="col-nat">{t("export.column.nat")}</th>
              <th>{t("export.column.club")}</th>
              {!shown.team && <th className="col-number col-hr">{t("entrants.column.hrShort")}</th>}
            </tr>
          </thead>
          <tbody>
            {shown.standing.map((entry) => (
              <ResultLine key={entry.name} entry={entry} team={shown.team} />
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function ResultLine({ entry, team }: { entry: ResultEntry; team: boolean }) {
  return (
    <>
      <tr>
        <td className="col-gutter results-place">{entry.place}</td>
        <td>{entry.name}</td>
        <NationalityCell nationality={entry.nationality} country={entry.country} />
        <td className="col-club">{entry.club}</td>
        {!team && <HrIdCell hrId={entry.hr_id} />}
      </tr>
      {team &&
        (entry.members ?? []).map((member) => (
          <tr key={`${entry.name}-${member.name}`} className="results-member">
            <td className="col-gutter" />
            <td className="muted">{member.name}</td>
            <NationalityCell nationality={member.nationality} country={member.country} />
            <td className="col-club muted">{member.club}</td>
          </tr>
        ))}
    </>
  );
}
