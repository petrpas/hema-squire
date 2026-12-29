import { type ReactNode, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import {
  ApiError,
  type Availability,
  api,
  type DisciplineGender,
  type DisciplineMaterial,
  type Discount,
  type DiscountBreakdown,
  type DiscountCondition,
  type GuestIdentity,
  type ItemAvailability,
  type RegistrationDetail,
  type FencerTournament as TournamentDetailData,
} from "./api";
import { MeterTrack } from "./CapacityMeter";
import ChecklistRow from "./ChecklistRow";
import DetailFacts from "./DetailFacts";
import { DiscountCodeField, DiscountCodeLine } from "./DiscountCodeField";
import DotJoined from "./DotJoined";
import ExclusionLine from "./ExclusionLine";
import { blockers, exclusiveRefusal } from "./exclusivity";
import { hasPublicRoster, isAction } from "./extraItems";
import GuestIdentityLine from "./GuestIdentityLine";
import InlineProse from "./InlineProse";
import ItemSections, { extrasPayload, unansweredItem } from "./ItemSections";
import { useManageKey } from "./manageKey";
import { formatMoneyWithEur } from "./money";
import { registrationClosesOn, registrationStatus } from "./openingMoment";
import PrivacyNotice from "./PrivacyNotice";
import Prose from "./Prose";
import QualificationLine from "./QualificationLine";
import { entrants, entrantsEvent } from "./routes";
import ScheduleLines from "./ScheduleLines";
import { StatusBlock } from "./StatusBlock";
import TeamEntries, { type TeamDraft } from "./TeamEntries";
import { CoverPhoto, CoverPlate, coverPhoto, coverTint } from "./TournamentCover";

export const LEGACY_WEAPONS: Record<string, string> = {
  LS: "Longsword",
  SA: "Sabre",
  RA: "Single Rapier",
  RD: "Rapier & Dagger",
  SB: "Sword & Buckler",
  SS: "Single Sidesword",
  ST: "Singlestick",
  KN: "Knife",
  ME: "Messer",
  SM: "Smallsword",
  SD: "Sidesword & Dagger",
};

/** Taxonomy weapons HEMA Ratings rates only in unofficial categories, which a
 * fighter page does not list — so no discipline of theirs carries a rating
 * (design widen-hr-weapon-coverage D3a). */
export const UNRATED_WEAPONS: ReadonlySet<string> = new Set(["KN", "ME", "SM", "SD"]);

const TAXONOMY_GENDERS: Record<string, string> = { "": "Open", W: "Women", M: "Men" };
const TAXONOMY_MATERIALS: Record<string, string> = { "": "Steel", Plastic: "Plastic" };

/** Port of backend/app/taxonomy.py:taxonomy_code (design
 * discipline-identity-modal D3), kept beside LEGACY_WEAPONS as the one place
 * this duplication lives. Meaningful even for a weapon outside the taxonomy. */
export function taxonomyCode(
  weapon: string,
  gender: DisciplineGender,
  material: DisciplineMaterial,
): string {
  const materialPrefix = material === "" ? "" : material;
  const genderSuffix = gender === "W" || gender === "M" ? gender : "";
  return `${materialPrefix} ${weapon}${genderSuffix}`.trim();
}

function taxonomyName(
  weapon: string,
  gender: DisciplineGender,
  material: DisciplineMaterial,
): string | null {
  const weaponName = LEGACY_WEAPONS[weapon];
  if (weaponName === undefined) return null;
  const genderName = TAXONOMY_GENDERS[gender === "W" || gender === "M" ? gender : ""];
  const name = `${weaponName} ${genderName}`;
  return material === "Plastic" ? `${name} (${TAXONOMY_MATERIALS.Plastic})` : name;
}

/** The generated name for a discipline, marked as a team discipline when it
 * is one - port of backend/app/taxonomy.py:discipline_name (design
 * discipline-identity-modal D8). Null for a weapon outside the taxonomy,
 * which requires an explicit name. */
export function disciplineName(
  weapon: string,
  gender: DisciplineGender,
  material: DisciplineMaterial,
  isTeam: boolean,
): string | null {
  const name = taxonomyName(weapon, gender, material);
  if (name === null) return null;
  return isTeam ? `Team ${name}` : name;
}

// combining diacritical marks left behind by NFKD decomposition (design
// discipline-identity-modal D4) - matches Python's unicodedata fold
const COMBINING_MARKS = /[̀-ͯ]/g;

/** Port of backend/app/taxonomy.py:normalize_slug - case-preserving (design
 * discipline-identity-modal D4). May return the empty string; the caller
 * decides the fallback. */
export function normalizeSlug(value: string): string {
  const folded = value.normalize("NFKD").replace(COMBINING_MARKS, "");
  // biome-ignore lint/suspicious/noControlCharactersInRegex: \x00-\x7F is the ASCII range, named by its bounds
  const ascii = folded.replace(/[^\x00-\x7F]/g, "");
  const collapsed = ascii.replace(/[^A-Za-z0-9-]+/g, "-");
  return collapsed.replace(/^-+|-+$/g, "");
}

export function InfoHeader({
  detail,
  now,
  coverAction,
}: {
  detail: TournamentDetailData;
  /** What stands in the cover's bottom right corner — the organizer's
   *  Spravovat on the public detail, nothing in the Setup preview. */
  coverAction?: ReactNode;
  /** The server's clock as the page measures it, so the status block turns
   *  as registration opens; the Setup preview, with no clock, reads the
   *  device's. */
  now?: number;
}) {
  const status = registrationStatus(detail, now);
  return (
    <section className="rail-card detail-info">
      {/* the card's cover, opened: the same tint, plate, ring and status
          block the tournament wears on the list (spec fencer-home) */}
      <div
        className="home-card-cover detail-cover"
        data-tint={coverTint(detail)}
        data-photo={coverPhoto(detail) || undefined}
      >
        <CoverPhoto subject={detail} />
        <StatusBlock
          tournament={{
            registration_status: status,
            registration_closes_on: registrationClosesOn(detail),
            registration_opens_on: detail.registration_opens,
            registration_opens_at: detail.registration_opens_at,
            timezone: detail.timezone,
          }}
        />
        <CoverPlate
          subject={detail}
          className="detail-plate"
          ring={status === "open" ? "open" : "rest"}
        />
        {coverAction}
      </div>
      <div className="detail-info-heading">
        <h1>{detail.display_name}</h1>
        {detail.subtitle && <p className="detail-subtitle">{detail.subtitle}</p>}
        <DetailFacts detail={detail} />
        <Prose source={detail.description} className="detail-description" />
      </div>
    </section>
  );
}

/** A discipline's count, as a link to its roster where the page offers one. */
function CountLink({ to, children }: { to: string | null; children: ReactNode }) {
  return to === null ? children : <Link to={to}>{children}</Link>;
}

export function DisciplinesInfo({
  detail,
  availability,
  linkCounts = false,
}: {
  detail: TournamentDetailData;
  availability: Availability[];
  /** Whether each count leads to its discipline's roster. Off in the Setup
   *  preview, where a draft holds no roster to lead to (spec fencer-home). */
  linkCounts?: boolean;
}) {
  const { t } = useTranslation();
  const bySlug = new Map(availability.map((a) => [a.slug, a]));
  const hasTeamDiscipline = detail.disciplines.some((d) => d.kind === "team");
  // an event has no discipline, and an empty section would state that it has
  // some to list (spec discipline-less-events)
  if (detail.disciplines.length === 0) return null;
  return (
    <section className="rail-card">
      <h2>{t("detail.disciplines")}</h2>
      <ul className="detail-list">
        {detail.disciplines.map((d) => {
          const a = bySlug.get(d.slug);
          // the count states who is shown above the line; whether a place is
          // free is the seats' to say (spec public-entrants)
          const taken = a ? a.entered : 0;
          const free = a ? a.free : d.capacity;
          // the label stays plain text beside the field: the ruleset is inline
          // markdown and carries its own links, one per language it names
          const ruleset = d.ruleset?.trim() ? (
            <>
              {t("detail.rulesetLabel")}: <InlineProse source={d.ruleset} />
            </>
          ) : null;
          const hasExtra = Boolean(d.schedule_when || d.schedule_where || ruleset);
          const isTeam = d.kind === "team";
          return (
            <li key={d.slug}>
              <div className="detail-row">
                <strong>
                  {d.name}
                  {isTeam && (
                    <span className="tag tag-file-blue team-flag">{t("detail.teamEvent")}</span>
                  )}
                </strong>
                <DotJoined
                  parts={[
                    d.fee === null
                      ? "—"
                      : isTeam
                        ? t("detail.perTeamFee", {
                            amount: formatMoneyWithEur(d.fee, d.fee_eur, detail),
                          })
                        : formatMoneyWithEur(d.fee, d.fee_eur, detail),
                    isTeam ? t("detail.rosterBounds", { min: d.team_min, max: d.team_max }) : null,
                    <CountLink key="count" to={linkCounts ? entrants(detail.slug, d.slug) : null}>
                      {isTeam
                        ? t("detail.teamsCount", { taken, capacity: d.capacity })
                        : t("detail.fencersCount", { taken, capacity: d.capacity })}
                    </CountLink>,
                    free <= 0 ? t("detail.queueLength", { count: a?.queue_length ?? 0 }) : null,
                  ]}
                />
              </div>
              {hasExtra && (
                <div className="detail-extra">
                  <DotJoined className="" parts={[d.schedule_when, d.schedule_where, ruleset]} />
                </div>
              )}
              {/* a line of its own below the when/where/ruleset line, there
                  or not; only the conditions in force ever arrive (spec
                  qualification-criteria) */}
              {d.qualification.length > 0 && (
                <div className="detail-extra">
                  <QualificationLine criteria={d.qualification} />
                </div>
              )}
              {/* the count above is the statement; the track only draws it
                  (spec design-system, A capacity meter is a static figure) */}
              <span className="detail-meter" data-full={free <= 0 || undefined}>
                <MeterTrack entered={taken} capacity={d.capacity} />
              </span>
            </li>
          );
        })}
      </ul>
      {hasTeamDiscipline && detail.team_composition_deadline && (
        <p className="rail-hint">
          {t("detail.compositionDeadline", {
            date: new Date(detail.team_composition_deadline).toLocaleDateString("cs"),
          })}
        </p>
      )}
    </section>
  );
}

export function OtherActionsInfo({
  detail,
  itemPlaces,
  linkCounts = false,
}: {
  detail: TournamentDetailData;
  itemPlaces: ItemAvailability[];
  /** Whether a count leads to its item's roster, where it has one. Off in the
   *  Setup preview, as for the disciplines. */
  linkCounts?: boolean;
}) {
  const { t } = useTranslation();
  const placesById = new Map(itemPlaces.map((p) => [p.id, p]));
  const actions = detail.extra_items.filter(isAction);
  if (actions.length === 0) return null;
  return (
    <section className="rail-card">
      <h2>{t("detail.otherActions")}</h2>
      <ul className="detail-list">
        {actions.map((item) => {
          const hasExtra = Boolean(item.schedule_when || item.schedule_where || item.remark);
          // stated for every capped item, its attendees listed publicly or
          // not: a number names nobody (spec fencer-home, Detail other actions
          // carry capacity meters)
          const places = placesById.get(item.id);
          const roster =
            linkCounts && hasPublicRoster(item)
              ? entrantsEvent(detail.slug, String(item.id))
              : null;
          return (
            <li key={item.id}>
              <div className="detail-row">
                <strong>{item.name}</strong>
                {places && (
                  <span className="muted">
                    <CountLink to={roster}>
                      {t("detail.fencersCount", {
                        taken: places.entered,
                        capacity: places.capacity,
                      })}
                    </CountLink>
                  </span>
                )}
              </div>
              {hasExtra && (
                <div className="detail-extra">
                  <DotJoined
                    className=""
                    parts={[item.schedule_when, item.schedule_where, item.remark]}
                  />
                </div>
              )}
              {places && (
                <span className="detail-meter" data-full={places.free <= 0 || undefined}>
                  <MeterTrack entered={places.entered} capacity={places.capacity} />
                </span>
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}

type Translate = ReturnType<typeof useTranslation>["t"];

/** A discount's condition as localized text, from its `kind` and parameter —
 *  the sibling of the marker on the register screen, spelled out here because
 *  the information screen carries no selection to make the terms evident. */
function discountCondition(t: Translate, condition: DiscountCondition): string {
  if (condition.kind === "discipline_count") {
    return t("discounts.conditionDisciplineCount", { count: condition.count ?? 0 });
  }
  return t("discounts.conditionEarly", {
    date: condition.until ? new Date(condition.until).toLocaleDateString("cs") : "",
  });
}

/** A discount's row value: the organizer's configured figure, not the
 *  realized deduction (design Decision 4) — the same promise on both faces. */
function discountValue(t: Translate, discount: Discount, detail: TournamentDetailData): string {
  if (discount.effect.kind === "percent") {
    return t("discounts.percentValue", { value: discount.effect.value });
  }
  return t("discounts.amountValue", {
    amount: formatMoneyWithEur(discount.effect.value, discount.effect.value_eur, detail),
  });
}

/** The tournament's configured discounts (design Decision 5 — one component,
 *  two renderings). Given a `breakdown` (the register form's live price
 *  preview) each row leads with a disabled checkbox stating whether the
 *  current selection activates it. Without one (the information screen)
 *  rows carry no marker and spell out their condition instead. Renders
 *  nothing when the tournament configures no discounts (design Decision 8). */
export function DiscountList({
  detail,
  breakdown,
}: {
  detail: TournamentDetailData;
  breakdown?: DiscountBreakdown[];
}) {
  const { t } = useTranslation();
  if (detail.discounts.length === 0) return null;

  if (breakdown) {
    // inline within the register form's own rail-card, matching its other
    // sections (Tournament/programme/items) rather than nesting a card
    return (
      <>
        <h3 className="register-section">{t("discounts.title")}</h3>
        <div className="checklist">
          {detail.discounts.map((discount, index) => (
            // biome-ignore lint/suspicious/noArrayIndexKey: a read-only list rebuilt from props; position is the only identity these rows have
            <label key={index} className="checklist-row discount-row">
              <input type="checkbox" disabled checked={breakdown[index]?.applied ?? false} />
              <span className="checklist-name">{discount.name}</span>
              <span className="checklist-price">{discountValue(t, discount, detail)}</span>
            </label>
          ))}
        </div>
      </>
    );
  }

  return (
    <section className="rail-card">
      <h2>{t("discounts.title")}</h2>
      <ul className="detail-list">
        {detail.discounts.map((discount, index) => (
          // biome-ignore lint/suspicious/noArrayIndexKey: a read-only list rebuilt from props; position is the only identity these rows have
          <li key={index}>
            <div className="detail-row">
              <strong>{discount.name}</strong>
              <span>{discountValue(t, discount, detail)}</span>
            </div>
            <div className="detail-extra">{discountCondition(t, discount.condition)}</div>
          </li>
        ))}
      </ul>
    </section>
  );
}

/** How `RegistrationForm` behaves: creating a fresh registration, amending an
 *  existing one, or previewed from the console — explorable but unable to
 *  submit, so "no interaction creates a registration" is a type-level fact. */
export type FormMode =
  | {
      kind: "register";
      onRegistered: (registration: RegistrationDetail) => void;
      /** The gate refused the submission as not yet open — a fast finger, or a
       *  device clock the correction could not save. The page returns to
       *  presenting the wait rather than showing a generic failure (spec:
       *  registration, fencer-home). */
      onNotYetOpen: () => void;
    }
  | {
      /** A visitor registering without an account: the identity the guest
       *  form gave travels with the selection, and the registration is created
       *  at submission or not at all (spec `guest-registration`). */
      kind: "guest";
      identity: GuestIdentity;
      /** Back to the guest form, to change the name or the address. */
      onChange: () => void;
      /** Sign-in, offered where the address turns out to have an account. */
      onSignIn: () => void;
      onRegistered: (manageKey: string) => void;
      onNotYetOpen: () => void;
    }
  | {
      kind: "amend";
      initial: RegistrationDetail;
      onRegistered: (registration: RegistrationDetail) => void;
    }
  | { kind: "preview" };

export function RegistrationForm({
  detail,
  availability,
  itemPlaces,
  mode,
}: {
  detail: TournamentDetailData;
  availability: Availability[];
  itemPlaces: ItemAvailability[];
  mode: FormMode;
}) {
  const { t } = useTranslation();
  const amending = mode.kind === "amend";
  const initial = mode.kind === "amend" ? mode.initial : undefined;
  const [disciplines, setDisciplines] = useState<Set<string>>(
    () => new Set(initial?.entries.map((e) => e.slug) ?? []),
  );
  // teams are named, not checked — a discipline row may carry several,
  // each priced separately (spec: "Team section rendered"). `id` present
  // means an already-entered team whose roster is kept on amendment; absent
  // means a freshly added one (design team-disciplines 4.3)
  const [teams, setTeams] = useState<TeamDraft[]>(() =>
    (initial?.teams ?? []).map((team) => ({ id: team.id, slug: team.slug, name: team.name })),
  );
  const [extraQty, setExtraQty] = useState<Record<number, number>>(() => {
    const map: Record<number, number> = {};
    for (const extra of initial?.extras ?? []) map[extra.extra_item_id] = extra.qty;
    return map;
  });
  const [extraOption, setExtraOption] = useState<Record<number, string>>(() => {
    const map: Record<number, string> = {};
    for (const extra of initial?.extras ?? []) {
      if (extra.option_value) map[extra.extra_item_id] = extra.option_value;
    }
    return map;
  });
  // Neither rentals nor afterparty are offered by this form (design D4 —
  // `refine-detail-and-setup-ui`), but an amendment must not drop what an
  // older registration already carries, so the seeded state still flows
  // into the price preview and the submit payload below.
  const [legacyQty] = useState<Record<string, number>>(() => {
    const map: Record<string, number> = {};
    for (const weapon of initial?.weapon_rentals ?? []) map[weapon] = (map[weapon] ?? 0) + 1;
    return map;
  });
  const [afterparty] = useState(initial?.afterparty ?? false);
  const [notes, setNotes] = useState(initial?.notes ?? "");
  const [total, setTotal] = useState(initial?.total_amount ?? 0);
  const [eurTotal, setEurTotal] = useState<number | null>(initial?.total_eur ?? null);
  const [discounts, setDiscounts] = useState<DiscountBreakdown[]>([]);
  const heldCode = mode.kind === "amend" ? (mode.initial.applied_code ?? null) : null;
  const [typedCode, setTypedCode] = useState("");
  /** The text being priced; the server's answer decides whether it stands. */
  const [codeToApply, setCodeToApply] = useState<string | null>(null);
  const [appliedCode, setAppliedCode] = useState<DiscountBreakdown | null>(heldCode);
  const [codeRefused, setCodeRefused] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // the refusal of a guest whose address has an account, which offers sign-in
  // beside the statement rather than only stating it
  const [hasAccount, setHasAccount] = useState(false);
  const manageKey = useManageKey();
  // the participation condition, offered as one tick over every individual
  // discipline selected, unticked by default (spec registration)
  const [together, setTogether] = useState(
    () => initial?.entries.some((entry) => entry.conditional) ?? false,
  );
  const [amendStatement, setAmendStatement] = useState<string | null>(null);

  const bySlug = new Map(availability.map((a) => [a.slug, a]));
  // items carry a registration alone only on an event, or on a registration
  // made on one (spec discipline-less-events)
  const itemsSuffice =
    detail.is_event || (initial !== undefined && !initial.entries.length && !initial.teams.length);
  const nothingToSubmit =
    disciplines.size === 0 &&
    teams.length === 0 &&
    !(itemsSuffice && Object.values(extraQty).some((qty) => qty > 0));
  const offersCondition = disciplines.size >= 2;
  const condition = together && offersCondition ? [...disciplines] : [];

  // trial selections made against a since-changed tournament (the preview's
  // `detail` can change identity mid-session) must not keep keys the
  // tournament no longer has — a stale id 422s at price-preview and blanks
  // the total
  useEffect(() => {
    const validSlugs = new Set(detail.disciplines.map((d) => d.slug));
    const validItemIds = new Set(detail.extra_items.map((i) => i.id));
    setDisciplines((prev) => {
      const next = new Set([...prev].filter((slug) => validSlugs.has(slug)));
      return next.size === prev.size ? prev : next;
    });
    setExtraQty((prev) => {
      const next = Object.fromEntries(
        Object.entries(prev).filter(([id]) => validItemIds.has(Number(id))),
      );
      return Object.keys(next).length === Object.keys(prev).length ? prev : next;
    });
    setExtraOption((prev) => {
      const next = Object.fromEntries(
        Object.entries(prev).filter(([id]) => validItemIds.has(Number(id))),
      );
      return Object.keys(next).length === Object.keys(prev).length ? prev : next;
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [detail]);

  // an already-held (non-substitute) discipline still counts itself as taken
  // in `availability` — amending frees it before re-claiming it, so it must
  // not read as full just because this registration already occupies it
  function freePlaces(slug: string): number {
    const a = bySlug.get(slug);
    const free = a ? a.free : 999999;
    const alreadyHeld = initial?.entries.some((e) => e.slug === slug && !e.is_substitute);
    return alreadyHeld ? free + 1 : free;
  }

  function weaponRentals(): string[] {
    return Object.entries(legacyQty).flatMap(([code, qty]) => Array(qty).fill(code));
  }

  function extras() {
    return extrasPayload(extraQty, extraOption);
  }

  // The two helpers the effect calls are rebuilt on every render, so listing
  // them would re-price on every keystroke. What they actually read is in the
  // dependency array instead — except `extraOption`, which carries an item's
  // written option and never its price.
  // biome-ignore lint/correctness/useExhaustiveDependencies: the helpers' own inputs are listed; the helpers are not stable
  useEffect(() => {
    if (nothingToSubmit) {
      setTotal(0);
      setEurTotal(null);
      setDiscounts([]);
      setAppliedCode(heldCode);
      return;
    }
    const handle = setTimeout(() => {
      const selection = {
        disciplines: [...disciplines],
        weapon_rentals: weaponRentals(),
        afterparty,
        extras: extras(),
        teams: teams.map((team) => ({ slug: team.slug })),
      };
      const typed = codeToApply === null ? {} : { discount_code: codeToApply };
      const priced =
        amending && (heldCode !== null || codeToApply !== null)
          ? api.amendmentPricePreview(detail.slug, { ...selection, ...typed }, manageKey)
          : codeToApply !== null
            ? api.pricePreviewWithCode(detail.slug, { ...selection, discount_code: codeToApply })
            : api.pricePreview(detail.slug, selection);
      priced.then(
        (result) => {
          setTotal(result.total);
          setEurTotal(result.eur_total);
          setDiscounts(result.discounts);
          setAppliedCode(result.applied_code ?? null);
        },
        (err) => {
          if (err instanceof ApiError && err.detail === "code_unavailable") {
            // pricing again without it restores the total it never changed
            setCodeToApply(null);
            setCodeRefused(true);
            return;
          }
          setTotal(0);
          setEurTotal(null);
          setDiscounts([]);
        },
      );
    }, 300);
    return () => clearTimeout(handle);
    // `detail` is a dep too: the preview's `detail` changes identity on every
    // save (a fencer's never does mid-form), and a saved price change must
    // reach the running total, not just the per-row price.
  }, [disciplines, teams, extraQty, legacyQty, afterparty, detail, codeToApply]);

  // An amendment that moves the registration into the queue says so before it
  // is sent, and one that would move money there says it will be refused. The
  // server re-places on submit; this is a statement, not a reservation.
  const conditionKey = condition.join(",");
  const disciplinesKey = [...disciplines].join(",");
  useEffect(() => {
    if (!amending) return;
    const selected = disciplinesKey === "" ? [] : disciplinesKey.split(",");
    if (selected.length === 0) {
      setAmendStatement(null);
      return;
    }
    let live = true;
    api
      .previewAmendment(
        detail.slug,
        {
          disciplines: selected,
          condition: conditionKey === "" ? [] : conditionKey.split(","),
          teams: teams.map((team) => ({
            ...(team.id ? { id: team.id } : {}),
            slug: team.slug,
            name: team.name,
          })),
        },
        manageKey,
      )
      .then(
        (placement) => {
          if (!live) return;
          setAmendStatement(
            placement.refusal !== null
              ? t("form.condition.refused")
              : placement.moves_to_queue
                ? t("form.condition.movesToQueue")
                : null,
          );
        },
        () => {
          if (live) setAmendStatement(null);
        },
      );
    return () => {
      live = false;
    };
  }, [amending, detail.slug, disciplinesKey, conditionKey, teams, t, manageKey]);

  function toggleDiscipline(slug: string) {
    setDisciplines((prev) => {
      const next = new Set(prev);
      if (next.has(slug)) next.delete(slug);
      else next.add(slug);
      return next;
    });
  }

  const individualDisciplines = detail.disciplines.filter((d) => d.kind === "individual");
  const bySlugName = new Map(detail.disciplines.map((d) => [d.slug, d.name]));
  // the pairs an amended registration already holds stay selectable
  const held = new Set(initial?.entries.map((e) => e.slug) ?? []);
  const teamDisciplines = detail.disciplines.filter((d) => d.kind === "team");
  // A team-only tournament has nothing to tick under "Turnaj"; its teams
  // heading takes the tournament's place instead of standing under an empty one.
  const teamsOnly = individualDisciplines.length === 0 && teamDisciplines.length > 0;

  /** Rows whose option is declared but unanswered block submission — every
   *  extra item is a candidate, wherever on the form it renders. */
  const unanswered = unansweredItem(detail.extra_items, extraQty, extraOption);

  async function submit() {
    if (mode.kind === "preview") return;
    if (unanswered) {
      setError(
        t("form.optionRequired", {
          label: unanswered.option_label,
          item: unanswered.name,
        }),
      );
      return;
    }
    setBusy(true);
    setError(null);
    setHasAccount(false);
    try {
      const payload = {
        disciplines: [...disciplines],
        condition,
        weapon_rentals: weaponRentals(),
        afterparty,
        // the API keeps both fields for the table-import path; the in-app
        // form no longer offers either (design D9)
        aftersparring: false,
        accommodation: null,
        notes: notes.trim() === "" ? null : notes,
        extras: extras(),
        ...(codeToApply !== null && appliedCode !== null ? { discount_code: codeToApply } : {}),
        teams: teams.map((team) => ({
          ...(team.id ? { id: team.id } : {}),
          slug: team.slug,
          name: team.name,
        })),
      };
      if (mode.kind === "guest") {
        const { manage_key } = await api.guestRegister(detail.slug, {
          ...payload,
          guest: mode.identity,
        });
        mode.onRegistered(manage_key);
        return;
      }
      const registration =
        mode.kind === "amend"
          ? await api.amendRegistration(detail.slug, payload, manageKey)
          : await api.registerForTournament(detail.slug, payload);
      mode.onRegistered(registration);
    } catch (err) {
      // the gate is the authority, and it may still refuse: registration had
      // not opened when the submission landed. The page goes back to stating
      // the moment, with the countdown recomputed from the fresh response
      if (err instanceof ApiError && err.detail === "amendment_would_queue_paid") {
        setError(t("form.condition.refused"));
        return;
      }
      const exclusive = err instanceof ApiError ? exclusiveRefusal(err.detail) : null;
      if (exclusive !== null) {
        const nameOf = (slug: string) => bySlugName.get(slug) ?? slug;
        setError(
          exclusive
            .map(([a, b]) => t("form.exclusiveRefused", { a: nameOf(a), b: nameOf(b) }))
            .join(" "),
        );
        return;
      }
      if (err instanceof ApiError && err.detail === "code_unavailable") {
        setCodeToApply(null);
        setCodeRefused(true);
        return;
      }
      const soldOut = (err instanceof ApiError ? err.detail : null) as {
        item_sold_out?: number[];
      } | null;
      if (soldOut?.item_sold_out) {
        const ids = soldOut.item_sold_out;
        const items = detail.extra_items.filter((item) => ids.includes(item.id));
        setError(t("form.itemSoldOut", { items: items.map((item) => item.name).join(", ") }));
        return;
      }
      if (err instanceof ApiError && err.detail === "nothing_selected") {
        setError(t("form.nothingSelected"));
        return;
      }
      if (err instanceof ApiError && err.detail === "email_has_account") {
        setError(t("guest.errors.hasAccount"));
        setHasAccount(true);
        return;
      }
      if (err instanceof ApiError && err.detail === "already_registered" && mode.kind === "guest") {
        setError(t("guest.errors.alreadyRegistered"));
        return;
      }
      if (
        err instanceof ApiError &&
        err.status === 403 &&
        (mode.kind === "register" || mode.kind === "guest")
      ) {
        const refusal = err.detail as { reason?: string } | null;
        if (refusal?.reason === "not_yet_open") {
          mode.onNotYetOpen();
          return;
        }
      }
      setError(t("form.submitFailed"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="rail-card">
      <h2>{amending ? t("form.amendTitle") : t("form.title")}</h2>
      <p className="tiskopis-number">{t("form.formNumber")}</p>
      <h1>{detail.display_name}</h1>
      {detail.subtitle && <p className="detail-subtitle">{detail.subtitle}</p>}
      <Prose source={detail.registration_instructions} className="registration-instructions" />
      {mode.kind === "guest" && (
        <GuestIdentityLine identity={mode.identity} onChange={mode.onChange} />
      )}

      {individualDisciplines.length > 0 && (
        <>
          <h3 className="register-section">{t("form.sections.tournament")}</h3>
          <div className="checklist">
            {individualDisciplines.map((d) => {
              const a = bySlug.get(d.slug);
              const taken = a ? a.entered : 0;
              const free = freePlaces(d.slug);
              const blocking = blockers(d.slug, [...disciplines], detail.exclusive_pairs, held);
              return (
                <ChecklistRow
                  key={d.slug}
                  name={d.name}
                  price={d.fee === null ? "—" : formatMoneyWithEur(d.fee, d.fee_eur, detail)}
                  checked={disciplines.has(d.slug)}
                  disabled={blocking.length > 0}
                  onToggle={() => toggleDiscipline(d.slug)}
                >
                  <ExclusionLine names={blocking.map((slug) => bySlugName.get(slug) ?? slug)} />
                  <ScheduleLines when={d.schedule_when} where={d.schedule_where} />
                  <QualificationLine criteria={d.qualification} />
                  {free <= 0 ? (
                    <span className="checklist-full">
                      {t("form.full", { taken, capacity: d.capacity })}
                    </span>
                  ) : (
                    <span>{t("form.freePlaces", { free, capacity: d.capacity })}</span>
                  )}
                </ChecklistRow>
              );
            })}
          </div>
        </>
      )}
      {offersCondition && (
        <>
          <label className="rail-check">
            <input
              type="checkbox"
              checked={together}
              onChange={(event) => setTogether(event.currentTarget.checked)}
            />
            <span>{t("form.condition.label")}</span>
          </label>
          <p className="rail-hint">{t("form.condition.consequence")}</p>
        </>
      )}

      {teamDisciplines.length > 0 && (
        <>
          <h3 className="register-section">
            {t(teamsOnly ? "form.sections.teamTournament" : "form.sections.teams")}
          </h3>
          <TeamEntries
            disciplines={teamDisciplines}
            teams={teams}
            onChange={setTeams}
            money={detail}
          />
          {detail.team_composition_deadline && (
            <p className="rail-hint">
              {t("form.teams.deadlineNote", {
                date: new Date(detail.team_composition_deadline).toLocaleDateString("cs"),
              })}
            </p>
          )}
        </>
      )}

      <ItemSections
        items={detail.extra_items}
        places={itemPlaces}
        qty={extraQty}
        option={extraOption}
        onQty={(id, qty) => setExtraQty({ ...extraQty, [id]: qty })}
        onOption={(id, value) => setExtraOption({ ...extraOption, [id]: value })}
        held={Object.fromEntries(
          (initial?.extras ?? []).map((extra) => [extra.extra_item_id, extra.qty]),
        )}
        money={detail}
      />

      <DiscountList detail={detail} breakdown={discounts} />

      {detail.accepts_discount_codes && heldCode === null && (
        <DiscountCodeField
          value={typedCode}
          onChange={(value) => {
            setTypedCode(value);
            setCodeRefused(false);
          }}
          onApply={() => {
            setCodeRefused(false);
            setCodeToApply(typedCode.trim());
          }}
          disabled={nothingToSubmit}
          refused={codeRefused}
        />
      )}
      {appliedCode && <DiscountCodeLine applied={appliedCode} detail={detail} />}

      <p className="form-total">
        {t("form.total", { amount: formatMoneyWithEur(total, eurTotal, detail) })}
      </p>

      {/* non-billable answer: nothing here changes the total */}
      <h3 className="register-section">{t("form.sections.other")}</h3>
      <div className="form-fields">
        <label className="form-field">
          <span>{t("form.remarks")}</span>
          <textarea value={notes} onChange={(event) => setNotes(event.target.value)} />
        </label>
      </div>

      {amendStatement && <p className="rail-hint">{amendStatement}</p>}
      {error && (
        <p className="login-error">
          {error}
          {hasAccount && mode.kind === "guest" && (
            <>
              {" "}
              <button type="button" className="link-button" onClick={mode.onSignIn}>
                {t("login.submit")}
              </button>
            </>
          )}
        </p>
      )}

      {mode.kind === "preview" ? (
        <p className="rail-hint">{t("preview.cannotSubmit")}</p>
      ) : (
        <button
          type="button"
          className="btn-primary param-save"
          disabled={busy || nothingToSubmit}
          onClick={() => void submit()}
        >
          {amending ? t("form.amendSubmit") : t("form.submit")}
        </button>
      )}
      <PrivacyNotice />
    </section>
  );
}
