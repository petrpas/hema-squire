// What the two results templates share (change add-results-print): the page,
// the font, the three-part heading, the split into parts and the size the
// whole PDF is set in. `results.typ` sets an individual discipline's rows and
// `team_results.typ` a team discipline's; each hands `results-document` the
// function that sets one part's rows.
//
// The input, from `sys.inputs.results`:
//   left       the tournament's name, set at the left of the heading
//   centre     "Final Standings" in the printout's language
//   right      the discipline's name, set at the right
//   top_place  the last place printed in bold on an individual roster (4);
//              a team roster prints every team in bold
//   parts      the rows split into parts by Python; each part is a page of
//              its own, opening with the heading
//   paper      "a4" for the printed PDF, "long" for the posted PNG, whose
//              every page is exactly as tall as its part
//   font       the tournament's print face, "GFS Neohellenic" or "Crimson Pro"
//              (app.typstprint.face_for)

// whether a row placed `place` (a string, "" for none) prints in bold
#let on-top(input, place) = place != "" and int(place) <= input.top_place

// 1.4 times the rows' size, but no more than 19pt: a few teams fill a page at
// 18pt, and a heading grown with them would wrap the discipline's name
#let heading-line(input, size) = grid(
  columns: (1fr, auto, 1fr),
  column-gutter: 1em,
  align: (left + bottom, center + bottom, right + bottom),
  ..(input.left, input.centre, input.right).map(part => text(
    calc.min(size * 1.4, 19pt),
    weight: "bold",
    part,
  )),
)

// `png-width`, where given, is a function answering the PNG's page width from
// what it holds; it is called in context. Without it a PNG is the rosters' 48em.
#let results-document(input, body, png-width: none) = {
  let a4 = input.paper == "a4"
  set page(paper: "a4", margin: (x: 1.4cm, y: 1.2cm)) if a4
  set page(margin: 0.7cm, height: auto, width: 48em) if not a4
  set text(font: input.font, size: 12pt)

  // one part, its heading and rows all set at `size`
  let part(rows, size) = text(size, block(width: 100%, {
    heading-line(input, size)
    v(0.6em)
    body(rows)
  }))

  if not a4 {
    // a PNG's page is as tall as its part: the rosters' size, never fitted
    context {
      set page(width: png-width()) if png-width != none
      for (index, rows) in input.parts.enumerate() {
        if index > 0 { pagebreak() }
        part(rows, 12pt)
      }
    }
  } else {
    // An A4 part is a page's worth of rows by count. At one fixed size a full
    // page left its bottom empty, and a page whose clubs wrap onto two lines
    // overflowed onto a page without a heading. So the whole PDF is set at one
    // size: the largest between 7pt and 18pt, to a tenth of a point, at which
    // every part fits its page. Full pages are then filled, and a short last
    // page keeps the size of the others (design add-results-print, Risks).
    context {
      let width = page.width - 2.8cm
      let height = page.height - 2.4cm
      let fits(rows, size) = measure(part(rows, size), width: width).height <= height
      // bisection on tenths of a point: what fits is below `high`, `low` fits
      let largest(rows) = {
        let (low, high) = (70, 181)
        if not fits(rows, low * 0.1pt) { return low * 0.1pt }
        while high - low > 1 {
          let mid = calc.quo(low + high, 2)
          if fits(rows, mid * 0.1pt) { low = mid } else { high = mid }
        }
        low * 0.1pt
      }
      let size = input.parts.map(largest).fold(18pt, calc.min)
      for (index, rows) in input.parts.enumerate() {
        if index > 0 { pagebreak() }
        part(rows, size)
      }
    }
  }
}
