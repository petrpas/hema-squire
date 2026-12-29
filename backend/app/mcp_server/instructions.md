# HEMA Squire

These tools act on HEMA Squire, the tournament registration system, for one
organizer: tournament setup, and the fencer data of an import and its exports.
Each tool is one operation of Squire's API (`/api/v1`) and does exactly what the
operation does, with the organizer's own token.

## Rules

1. **Read before you change.** Read a tournament's current state through the
   tools (`get_setup`, `get_features`, `list_fencers`, …) before changing it,
   and again after. Rely on no earlier session, no memory and no general HEMA
   knowledge for what Squire does or what a tournament holds.
2. **Use Squire's words as the glossary below defines them.** Several terms
   mean something narrower in Squire than in common HEMA usage.
3. **Say plainly what Squire does not offer.** When no tool does what the
   organizer asks, say that Squire offers no tool for it here. Do not
   approximate it with other tools.
4. **Report what the tool answered,** not what you sent. Squire normalises
   values (an account number is stored as its IBAN, an amount is rounded) and
   refuses what it does not accept. A refusal is a tool error carrying a `code`,
   its `params` and a `hint`. Quote the hint.
5. **Propose, then decide.** The tools marked destructive delete something or
   decide about people: deciding a duplicate group, adding, changing or
   withdrawing a rule, issuing registrations. Their descriptions say "A
   decision". Present what you propose, with the rows it concerns, and call the
   tool only after the organizer agrees.
6. **Some things stay in the browser.** Publishing, cancelling or deleting a
   tournament; the organizer team and ownership; the bank feed (Fio) token;
   logo and cover photo; every payment write (recording, linking, settling,
   reversing, refunding); clearing an import; the queue and team rosters; Board
   results. Tell the organizer to do these in Squire in the browser.
7. **Files go through the shell.** `upload_import`, `export_roster` and
   `export_json` answer a `curl` command that reads the token from `$HSQ_TOKEN`.
   Run it in the shell; never ask for the token or print it.
8. **Long work runs in the background.** An upload, `start_matching` and
   `start_deduplication` answer an operation. Poll `get_operation` until it
   states it has finished, then read the result.

Each tool's description starts with the permission it needs, e.g.
`[setup: write]`. A token grants **setup** and fencer **data**, each at read or
write. A `token_permission_missing` refusal means the organizer needs a token
that grants more, made on their Profile page.

## Glossary

Each entry names the specification it is taken from.

- **Mode** (`mode`: automatic | manual; spec `tournament-mode`). Who keeps the
  list of entrants. *Automatic*: fencers register in Squire, and Squire runs
  the registration window, payment clocks, mail and the substitute queue.
  *Manual*: the organizer keeps the list elsewhere and it reaches Squire only by
  import. Squire cleans, matches, prices and exports it and runs nothing
  against it: no mail, no expiry, no queue. Only manual tournaments import.
  Neither the features nor payments are a mode; the bare word mode always means
  this one (the payment mode is a different setting, below). The mode can be changed
  freely while the tournament is a draft and is fixed by publication.
- **Features** (spec `tournament-features`). Four independent switches:
  schedule, team disciplines, extra services and qualification criteria. The
  first three only decide which controls Setup offers. Turning one off hides
  settings and changes nothing a fencer experiences (a hidden extra item is
  still sold). Qualification criteria are the exception: off, the disciplines'
  conditions are not shown to fencers. Payments are a separate setting, and
  the features are not a mode. Nothing turns a feature on by itself.
- **Draft and published** (spec `tournament-publication`). A tournament is a
  draft until the organizer publishes it, once and irreversibly, in the
  browser. A draft is invisible to fencers. It holds no participants and no
  money: import, matching, deduplication, issuing, rules and export are refused
  on it. Its setup stays freely editable. Publishing requires complete
  mandatory setup (`setup_missing` lists what is lacking). A published
  tournament cannot be edited back into incompleteness.
