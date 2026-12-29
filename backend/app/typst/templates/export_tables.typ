// The export tables, typeset by `app/rosterprint.py` (changes roster-print,
// team-export-layouts, print-item-lists). One table where a tab prints alone,
// every table where the whole export does, each starting a page of its own.
//
// The list's look is hema-agent's `disciplines.typ`. The data arrives as JSON
// in `sys.inputs.document`, so a name, club or team name is always text, never
// syntax:
//   paper   "a4" for the printed PDF, "long" for the one-image PNG
//   font    the tournament's print face (app.typstprint.face_for)
//   tables  each with a `title` and a `kind`:
//     "list"     one row per person
//     "team"     one row per fighter, the team's cells on its first row
//       columns      the columns' names, keys of `widths` below
//       headers      their headings
//       rows         arrays of as many strings
//       last_in      1-based row the heavier rule falls under
//       team_starts  on a team list, the 0-based rows a team begins at
//     "figures"  the summary or the revenue
//       blocks       each a `header`, null where it has none, and `rows`

#let input = json(bytes(sys.inputs.document))

// The PDF is printed: A4 pages, the header row repeated on each. The PNG is
// posted: one page as tall as its content, so one image however long.
#let a4 = input.paper == "a4"
#set page(margin: 0.7cm, height: auto, width: 48em) if not a4
#set page(paper: "a4", margin: 0.7cm) if a4
#set text(font: input.font, size: 12pt, number-width: "tabular")

#show table.header: set text(weight: "bold")

#let heavy = 1pt + black
#let light = 0.5pt + luma(160)

// each column's alignment and width; a list leaves out the ones it has no use
// for and the flexible ones take their place
#let widths = (
  position: (right, 2.5em),
  name: (left, 1.5fr),
  nat: (center, 2.25em),
  club: (left, 2fr),
  hr_id: (right, 4em),
  rank: (right, 4em),
  disciplines: (left, 1.5fr),
  items: (left, 2fr),
  answer: (left, 1.2fr),
  paid: (center, 3.25em),
)
// two flexible names and a club share a team list's width
#let team-widths = widths + (team: (left, 1.35fr), name: (left, 1.35fr), club: (left, 1.9fr))

#let title(t) = place(
  top + center,
  scope: "parent",
  float: true,
  text(1.4em, weight: "bold", t.title),
)

#let heads(t) = t.headers.map(h => table.cell(align: center, strong(h)))

#let list-table(t) = {
  let row-count = t.rows.len() + 1 // +1 for header
  set table(
    stroke: (x, y) => {
      let sides = (left: heavy, right: heavy)
      if y == 0 {
        sides + (top: heavy, bottom: heavy)
      } else if y == row-count - 1 or y == t.last_in {
        sides + (bottom: heavy)
      } else {
        sides + (bottom: 0pt)
      }
    },
  )
  table(
    align: t.columns.map(c => widths.at(c).at(0)),
    columns: t.columns.map(c => widths.at(c).at(1)),
    table.header(..heads(t)),
    ..t.rows.flatten().map(cell => [#cell]),
  )
}

// A team's number, name and paid are one cell spanning its rows, so a long
// team name wraps within the team's height rather than stretching its first
// row, and the span does not break: a team that does not fit moves to the next
// page whole. Rules are lines, not cell borders, since a cell's border cannot
// know where its span ends. Table row y is data row y + 1 (row 0 is the header).
#let team-table(t) = {
  let n = t.rows.len()
  // each team's rows: from its start to the next team's start, or the end
  let starts = if t.team_starts.len() > 0 { t.team_starts } else if n > 0 { (0,) } else { () }
  let team-cells(s, end) = {
    let cells = ()
    // strings, never markup: a name is text whatever it contains
    for (k, line) in t.rows.slice(s, end).enumerate() {
      for (column, cell) in t.columns.zip(line) {
        if column not in ("position", "team", "paid") {
          cells.push(cell)
        } else if k == 0 {
          cells.push(table.cell(rowspan: end - s, breakable: false, cell))
        }
      }
    }
    // the line above each team but the first, heavy where the capacity
    // line falls there
    let above = if s == 0 { () } else {
      (table.hline(y: s + 1, stroke: if s == t.last_in { heavy } else { light }),)
    }
    above + cells
  }
  let body = starts.zip(starts.slice(calc.min(1, starts.len())) + (n,)).map(((s, end)) => team-cells(s, end))
  table(
    align: t.columns.map(c => team-widths.at(c).at(0)),
    columns: t.columns.map(c => team-widths.at(c).at(1)),
    stroke: (x: heavy, y: none),

    table.header(
      table.hline(stroke: heavy),
      ..heads(t),
      table.hline(stroke: heavy),
    ),
    ..body.flatten(),
    table.hline(stroke: heavy),
  )
}

#let figures-table(t) = for part in t.blocks {
  let sample = if part.header != none { part.header } else { part.rows.first() }
  let figures = sample.len() - 1
  table(
    align: (left,) + (right,) * figures,
    columns: (1fr,) + (6.4em,) * figures,
    stroke: (x: heavy, y: none),
    ..if part.header != none {
      (
        table.header(
          table.hline(stroke: heavy),
          ..part.header.map(h => strong(h)),
          table.hline(stroke: heavy),
        ),
      )
    } else { (table.hline(stroke: heavy),) },
    ..part.rows.flatten().map(cell => [#cell]),
    table.hline(stroke: heavy),
  )
}

#for (i, t) in input.tables.enumerate() {
  if i > 0 { pagebreak() }
  title(t)
  if t.kind == "team" { team-table(t) } else if t.kind == "figures" { figures-table(t) } else { list-table(t) }
}
