import type { BoardTab } from "./board/tabs";
import type { Phase } from "./Console";
import type { HomeTab } from "./FencerShell";
import type { FloorTab } from "./floor/tabs";

/** The tournament list. A named tab is spelled out; the bare URL means "the
 *  default tab", resolved from what there is to show (spec `fencer-home`).
 *
 *  `open` used to be the exception that resolved to `/`, because `/` *was*
 *  Open. It no longer is: a bare `/` now resolves against the visitor's own
 *  lists, so an Open link that dropped its tab would land wherever that
 *  resolution went. Every tab names itself. */
export function home(tab?: HomeTab): string {
  return tab ? `/?tab=${tab}` : "/";
}

export function detail(slug: string): string {
  return `/t/${slug}`;
}

/** The detail page's Entrants tab, at one discipline's roster or, naming
 *  none, at the first. The one tab of that page with an address of its own,
 *  so a roster can be linked to (spec fencer-home, routing). */
export function entrants(slug: string, discipline?: string): string {
  return discipline ? `/t/${slug}/entrants/${discipline}` : `/t/${slug}/entrants`;
}

/** The Entrants tab at one side event's roster. A segment of its own, so an
 *  event's id can never be read as a discipline's slug. */
export function entrantsEvent(slug: string, item: string): string {
  return `/t/${slug}/entrants/events/${item}`;
}

/** A guest registration's management, its key in the fragment: the browser
 *  sends a fragment to no server and passes it on in no referrer (spec
 *  `guest-registration`, routing). */
export function manage(slug: string, key: string): string {
  return `/t/${slug}/manage#${key}`;
}

/** Finishing a signup, its key in the fragment for the same reason. */
export function verify(key: string): string {
  return `/verify#${key}`;
}

/** A password-reset link, its key in the fragment, which the browser does not
 *  send (spec `password-reset`). The backend builds the same address for the
 *  mail; this is for the screen's own tests and any link to it. */
export function resetPassword(key: string): string {
  return `/reset#${key}`;
}

/** An address-change link, its key in the fragment like a reset's (spec
 *  `profile-page`, Address change). The backend builds the same address for
 *  the mail. */
export function confirmEmail(key: string): string {
  return `/confirm-email#${key}`;
}

/** A tournament's contact address link, its key in the fragment like the
 *  others' (spec `tournament-contact-email`). The backend builds the same
 *  address for the mail. */
export function confirmContact(key: string): string {
  return `/confirm-contact#${key}`;
}

/** A signup's return path that resumes on the registration tab: what a
 *  verification link carries when the signup was raised by Register, so
 *  following it on another device still lands on the form (design D10). */
export function resumingRegistration(path: string): string {
  return `${path}${REGISTER_MARK}`;
}

/** The return path a verified signup lands on, and whether it was raised by
 *  Register. */
export function readReturn(returnTo: string): { path: string; registration: boolean } {
  return returnTo.endsWith(REGISTER_MARK)
    ? { path: returnTo.slice(0, -REGISTER_MARK.length), registration: true }
    : { path: returnTo, registration: false };
}

const REGISTER_MARK = "#register";

export function picker(): string {
  return "/organizer";
}

export function consolePath(slug: string, phase?: Phase): string {
  return phase ? `/organizer/${slug}/console/${phase}` : `/organizer/${slug}/console`;
}

/** The tournament-day console, at one of its tabs or, naming none, at the
 *  default one (spec floor-console); a step's tab at one discipline, by slug
 *  (spec floor-today). */
export function floorPath(slug: string, tab?: FloorTab, discipline?: string): string {
  if (!tab) return `/organizer/${slug}/floor`;
  return discipline
    ? `/organizer/${slug}/floor/${tab}/${discipline}`
    : `/organizer/${slug}/floor/${tab}`;
}

/** The page a pool sheet's code opens, its key in the fragment like a guest's
 *  manage key (spec floor-sheet-photo). The backend builds the same address for
 *  the print; this is for the screen's own tests. */
export function sheetPhoto(key: string): string {
  return `/floor/sheet#${key}`;
}

export function admin(): string {
  return "/admin";
}

/** The Profile page, on its Privacy or API tab where named (spec
 *  `profile-page`). */
export function profile(tab?: "privacy" | "api"): string {
  return tab ? `/profile?tab=${tab}` : "/profile";
}

/** The public privacy notice (spec `privacy`). */
export function privacy(): string {
  return "/privacy";
}

/** The detail page's Výsledky tab, at one discipline's standing or, naming
 *  none, at the first published one (spec board-publication, routing). */
export function results(slug: string, discipline?: string): string {
  return discipline ? `/t/${slug}/results/${discipline}` : `/t/${slug}/results`;
}

/** The results board, Board, on a tab and at a discipline (spec board-console). */
export function boardPath(slug: string, tab?: BoardTab, discipline?: string): string {
  if (!tab) return `/organizer/${slug}/board`;
  return discipline
    ? `/organizer/${slug}/board/${tab}/${discipline}`
    : `/organizer/${slug}/board/${tab}`;
}