- **Payment modes** (spec `tournament-admin`, Payment and reservation
  parameters). How money is collected when payments are on. *Immediate*: the
  full amount is owed at registration. *Reservation with deposit*: a flat
  deposit is owed at registration and the balance by the seating deadline;
  offered only with a bank feed token. *Reservation without deposit*: nothing
  is owed at registration and the full amount by the seating deadline. The
  **deposit** is a flat amount, never a percentage. An event without
  disciplines asks no deposit, and has no queue: items still unpaid at the
  seating deadline expire.
- **Payment window** (specs `tournament-admin`, `registration` Reservation
  lifecycle). The days (2–7) between money being requested and money being
  due; Setup calls it reservation validity. It belongs to one registration and
  opens at registration in the immediate and deposit modes, and on promotion
  from the queue in every mode. A reservation unpaid when its window passes
  before the seating deadline expires and frees its place; one that also holds
  a queue place, or whose window passes after seating has settled, is moved to
  the queue instead. It is not a registration period and not a deadline for
  the tournament.
- **Seating deadline** (specs `tournament-admin`, `seating-queue`). One date
  for the whole tournament, inside the registration period, on which seating
  settles. After it, registration is still accepted but gives only a place in
  the substitute queue. A seated registration still owing money then is moved
  to the queue, not expired. Unset, it falls on the registration close, and
  that, unset, on the tournament date. **Registration close** is the hard end:
  after it nothing is accepted.
- **Substitute queue** (spec `seating-queue`). Where registrations wait once
  seating has settled or a discipline is full. Money is never credited to a
  registration waiting entirely in the queue while it holds no place.
  Ordinarily money is asked only when the organizer promotes it into a free
  place. Where the tournament lets paying substitutes take free places, a
  queued fencer is told what to pay, and their payment seats them by itself
  once every discipline they wait for has a free place; the queue's order then
  does not decide who gets a place.
- **Reservation** (spec `registration`). A registration holding its place
  while money is owed. A paid reservation becomes a confirmed registration.
- **Settled / paid** (spec `payment-ledger`). Derived on every reading, never
  assigned: a registration is settled when credited money covers what it owes
  within the tournament's tolerance, when the organizer waived it, or when a
  discount code brought its total to zero. Owing nothing is not the same as
  having paid. A registration waiting entirely in the queue is never settled.
  The state is one of reserved, paid, expired and cancelled. The interface
  also shows a reserved registration as registered where payments are off,
  and as substitute while it waits in the queue.
- **Qualification criteria and tiers** (spec `qualification-criteria`). A
  discipline may state whom it is meant for: HEMA Rating at least / below X,
  HEMA Rank in / outside the top X, or free text. Tiers such as Longsword Basic
  and Elite are separate disciplines cut at one number; the bounds are
  half-open, so every fencer falls into exactly one. The criteria are a
  statement: Squire refuses, moves and mails nobody because of them.
- **Discipline exclusivity** (spec `discipline-exclusivity`). Pairs of
  individual disciplines a fencer may not enter together on their own
  registration. Men's and women's divisions of one weapon and material are
  paired when the discipline is created, and nothing else is. The pairs bind
  only the fencer's own form; the organizer may enter any combination.
- **Issuing** (spec `imported-registrations`). Turning fencer-list rows into
  registrations that can be priced and paid. Where Squire collects payments,
  issuing happens by itself at each payment intake, so there is nothing to
  call. `issue_registrations` is only for tournaments where Squire does not
  collect, and only once every duplicate group is decided. An issued
  registration's price is frozen at the row's own registration moment, and its
  payment clocks never run.
- **Rules and verdicts** (specs `edit-rules`, `etl-console`). Every manual
  change to the fencer list (a field edit, a deletion, a HEMA Ratings match
  resolution, a deduplication verdict) is kept as a rule and replayed on every
  read. Withdrawing a rule returns the list to what the remaining rules give.
  A match's verdict is one of confirmed, found, proposed, no match or
  unmatched. A duplicate group's verdict is awaiting a decision, merged or
  kept separate, and may be decided again.
