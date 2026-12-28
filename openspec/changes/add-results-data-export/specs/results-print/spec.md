## MODIFIED Requirements

### Requirement: A discipline's standing prints to PDF and PNG
Pořadí's operations panel SHALL offer, for the discipline chosen, an export card with
the actions **PDF** and **PNG**. Each SHALL download the discipline's standing typeset
as a document of that format. The same card carries the two actions that cover all
disciplines, which `results-data-export` fixes.

**When it is offered.** Both actions SHALL be available on any discipline with at least
one placed row, whether or not it is published. On a discipline with no placed row they
SHALL be disabled, and the server SHALL refuse the request with that reason.

**Who may print.** Whoever may open Board (`board-console`). Everyone else SHALL be
refused as Board refuses them.

**The files.** Each file SHALL be offered as a download. The PDF SHALL be named
`<tournament slug>-<discipline slug>-results.pdf`. A single PNG SHALL be named
`<tournament slug>-<discipline slug>-results.png`. Where the PNG is split
(`The PDF is paged at 35 rows, the PNG at most 50`), its images SHALL be named
`…-results-1.png`, `…-results-2.png` and onward in standing order, and one press of PNG
SHALL download every one of them as a separate file. The card SHALL state how many
images it downloaded.

#### Scenario: An unpublished discipline prints
- **WHEN** the organizer has placed 20 fencers in Longsword and has not published it
- **THEN** the export card offers PDF and PNG, and both download Longsword's 20 places

#### Scenario: Nothing placed
- **WHEN** every Sabre row is still unplaced
- **THEN** the export card's PDF and PNG are disabled

#### Scenario: The file is named for what it holds
- **WHEN** the organizer downloads the PDF of discipline `SA` on tournament `na-duel-2026`
- **THEN** the file is `na-duel-2026-SA-results.pdf`

#### Scenario: A split PNG is named in order
- **WHEN** the organizer presses PNG on discipline `SA` of `na-duel-2026` with 71 placed rows
- **THEN** two files download, `na-duel-2026-SA-results-1.png` and `na-duel-2026-SA-results-2.png`, and the card states that 2 images were downloaded

#### Scenario: A stranger is refused
- **WHEN** a signed-in fencer outside the tournament's team requests a results PDF
- **THEN** the request is refused as Board refuses them
