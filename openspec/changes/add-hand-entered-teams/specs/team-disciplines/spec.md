## MODIFIED Requirements

### Requirement: Cancelling one team

The organizer SHALL be able to cancel a single team of a registration, leaving that
registration and every other team and entry on it standing. A registration may carry
several teams, in one discipline or several (**A team is entered by one registered
fencer**), so cancelling the registration is too blunt an instrument for a team that has
withdrawn.

Cancelling a team SHALL be an amendment of the registration it was entered on: the team's
fee SHALL leave the registration's total, the registration SHALL be repriced on its own
frozen prices, and what that leaves owed or overpaid SHALL be stated as any amendment's
result is. A seated team's place SHALL be freed, and the discipline's waitlist SHALL NOT
be promoted from automatically — a freed place waits for the organizer, as a freed
individual seat does (`seating-queue`).

The team's roster SHALL go with it and SHALL NOT be retained as a roster of nobody. Its
members SHALL leave the fencer list, since they will not fight.

The organizer SHALL confirm it, and the confirmation SHALL state in plain words what the
cancellation does before it is taken: that it cannot be undone, that the team's fee leaves
what the registration pays while its other teams and entries stand, that the roster goes
with the team and its members leave the fencer list, that the place is freed and nobody
moves up from the waitlist by itself, and, where Squire writes to that registration, that
the entering fencer is written to. No part of it SHALL be stated in the vocabulary of the pricing machinery: the reader is an
organizer cancelling a team, not a reader of the repricing rules.

It SHALL be refused on a registration that is cancelled or expired, and on a tournament
whose team disciplines feature is off — the teams a hidden feature holds are retained
untouched.

The entering fencer SHALL be told, naming the team and the discipline and stating what
the registration now owes or is owed, unless it is a registration Squire sends nothing
to. This is money changing hands and is not the silent correction a roster edit is.

On a manual tournament Squire sends nothing to any registration, so **no mail SHALL be
sent** there, and the confirmation SHALL NOT state that the entering fencer is written to.
The same holds on an automatic tournament for a registration entered by hand at the console
(`registration`, **A registration entered by hand**): no mail SHALL be sent, and the
confirmation SHALL NOT state that anyone is written to. Whether the confirmation says it
SHALL follow from whether the cancellation writes, never from the tournament's mode alone.

#### Scenario: The confirmation says what will happen
- **WHEN** the organizer opens the cancellation of a seated team of four
- **THEN** it states that the cancellation cannot be undone, that the fee leaves the registration, that four fighters leave the fencer list, that the freed place promotes nobody, and that the entering fencer is told

#### Scenario: One team of two cancelled
- **WHEN** a registration carrying two teams has one cancelled
- **THEN** the other team stands, the registration stands, and its total is reduced by the cancelled team's fee alone

#### Scenario: The place is freed but nobody is promoted
- **WHEN** a seated team is cancelled in a discipline with a waitlist
- **THEN** the discipline states one free place and no waitlisted team is admitted

#### Scenario: Its fighters leave the start field
- **WHEN** a team of four is cancelled
- **THEN** those four members are no longer listed on the fencer list

#### Scenario: The entrant is told
- **WHEN** the organizer cancels a team on a paid registration
- **THEN** the entering fencer receives one message naming the team and the discipline and stating the resulting balance

#### Scenario: A manual tournament's entrant is not told
- **WHEN** the organizer cancels a team on a manual tournament, on a registration carrying an address
- **THEN** the team is cancelled, no mail is sent, and the confirmation said nothing about one

#### Scenario: A hand-entered team's entrant is not told
- **WHEN** the organizer cancels a team on an automatic tournament, on a registration entered by hand
- **THEN** the team is cancelled, no mail is sent, and the confirmation said nothing about one

#### Scenario: Refused on a dead registration
- **WHEN** the organizer attempts to cancel a team on a cancelled registration
- **THEN** it is refused

## ADDED Requirements

### Requirement: A team entered by hand

The organizer's teams view SHALL offer entering a team by hand on an automatic tournament,
once it is published. A team that registered on paper, by e-mail or at the door SHALL
otherwise have no way into the tournament before the day, since the fencer's own
registration is the only other road a team takes.

The entry SHALL be offered from an operations panel beside the teams table, and SHALL open
a dialog shaped as a team, not as a fencer. It SHALL take, in this order: the team
discipline, chosen only where the tournament offers two or more; the team's name; its
members, named through the same editor and the same HEMA Ratings search the view's roster
editor uses, up to the discipline's maximum; the items the team takes, offered as the
registration form offers them (`etl-console`, **Manual entry fields follow the
tournament's structure**), since on a team tournament the rentals and the afterparty are
the team's; who registered the team, as a name and an e-mail address only, both
optional; the
registration moment; and a note. It SHALL be submitted by one action.

Who registered the team SHALL be a contact, not a fencer of it. The dialog SHALL NOT ask
their nationality, club or HEMA Ratings identifier, SHALL NOT record them as the team's
captain, and SHALL NOT put them on its roster; they SHALL be listed as the team's entering
fencer wherever the view lists one, as a submitting fencer is. Where no name is given, the
registration SHALL be held under the team's own name, so that its row on Payments and a
payment naming the team still find it. Wherever the view lists an entering fencer whose
name is the team's own, it SHALL state a dash instead, since the name already heads the
row.

The registration the entry makes SHALL be a registration entered by hand (`registration`,
**A registration entered by hand**), made through the console's own hand entry and
created and placed by the same rules as a submitted registration's team. The members SHALL
be saved as an organizer's roster edit of the new team, immediately after it is created,
and SHALL be recorded in the roster's log as any organizer edit is. Where that save fails,
the team SHALL stand with an empty roster, and the dialog SHALL say so and that the roster
can be filled from the team's row. A roster may stay short of the discipline's minimum, as
**The roster is an ordered list without roles** allows.

Teams SHALL be entered by hand from this view only. The Fencers tab's entry SHALL NOT
offer teams.

On a manual tournament the panel SHALL NOT be drawn: a manually entered row carries no
teams, and entering teams there is outside this requirement.

#### Scenario: A team entered from the teams view
- **WHEN** the organizer of a published automatic tournament enters "Brno B" with three members and four sabres, registered by Jana Nováková
- **THEN** the team is listed in its discipline with its three members, Jana Nováková as its entering fencer and the sabres among its items, and its roster log records the organizer adding the three

#### Scenario: The person registering is not asked as a fencer
- **WHEN** the organizer opens the entry of a team
- **THEN** it asks who registered the team by name and e-mail only, and asks no nationality, club or HEMA Ratings identifier for them

#### Scenario: Nobody named as registering
- **WHEN** the organizer enters the team "Brno B" giving no name for who registered it
- **THEN** the registration is held under "Brno B", Payments lists it as "Brno B", and the teams view states a dash as its entering fencer

#### Scenario: One discipline, no choice
- **WHEN** the tournament offers a single team discipline
- **THEN** the dialog offers no choice of discipline

#### Scenario: A roster that did not save
- **WHEN** the team is created and the save of its members fails
- **THEN** the team stands with an empty roster, and the dialog says the roster was not saved and can be filled from the team's row

#### Scenario: No entry on a manual tournament
- **WHEN** the organizer opens the teams view of a manual tournament
- **THEN** no panel offering a team entry is shown

#### Scenario: No entry on a draft
- **WHEN** the organizer opens the Teams phase of an unpublished tournament
- **THEN** the phase states its wait and offers no entry
