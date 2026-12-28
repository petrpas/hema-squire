// A team discipline's results, typeset by `app/board/printout.py` (change
// add-results-print). No columns and no header row: each team is its place
// and name, and beneath them, in smaller type, its members' names joined by
// commas. A team whose source carried no members is its line alone. The page,
// heading and fitting are `results_page.typ`'s.
//
// The data arrives as JSON in `sys.inputs.results`, so a team's or a member's
// name is always text, never syntax. Beyond what `results_page.typ` reads:
//   parts  rows of three strings: place, team, members joined by ", " (or "");
//          16 to an A4 page, at most 20 to an image

#import "results_page.typ": results-document

#let input = json(bytes(sys.inputs.results))

#set text(number-width: "tabular")

// the insets are in em, so a team grows with its text
#let part-teams(rows) = table(
  columns: (2.5em, 1fr),
  align: (right, left),
  stroke: none,
  inset: (x: 0.4em, y: 0pt),
  row-gutter: 0pt,
  ..rows.map(row => {
    let (place, team, members) = row
    // every team's name in bold, its place not, the members beneath in light type
    // (owner's review: not only the top four, as on an individual roster)
    let line = (
      table.cell(inset: (x: 0.4em, top: 0.6em, bottom: 0.3em), [#place]),
      table.cell(inset: (x: 0.4em, top: 0.6em, bottom: 0.3em), strong(team)),
    )
    if members == "" {
      line
    } else {
      // Typst measures a line from baseline to cap height, so the name's
      // descenders and the members' accented capitals reach into the gap
      // between them; in Crimson Pro they met. The members' own top inset
      // keeps a gap there in either face (owner's review).
      line + (
        [],
        table.cell(inset: (x: 0.4em, top: 0.3em, bottom: 0.45em), text(0.8em, members)),
      )
    }
  }).flatten(),
)

// A team list is narrow: a PNG of the rosters' 48em left most of its width
// empty (owner's review). So a team PNG is as wide as its widest line or its
// heading, plus the margins, and never narrower than 26em nor wider than 48em.
// The heading's thirds are equal, so it needs twice its wider side plus its
// centre, and room around the centre. Called in context, at the PNG's 12pt.
#let png-width() = {
  // em resolved at the page's 12pt, so widths compare as plain lengths
  let gutter = (2.5em + 0.8em).to-absolute()
  let side(name) = measure(text(16.8pt, weight: "bold", name)).width
  let heading-width = (
    2 * calc.max(side(input.left), side(input.right)) + side(input.centre) + (4em).to-absolute()
  )
  let lines = input.parts.flatten().chunks(3).map(((place, team, members)) => calc.max(
    measure(strong(team)).width,
    measure(text(0.8em, members)).width,
  ) + gutter)
  let widest = lines.fold(heading-width, calc.max)
  calc.min(calc.max(widest + 1.4cm, (26em).to-absolute()), (48em).to-absolute())
}

#results-document(input, part-teams, png-width: png-width)
