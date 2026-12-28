// An individual discipline's results, typeset by `app/board/printout.py`
// (change add-results-print). The layout is the organizer's results sheet: a
// bold heading in three parts, four columns, one rule under the header row and
// no frame. The page, heading and fitting are `results_page.typ`'s.
//
// The data arrives as JSON in `sys.inputs.results`, so a name, a club or the
// tournament's name is always text, never syntax. Beyond what
// `results_page.typ` reads:
//   headers  the four column headers: No., Fencer, Nat., Club
//   parts    rows of four strings: No., Fencer, Nat., Club; 35 to an A4 page,
//            at most 50 to an image

#import "results_page.typ": on-top, results-document

#let input = json(bytes(sys.inputs.results))

#set text(number-width: "tabular")

// the insets are in em, so a row grows with its text
#let part-table(rows) = table(
  columns: (2.5em, 1fr, 3em, 1.3fr),
  align: (right, left, center, left),
  stroke: (x, y) => if y == 0 { (bottom: 0.8pt) } else { none },
  inset: (x: 0.4em, y: 0.45em),
  table.header(..input.headers.map(h => table.cell(align: center, strong(h)))),
  ..rows.map(row => {
    // the rows placed 1 to 4 state their place and name in bold
    let top = on-top(input, row.at(0))
    row.enumerate().map(((column, cell)) => if top and column < 2 { strong(cell) } else { [#cell] })
  }).flatten(),
)

#results-document(input, part-table)
