import { IconChevronDown, IconChevronRight } from "@tabler/icons-react";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { isRejectedCredential } from "../api";
import { boardApi, type ResultEntry, type Results } from "../board/boardApi";
import NationalityCell from "../entrants/NationalityCell";
import { HrIdCell, SharedNationality, shared } from "../entrants/rosterCells";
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
        <table className="sheet-table entrants-table">
          <colgroup>
            <col className="col-w-gutter" />
            <col />
            <col className="col-w-nat" />
            <col className="col-w-club" />
            {!shown.team && <col className="col-w-hr" />}
          </colgroup>
          <thead>
            <tr>
              <th className="col-gutter" aria-label={t("results.place")} />
              <th className={shown.team ? "col-team" : undefined}>
                {shown.team ? t("entrants.team") : t("export.column.name")}
              </th>
              <th className="col-nat">{t("export.column.nat")}</th>
              <th>{t("export.column.club")}</th>
              {!shown.team && <th className="col-number col-hr">{t("entrants.column.hrShort")}</th>}
            </tr>
          </thead>
          {shown.team ? (
            shown.standing.map((entry) => <TeamResultLines key={entry.name} entry={entry} />)
          ) : (
            <tbody>
              {shown.standing.map((entry) => (
                <ResultLine key={entry.name} entry={entry} />
              ))}
            </tbody>
          )}
        </table>
      </div>
    </section>
  );
}

/** The places whose place and name are drawn strong, as the printout prints
 *  them (spec board-publication): 1 to 4, so two sharing fourth are both. */
const TOP_PLACES = 4;

const onTop = (entry: ResultEntry) => entry.place <= TOP_PLACES;

function ResultLine({ entry }: { entry: ResultEntry }) {
  const top = onTop(entry);
  return (
    <tr>
      <td className="col-gutter">{top ? <strong>{entry.place}</strong> : entry.place}</td>
      <td>{top ? <strong>{entry.name}</strong> : entry.name}</td>
      <NationalityCell nationality={entry.nationality} country={entry.country} />
      <td className="col-club">{entry.club}</td>
      <HrIdCell hrId={entry.hr_id} />
    </tr>
  );
}

/** A team's place drawn as the entrants roster draws a team: its name,
 *  folded, opening onto the members beneath it, the hairline between teams
 *  and never between a team and its own members. The team's row states the
 *  nationality and club every member shares; each member's row states its
 *  own (spec public-entrants). */
function TeamResultLines({ entry }: { entry: ResultEntry }) {
  const [open, setOpen] = useState(false);
  const members = entry.members ?? [];
  const composed = members.length > 0;
  const Chevron = open ? IconChevronDown : IconChevronRight;
  const teamClub = shared(members.map((member) => member.club));
  return (
    <tbody className="entrant-team-block">
      <tr>
        <td className="col-gutter">
          {onTop(entry) ? <strong>{entry.place}</strong> : entry.place}
        </td>
        <td className="col-team">
          {composed ? (
            <button
              type="button"
              className="entrant-team-toggle"
              aria-expanded={open}
              onClick={() => setOpen((was) => !was)}
            >
              <Chevron size={12} stroke={1.5} aria-hidden />
              <strong className="entrant-team">{entry.name}</strong>
            </button>
          ) : (
            <strong className="entrant-team">{entry.name}</strong>
          )}
        </td>
        <SharedNationality members={members} />
        <td className="col-club">{teamClub}</td>
      </tr>
      {open &&
        members.map((member, index) => (
          // biome-ignore lint/suspicious/noArrayIndexKey: a read-only standing rebuilt from props; position is the only identity a member has
          <tr key={index}>
            <td className="col-gutter" />
            <td className="entrant-member">{member.name}</td>
            <NationalityCell nationality={member.nationality} country={member.country} />
            <td className="col-club">{member.club}</td>
          </tr>
        ))}
    </tbody>
  );
}
