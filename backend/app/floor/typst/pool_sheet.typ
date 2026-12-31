// A pool's paper sheet, 3 to 10 fencers, after the owner's templates (spec
// floor-pools, Pool sheets list the bouts in order; design print-pool-sheets).
// The data arrives as JSON in `sys.inputs.sheets`, so a name is always text,
// never syntax. An array, a sheet per pool, each starting a page of its own:
//   tournament, discipline  their names
//   number                  the pool's
//   piste, start, points    null where there is none to state
//   fencers                 names in the pool's order
//   bouts                   each {number, left, right}, in order
//   initials                each fencer's, heading their column
//   code                    the QR code of the pool's page as SVG, or null
// `sys.inputs.roster` is "yes" where the pools' lists for the wall go first.

#import "layout.typ": fit, margin, page-height
#import "pool_roster.typ": roster

#let sheets = json(bytes(sys.inputs.sheets))

#set page(paper: "a4", margin: margin)
#set text(font: sys.inputs.face, size: 13pt, number-width: "tabular")
#set block(spacing: 0pt)
#set par(spacing: 0pt)

// Everything but the bouts has a height of its own, and the bouts share what
// is left: a sheet cannot run over, whatever its heading and names (D3).
#let heading-height = 22mm
#let title-height = 8mm
#let header-height = 6.5mm
#let legend-height = 7mm
#let tallest-row = 11mm
// the table's outer strokes, and room for rounding
#let spare = 1mm

// the top right corner is the code's, and stays free where there is none
// (design read-sheet-photo D2, D10)
#let corner = 20mm

#let heavy = 1.5pt + black
#let light = 0.5pt + black

#let header(sheet) = {
  let facts = ()
  if sheet.piste != none { facts.push("Piste " + sheet.piste) }
  if sheet.start != none { facts.push("Start " + sheet.start) }
  if sheet.points != none {
    facts.push("Bouts to " + str(sheet.points) + if sheet.points == 1 { " point" } else { " points" })
  }
  block(height: heading-height, width: 100%, {
    if sheet.code != none {
      place(top + right, image(bytes(sheet.code), format: "svg", width: corner, height: corner))
    }
    block(width: 100% - corner - 3mm, grid(
      rows: (8mm, 7mm, 6mm),
      align: left + horizon,
      text(17pt, weight: "bold", fit(sheet.tournament)),
      text(15pt, weight: "bold", fit[#sheet.discipline -- pool no. #sheet.number]),
      fit(facts.join(" · ")),
    ))
  })
}

#let title(body) = block(height: title-height, align(horizon, text(15pt, weight: "bold", body)))

#let scores(sheet, row) = {
  let n = sheet.fencers.len()
  // "Win" has to fit its column on the widest table too
  let total = if n > 8 { 1.15fr } else { 1fr }
  table(
    columns: (6fr,) + (1.25fr,) * n + (total,) * 4,
    rows: (header-height,) + (row,) * n,
    align: (x, y) => horizon + if x == 0 and y > 0 { left } else { center },
    // the narrow headings get their whole column
    inset: (x, y) => (x: if x > 0 and y == 0 { 1.5pt } else { 5pt }, y: 0pt),
    stroke: (x, y) => (
      top: if y <= 1 { heavy } else { light },
      left: if x in (0, 1, n + 1) { heavy } else { light },
      right: if x == n + 4 { heavy } else { light },
      bottom: heavy,
    ),
    table.header(
      ..("Fencer", ..sheet.initials.map(fit), "Win", "TS", "TR", "Idx").map(strong),
    ),
    ..sheet
      .fencers
      .enumerate()
      .map(((i, name)) => (fit(name),) + range(n).map(j => if i == j [-----]) + (none,) * 4)
      .flatten(),
  )
  block(height: legend-height, width: 100%, inset: (top: 1.5mm), text(8pt)[
    Fencers should sign the results after the pool is finished. #h(1fr)
    Win -- matches won, TS -- touches scored, TR -- touches received, Idx = TS $-$ TR
  ])
}

#let bouts(sheet, left-over) = {
  let row = calc.min(tallest-row, (left-over - header-height - spare) / sheet.bouts.len())
  table(
    columns: (4em, 4fr, 4fr, 1.5fr, 3fr),
    rows: (header-height,) + (row,) * sheet.bouts.len(),
    align: (x, y) => horizon + if x in (1, 2) and y > 0 { left } else { center },
    inset: (x: 5pt, y: 0pt),
    stroke: (x, y) => (
      top: if y <= 1 { heavy } else { light },
      left: if x == 0 { heavy } else { light },
      right: heavy,
      bottom: heavy,
    ),
    table.header(..("Match", "Fencer Left", "Fencer Right", "Score", "Note").map(strong)),
    ..sheet
      .bouts
      .map(b => (str(b.number), fit(b.left), fit(b.right), none, none))
      .flatten(),
  )
}

#if sys.inputs.roster == "yes" {
  roster(sheets)
  pagebreak()
}

#for (i, sheet) in sheets.enumerate() {
  if i > 0 { pagebreak() }
  let n = sheet.fencers.len()
  // where the space is short the rows get it, not the tables' titles
  let titled = n != 8
  let title-space = if titled { title-height } else { 0mm }
  let left-over = page-height - heading-height - title-space

  header(sheet)
  if titled { title[Scores] }
  if n > 8 {
    // too many bouts to write in beside the scores: a page each (D4)
    scores(sheet, tallest-row)
    pagebreak()
    header(sheet)
    title[Matches]
    bouts(sheet, left-over)
  } else {
    let row = if n <= 6 { 9.5mm } else { 7.5mm }
    scores(sheet, row)
    if titled { title[Matches] }
    bouts(sheet, left-over - header-height - n * row - legend-height - title-space)
  }
}
