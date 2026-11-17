import { IconX } from "@tabler/icons-react";
import { type ReactNode, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import {
  Link,
  useLocation,
  useMatch,
  useNavigate,
  useOutletContext,
  useParams,
} from "react-router-dom";
import {
  ApiError,
  type Availability,
  api,
  type ItemAvailability,
  isRejectedCredential,
  type RegistrationDetail,
  type FencerTournament as TournamentDetailData,
} from "./api";
import ExternalRegistrationNotice from "./ExternalRegistrationNotice";
import EntrantsTab from "./entrants/EntrantsTab";
import { hasPublicRoster } from "./extraItems";
import type { FencerOutletContext } from "./FencerHome";
import type { HomeTab } from "./FencerShell";
import { publicFloorApi } from "./floor/floorApi";
import { Itinerary } from "./floor/public/Itinerary";
import { PublicProgram } from "./floor/public/PublicProgram";
import { PublicResults } from "./floor/public/PublicResults";
import i18n from "./i18n";
import EventWording, { wordingI18n } from "./i18n/EventWording";
import ManageLinkDead from "./ManageLinkDead";
import { ManageKeyContext, useManageKey } from "./manageKey";
import { formatMoney, formatMoneyWithEur } from "./money";
import NotFound from "./NotFound";
import OpeningNotice from "./OpeningNotice";
import { amendmentOpen, registrationStatus } from "./openingMoment";
import PaidStamp from "./PaidStamp";
import PaymentPanel from "./PaymentPanel";
import ResultsTab from "./results/ResultsTab";
import {
  consolePath,
  detail as detailPath,
  entrants,
  home,
  manage,
  results as resultsPath,
} from "./routes";
import TeamsTab from "./TeamsTab";
import {
  DisciplinesInfo,
  DiscountList,
  InfoHeader,
  OtherActionsInfo,
  RegistrationForm,
} from "./TournamentFace";
import { useOpeningMoment } from "./useOpeningMoment";
import { useTabBand } from "./useTabBand";

export function RegistrationStateTag({
  registration,
  detail,
}: {
  registration: RegistrationDetail;
  detail: TournamentDetailData;
}) {
  const { t } = useTranslation();
  // A reservation holding no seat and no team is waiting in the queue, which
  // is what the fencer's list of tournaments calls it too. It has to be
  // settled first: on a payments-off tournament it would otherwise read as
  // confirmed while holding a place nowhere.
  const queued =
    registration.state === "reserved" &&
    registration.entries.every((e) => e.is_substitute) &&
    registration.teams.every((team) => team.waitlisted);
  // A reservation on a payments-off tournament is not awaiting anything: no
  // money was asked for and no window is running, so it does not read as
  // reserved. Nor does it read as paid — the organizer takes the money and
  // says so by ticking it, which reaches this page as `paid`; until then it
  // reads as registered, a claim about the place and none about money
  // (spec: fencer-home).
  const state = queued
    ? "substitute"
    : registration.state === "reserved" && !detail.feature_payments
      ? "registered"
      : registration.state;
  const label = t(`registration.state.${state}`);
  // the stamp's id only fixes its tilt, and a registration on an
  // organizer-kept tournament carries no symbol to fix it by — its own
  // registration moment does just as well, and is as stable
  if (state === "paid")
    return <PaidStamp id={registration.vs ?? registration.registered_at} label={label} />;
  if (state === "reserved") return <span className="tag tag-form-yellow">{label}</span>;
  return <span className="state-text">{label}</span>;
}

/** What a registration holds and what it owes — shared by the read-only summary
 *  and the owner's panel, so the two can never disagree. */
/** One line of a registration: what it is, and what it costs, the amount
 *  sitting in the shared right-hand column. */
function AmountLine({
  label,
  amount,
  className,
  children,
}: {
  label: ReactNode;
  amount?: ReactNode;
  className?: string;
  children?: ReactNode;
}) {
  return (
    <div className={className ? `amount-line ${className}` : "amount-line"}>
      <span className="amount-label">{label}</span>
      <span className="amount-value">{amount}</span>
      {children && <div className="amount-detail">{children}</div>}
    </div>
  );
}

function RegistrationLines({
  registration,
  detail,
}: {
  registration: RegistrationDetail;
  detail: TournamentDetailData;
}) {
  const { t } = useTranslation();
  const active = registration.entries.filter((e) => !e.is_substitute);
  const substitutes = registration.entries.filter((e) => e.is_substitute);
  // discipline entries are identified by slug, but a fencer never reads a
  // slug (design discipline-identity D6) — the name is what tells them which
  // one they entered
  const discipline = new Map(detail.disciplines.map((d) => [d.slug, d]));
  const item = new Map(detail.extra_items.map((x) => [x.id, x]));

  /** A discipline's own fee, stated as the tournament lists it — the
   *  registration's total below is the server's, discounts and all. */
  function disciplineFee(slug: string) {
    const d = discipline.get(slug);
    if (!d || d.fee === null) return null;
    return formatMoneyWithEur(d.fee, d.fee_eur, detail);
  }

  return (
    <div className="registration-lines">
      {active.map((e) => (
        <AmountLine
          key={e.slug}
          label={discipline.get(e.slug)?.name ?? e.slug}
          amount={disciplineFee(e.slug)}
        />
      ))}
      {/* A queued placement carries no amount: the queue holds no money, and a
          fee beside it would not be in the total below — on a registration that
          holds a seat as well as a queue place, the lines would not sum. */}
      {substitutes.map((e) => (
        <AmountLine
          key={e.slug}
          className="muted"
          label={`${discipline.get(e.slug)?.name ?? e.slug} — ${t("registration.queuePosition", {
            position: e.queue_position,
          })}`}
        />
      ))}
      {/* the participation condition, and what it waits for where unmet */}
      {registration.entries.some((e) => e.conditional) && (
        <p className="rail-hint">
          {t("registration.condition", {
            disciplines: registration.entries
              .filter((e) => e.conditional)
              .map((e) => discipline.get(e.slug)?.name ?? e.slug)
              .join(", "),
          })}
          {registration.condition_waits_for.length > 0 &&
            ` ${t("registration.conditionWaits", {
              disciplines: registration.condition_waits_for
                .map((slug) => discipline.get(slug)?.name ?? slug)
                .join(", "),
            })}`}
        </p>
      )}
      {registration.teams.map((team) => (
        <AmountLine
          key={`team-${team.id}`}
          className={team.waitlisted ? "muted" : undefined}
          // the discipline names the entry, the team names the entrant
          label={`${discipline.get(team.slug)?.name ?? team.slug}: ${team.name}${
            team.waitlisted ? ` (${t("registration.teamWaitlisted")})` : ""
          }`}
          amount={team.waitlisted ? undefined : formatMoneyWithEur(team.fee, team.fee_eur, detail)}
        >
          {team.members.length > 0 && (
            <ul className="detail-list">
              {team.members.map((member, index) => (
                // biome-ignore lint/suspicious/noArrayIndexKey: a read-only list rebuilt from props; position is the only identity these rows have
                <li key={index} className="muted">
                  {member.name}
                  {member.club && ` · ${member.club}`}
                </li>
              ))}
            </ul>
          )}
        </AmountLine>
      ))}
      {registration.extras.map((extra) => {
        const priced = item.get(extra.extra_item_id);
        return (
          <AmountLine
            key={extra.extra_item_id}
            label={`${extra.name} × ${extra.qty}${
              extra.option_value ? ` (${extra.option_label}: ${extra.option_value})` : ""
            }`}
            amount={
              priced
                ? formatMoneyWithEur(
                    priced.price * extra.qty,
                    priced.price_eur === null ? null : priced.price_eur * extra.qty,
                    detail,
                  )
                : null
            }
          />
        );
      })}
      {/* what the discounts took off, between the priced lines and the total
          they explain: every line above is a list price, so an applied
          discount is the only thing that makes the two agree. A configured
          discount the selection did not activate is not a line — it deducted
          nothing and belongs to the tournament's information screen, not to
          this statement of what was charged. */}
      {[
        ...registration.discounts,
        ...(registration.applied_code ? [registration.applied_code] : []),
      ]
        .filter((d) => d.applied)
        .map((d, index) => (
          <AmountLine
            // biome-ignore lint/suspicious/noArrayIndexKey: a read-only list rebuilt from props; position is the only identity these rows have
            key={`discount-${index}`}
            label={d.name}
            amount={
              d.deducted === null
                ? undefined
                : t("discounts.amountValue", {
                    amount: formatMoneyWithEur(
                      d.deducted,
                      d.deducted_eur === null ? null : d.deducted_eur,
                      detail,
                    ),
                  })
            }
          />
        ))}
      <AmountLine
        className="amount-total"
        label={t("form.totalLabel")}
        amount={formatMoneyWithEur(registration.total_amount, registration.total_eur, detail)}
      />
      {/* what the tournament costs is information the fencer needs; what is
          outstanding is a demand, and a payments-off tournament makes none
          (spec: fencer-home) */}
      {detail.feature_payments && Number(registration.outstanding_amount) !== 0 && (
        <AmountLine
          className="muted"
          label={t("registration.outstandingLabel")}
          amount={formatMoney(registration.outstanding_amount, registration.outstanding_currency)}
        />
      )}
    </div>
  );
}

function RegistrationSummary({
  registration,
  detail,
}: {
  registration: RegistrationDetail;
  detail: TournamentDetailData;
}) {
  const { t } = useTranslation();
  return (
    <section className="rail-card">
      <div className="rail-card-heading">
        <h2>{t("registration.title")}</h2>
        <RegistrationStateTag registration={registration} detail={detail} />
      </div>
      <RegistrationLines registration={registration} detail={detail} />
    </section>
  );
}

function RegistrationPanel({
  slug,
  detail,
  registration,
  canAmend,
  onAmend,
  onCancelled,
}: {
  slug: string;
  detail: TournamentDetailData;
  registration: RegistrationDetail;
  canAmend: boolean;
  onAmend: () => void;
  onCancelled: () => void;
}) {
  const { t } = useTranslation();
  // which destructive action is awaiting its confirmation, if any — the two
  // share one slot, so neither can be confirmed behind the other
  const [confirming, setConfirming] = useState<"amend" | "cancel" | null>(null);
  const [busy, setBusy] = useState(false);
  const manageKey = useManageKey();

  async function cancel() {
    setBusy(true);
    try {
      await api.cancelRegistration(slug, manageKey);
      onCancelled();
    } finally {
      setBusy(false);
      setConfirming(null);
    }
  }

  return (
    <section className="rail-card">
      <div className="rail-card-heading">
        <h2>{t("registration.title")}</h2>
        <RegistrationStateTag registration={registration} detail={detail} />
      </div>

      <RegistrationLines registration={registration} detail={detail} />

      {/* nothing is being asked for while payments are off: no account to
          quote, no variable symbol in use and no expiry to state, and a
          partial set would tell the fencer to do something the tournament is
          not asking of them (spec: fencer-home) */}
      {registration.state === "reserved" && detail.feature_payments && <PaymentPanel slug={slug} />}

      {/* amend and cancel both rewrite something the fencer already holds, so
          both are destructive controls behind a confirmation, standing as one
          centered pair (spec design-system: "Destructive actions") */}
      {confirming !== null ? (
        <div className="rail-card dashed">
          <p>
            {/* a paid cancellation says neither that the fee is refundable nor
                that it is not: refunds are settled with the organizer outside
                the system, and `refundable_until` is no longer settable, so
                asserting either way would be a promise (design Risks) */}
            {confirming === "amend"
              ? t("registration.amendConfirm")
              : registration.state === "paid"
                ? t("cancel.paidConfirm")
                : t("cancel.confirm")}
          </p>
          <div className="modal-actions">
            <button type="button" className="secondary" onClick={() => setConfirming(null)}>
              {t("common.cancel")}
            </button>
            <button
              type="button"
              className="btn-danger"
              disabled={busy}
              onClick={() => {
                if (confirming === "amend") {
                  setConfirming(null);
                  onAmend();
                } else {
                  void cancel();
                }
              }}
            >
              {confirming === "amend"
                ? t("registration.amendConfirmButton")
                : t("cancel.confirmButton")}
            </button>
          </div>
        </div>
      ) : (
        (canAmend || registration.state !== "cancelled") && (
          <div className="action-pair">
            {canAmend && (
              <button type="button" className="btn-danger" onClick={() => setConfirming("amend")}>
                {t("registration.amend")}
              </button>
            )}
            {registration.state !== "cancelled" && (
              <button type="button" className="btn-danger" onClick={() => setConfirming("cancel")}>
                {t("cancel.button")}
              </button>
            )}
          </div>
        )
      )}
    </section>
  );
}

/** The detail page's own tabs; Entrants and Výsledky have addresses of their own. */
type DetailTab = "tournament" | "registration" | "teams" | "program";

export default function TournamentDetail() {
  const [detail, setDetail] = useState<TournamentDetailData | null>(null);
  const isEvent = detail?.is_event ?? false;
  // an event's band holds only its program's rosters, so it is offered once
  // there is a publicly listed program, even before anyone has taken a place (spec
  // discipline-less-events)
  const entrantsTabOffered = !isEvent || (detail?.extra_items ?? []).some(hasPublicRoster);
  const { t } = useTranslation(undefined, { i18n: wordingI18n(isEvent) });
  const navigate = useNavigate();
  const location = useLocation();
  const { slug = "", discipline, event } = useParams();
  // The Entrants tab is the one tab with an address of its own, so a roster
  // can be linked to (spec fencer-home): the route, not local state, says
  // whether it is selected
  const onEntrants = useMatch("/t/:slug/entrants/*") !== null;
  // Výsledky has addresses of its own as Entrants does (spec fencer-home)
  const onResults = useMatch("/t/:slug/results/*") !== null;
  // A guest's manage link: the registration its key names, managed through
  // the key and not through any account (spec `guest-registration`). The key
  // is read from the fragment, which no request line carries.
  const managing = useMatch("/t/:slug/manage") !== null;
  const manageKey = managing && location.hash.length > 1 ? location.hash.slice(1) : null;
  const [deadLink, setDeadLink] = useState(false);
  const [notFound, setNotFound] = useState(false);
  const [availability, setAvailability] = useState<Availability[]>([]);
  const [itemPlaces, setItemPlaces] = useState<ItemAvailability[]>([]);
  const [registration, setRegistration] = useState<RegistrationDetail | null>(null);
  const [registrationChecked, setRegistrationChecked] = useState(false);
  // the page opens on `tournament` from every entry point (design D3); the
  // second tab, when offered, carries either the registration form or the
  // held registration, with an amendment opening in place of the latter; the
  // third tab, offered only alongside a held team, carries every roster
  // editor (design team-disciplines D1)
  const { signedIn, onSignIn, resume, clearResume, guest, changeGuest, clearGuest } =
    useOutletContext<FencerOutletContext>();
  const [tab, setTab] = useState<DetailTab>(managing ? "registration" : "tournament");
  // A return from the sign-in screen the Register action led to names the tab
  // it was reaching for (spec `public-browsing`, An action needing an account
  // leads to sign-in). Read in an effect rather than as this state's initial
  // value: the page is remounted and the navigation carrying the hint lands in
  // the commit after it, so an initializer would read the location it left.

  const shown = onEntrants ? "entrants" : onResults ? "results" : tab;
  // the tournament day's tabs, offered once there is something to show
  // (spec floor-public): the floor answers which
  const [floorTabs, setFloorTabs] = useState({ program: false, results: false });
  useEffect(() => {
    publicFloorApi
      .summary(slug)
      .then(setFloorTabs, () => setFloorTabs({ program: false, results: false }));
  }, [slug]);
  // Offered once any discipline's results are published, by Board or by the
  // floor: one tab at one address for both (specs fencer-home,
  // board-publication, floor-public)
  const boardResults = detail?.has_results === true;
  const resultsTabOffered = boardResults || floorTabs.results;
  // keeps the selected tab visible when the tabs scroll below 768px
  const band = useTabBand(shown);
  const [amending, setAmending] = useState(false);

  function refresh() {
    // A refused credential is no answer about the tournament: it is dropped,
    // `signedIn` flips, and this runs again anonymously.
    api.tournament(slug).then(setDetail, (err) => {
      if (!isRejectedCredential(err)) setNotFound(true);
    });
    api.availability(slug).then(setAvailability, (err) => {
      if (!isRejectedCredential(err)) setAvailability([]);
    });
    api.itemAvailability(slug).then(setItemPlaces, (err) => {
      if (!isRejectedCredential(err)) setItemPlaces([]);
    });
    setDeadLink(false);
    if (managing) {
      api.myRegistration(slug, manageKey).then(
        (r) => {
          // the language the guest chose in the guest form, on whatever device
          // the link was opened (spec `guest-registration`, The manage screen)
          if (r.language) void i18n.changeLanguage(r.language);
          setRegistration(r);
          setRegistrationChecked(true);
        },
        (err) => {
          setRegistration(null);
          setDeadLink(err instanceof ApiError && err.detail === "manage_key_invalid");
          setRegistrationChecked(true);
        },
      );
      return;
    }
    if (!signedIn) {
      // nobody to hold a registration; asking would only be answered with 401
      setRegistration(null);
      setRegistrationChecked(true);
      return;
    }
    api.myRegistration(slug).then(
      (r) => {
        setRegistration(r);
        setRegistrationChecked(true);
      },
      () => {
        setRegistration(null);
        setRegistrationChecked(true);
      },
    );
  }

  useEffect(refresh, [slug, signedIn, managing, manageKey]);

  // A guest's submission navigates here from the plain detail address, which
  // renders this same component: the page is not remounted, so the tab the
  // link opens on is selected when the key arrives rather than at mount.
  useEffect(() => {
    if (manageKey !== null) setTab("registration");
  }, [manageKey]);

  // the wait for registration to open: no polling, one scheduled unlock, and
  // a refresh at the moment so the seat counts the form opens on are current
  // (design add-registration-open-time D8)
  const opening = useOpeningMoment(detail, refresh);

  // the close control returns to the list the page was opened from (the tab
  // carried in the Link's navigation state), or to Fencer Home's default
  // Open tab when the page was reached by URL rather than from a list
  function close() {
    const openedFrom = (location.state as { tab?: HomeTab } | null)?.tab;
    navigate(home(openedFrom));
  }

  const readOnly = detail !== null && detail.date < new Date().toISOString().slice(0, 10);
  const hasActive = registration !== null && registration.state !== "cancelled";
  // register is offered only when open and at least one discipline or item has
  // an open slot (an item without a capacity is not listed, and always has one)
  const hasOpenSlot =
    detail !== null &&
    (availability.some((a) => a.free > 0) ||
      detail.extra_items.some(
        (item) => (itemPlaces.find((place) => place.id === item.id)?.free ?? 1) > 0,
      ));
  // the manage screen shows the registration its key names, cancelled or not,
  // and offers no second one (spec `guest-registration`, The manage screen)
  const held = managing ? registration !== null : hasActive;
  const canRegister =
    !managing &&
    !readOnly &&
    !hasActive &&
    detail !== null &&
    registrationStatus(detail, opening.now) === "open" &&
    hasOpenSlot;
  const canAmend =
    !readOnly &&
    detail !== null &&
    registration !== null &&
    (registration.state === "reserved" || registration.state === "paid") &&
    amendmentOpen(detail, opening.now);
  const secondTabOffered = managing || hasActive || canRegister;
  // offered only alongside a held team, on a registration that is still
  // active and a tournament not yet held (design team-disciplines D5)
  const teamsTabOffered = !readOnly && hasActive && (registration?.teams.length ?? 0) > 0;

  // a cancellation on a closed tournament can drop both `hasActive` and
  // `canRegister` at once — fall back before a selected-but-absent tab (or a
  // stale in-progress amendment) can be reached (design D3, task 4.4)
  useEffect(() => {
    if (!secondTabOffered) {
      setTab("tournament");
      setAmending(false);
    } else if (tab === "teams" && !teamsTabOffered) {
      // an amendment removing the last team, or a cancellation, can withdraw
      // the teams tab out from under the fencer standing on it (design
      // team-disciplines D5)
      setTab("tournament");
    }
  }, [secondTabOffered, teamsTabOffered, tab]);

  // The intent held until the tab it names actually exists: the page remounts
  // signed out, and the registration tab only appears once the detail and the
  // (absent) registration have both been resolved, several commits later. The
  // guard above sets `tournament` while the tab is not offered, so waiting is
  // also what keeps the two from fighting.
  useEffect(() => {
    if (resume === "registration" && secondTabOffered) {
      setTab("registration");
      clearResume();
      // a sign-in reached from the Entrants address returns to the tab it
      // was reaching for, which has no address of its own
      if (onEntrants || onResults) navigate(detailPath(slug), { replace: true });
    }
  }, [resume, secondTabOffered, clearResume, onEntrants, onResults, navigate, slug]);

  /** Leaving the registration tab abandons any amendment in progress — the
   *  page introduces no separate cancel control for it (design D3); this
   *  covers the teams tab for free since the guard is `next !== "registration"`. */
  function selectTab(next: DetailTab) {
    if (next !== "registration") setAmending(false);
    setTab(next);
    // no other tab is carried in the URL: leaving Entrants or Výsledky returns
    // it to the tournament's own address, replacing rather than stacking history
    if (onEntrants || onResults) navigate(detailPath(slug), { replace: true });
  }

  if (notFound) return <NotFound />;

  return (
    <EventWording isEvent={isEvent}>
      <ManageKeyContext.Provider value={manageKey}>
        <div className="workspace detail-workspace">
          {/* the tournament's own row, under the heading the list page shares
          with this one (spec: "Tournament detail shares the home heading") */}
          <div className="detail-header">
            <h1>{detail?.display_name}</h1>
            <nav
              className="stage-control detail-tabs stage-control-band stage-control-pill"
              ref={band}
            >
              <button
                type="button"
                className={shown === "tournament" ? "active" : ""}
                onClick={() => selectTab("tournament")}
              >
                {t("detail.tabs.tournament")}
              </button>
              {entrantsTabOffered && (
                <Link
                  to={entrants(slug)}
                  className={shown === "entrants" ? "active" : ""}
                  // leaving the registration tab abandons an amendment in progress
                  onClick={() => setAmending(false)}
                >
                  {t("detail.tabs.entrants")}
                </Link>
              )}
              {resultsTabOffered && (
                <Link
                  to={resultsPath(slug)}
                  className={shown === "results" ? "active" : ""}
                  onClick={() => setAmending(false)}
                >
                  {t("detail.tabs.results")}
                </Link>
              )}
              {secondTabOffered && (
                <button
                  type="button"
                  className={shown === "registration" ? "active" : ""}
                  // With no account there is nothing to register, so the action
                  // leads to sign-in and comes back here on this tab, rather than
                  // opening a form whose submission could only fail.
                  onClick={() =>
                    signedIn || managing || guest !== null
                      ? selectTab("registration")
                      : onSignIn("detail.signInToRegister", "registration")
                  }
                >
                  {held || managing ? t("detail.tabs.registered") : t("detail.tabs.register")}
                </button>
              )}
              {teamsTabOffered && (
                <button
                  type="button"
                  className={shown === "teams" ? "active" : ""}
                  onClick={() => selectTab("teams")}
                >
                  {t("detail.tabs.teams")}
                </button>
              )}
              {floorTabs.program && (
                <button
                  type="button"
                  className={shown === "program" ? "active" : ""}
                  onClick={() => selectTab("program")}
                >
                  {t("detail.tabs.program")}
                </button>
              )}
            </nav>
            <button
              type="button"
              className="row-action"
              title={t("detail.close")}
              aria-label={t("detail.close")}
              onClick={close}
            >
              <IconX size={18} stroke={1.5} />
            </button>
          </div>
          {detail === null || !registrationChecked ? (
            <p>{t("common.loading")}</p>
          ) : (
            <div className="page-card-body">
              {shown === "results" ? (
                <>
                  {(boardResults || !floorTabs.results) && (
                    <ResultsTab slug={slug} discipline={discipline} />
                  )}
                  {floorTabs.results && <PublicResults slug={slug} />}
                </>
              ) : shown === "entrants" ? (
                <EntrantsTab
                  slug={slug}
                  discipline={discipline}
                  event={event}
                  timezone={detail.timezone}
                />
              ) : shown === "program" ? (
                <PublicProgram slug={slug} />
              ) : shown === "tournament" ? (
                <>
                  {signedIn && <Itinerary slug={slug} />}
                  <InfoHeader
                    detail={detail}
                    now={opening.now}
                    coverAction={
                      // only for an account that may manage it; a link, so
                      // middle-click opens the console in a new tab (spec
                      // fencer-home)
                      detail.organized === true ? (
                        <Link className="button-quiet cover-action" to={consolePath(slug)}>
                          {t("home.manage")}
                        </Link>
                      ) : undefined
                    }
                  />
                  <DisciplinesInfo detail={detail} availability={availability} linkCounts />
                  <DiscountList detail={detail} />
                  <OtherActionsInfo detail={detail} itemPlaces={itemPlaces} linkCounts />
                  {!readOnly &&
                    !secondTabOffered &&
                    (registrationStatus(detail, opening.now) === "elsewhere" ? (
                      // the way out stands where the registration form would
                      // have been, and never beside a Register action
                      <ExternalRegistrationNotice detail={detail} />
                    ) : registrationStatus(detail, opening.now) === "opens_on" ? (
                      <OpeningNotice
                        detail={detail}
                        remainingMs={opening.remainingMs}
                        counting={opening.counting}
                      />
                    ) : (
                      <section className="rail-card dashed">
                        <p className="rail-hint">{t("detail.closedNotice")}</p>
                      </section>
                    ))}
                </>
              ) : shown === "teams" && registration ? (
                <TeamsTab
                  slug={slug}
                  teams={registration.teams}
                  onTeamUpdated={(updated) =>
                    setRegistration((prev) =>
                      prev
                        ? {
                            ...prev,
                            teams: prev.teams.map((team) =>
                              team.id === updated.id ? updated : team,
                            ),
                          }
                        : prev,
                    )
                  }
                />
              ) : amending && registration ? (
                <RegistrationForm
                  detail={detail}
                  availability={availability}
                  itemPlaces={itemPlaces}
                  mode={{
                    kind: "amend",
                    initial: registration,
                    onRegistered: (r) => {
                      setRegistration(r);
                      setAmending(false);
                      setTab("registration");
                    },
                  }}
                />
              ) : held && registration ? (
                readOnly ? (
                  <RegistrationSummary registration={registration} detail={detail} />
                ) : (
                  <RegistrationPanel
                    slug={slug}
                    detail={detail}
                    registration={registration}
                    canAmend={canAmend}
                    onAmend={() => setAmending(true)}
                    onCancelled={refresh}
                  />
                )
              ) : managing ? (
                deadLink ? (
                  <ManageLinkDead />
                ) : (
                  <p className="login-error">{t("form.submitFailed")}</p>
                )
              ) : !signedIn && guest !== null ? (
                <RegistrationForm
                  detail={detail}
                  availability={availability}
                  itemPlaces={itemPlaces}
                  mode={{
                    kind: "guest",
                    identity: guest,
                    onChange: changeGuest,
                    onSignIn: () => onSignIn("detail.signInToRegister", "registration"),
                    // straight to the manage link, so the guest holds it even
                    // where the address was mistyped and the mail never arrives
                    onRegistered: (key) => {
                      clearGuest();
                      navigate(manage(slug, key), { replace: true });
                    },
                    onNotYetOpen: () => {
                      setTab("tournament");
                      refresh();
                    },
                  }}
                />
              ) : (
                <RegistrationForm
                  detail={detail}
                  availability={availability}
                  itemPlaces={itemPlaces}
                  mode={{
                    kind: "register",
                    onRegistered: (r) => {
                      setRegistration(r);
                      setTab("registration");
                    },
                    // back to the information screen, which re-derives the wait
                    // from a fresh payload — the countdown included
                    onNotYetOpen: () => {
                      setTab("tournament");
                      refresh();
                    },
                  }}
                />
              )}
            </div>
          )}
        </div>
      </ManageKeyContext.Provider>
    </EventWording>
  );
}
