// The pools and their fencers, printed for the wall before the pools' sheets
// (spec floor-pools, Pool sheets list the bouts in order; design
// print-pool-sheets D8), after the owner's `pools_roasters.typ`. The pools run
// along the rows, as they are numbered.
#import "layout.typ": fit, page-height

#let head-height = 22mm
#let column-gap = 7mm
// between two pools of a column, in lines of the list
#let gap = 1.2
// as large as the space allows, since it is read from a step away; a further
// page rather than lines smaller than this
#let tallest-line = 9mm
#let smallest-line = 4.5mm

#let pool-list(sheet, line) = {
  set text(line * 0.7)
  block(width: 100%, height: line, stroke: (bottom: 0.7pt + black), align(center + horizon, strong[
    Pool no. #sheet.number
  ]))
  grid(
    columns: (line * 1.3, 1fr),
    rows: line,
    column-gutter: line * 0.25,
    align: (right + horizon, left + horizon),
    ..sheet.fencers.enumerate(start: 1).map(((i, name)) => ([#i.], fit(name))).flatten(),
  )
}

#let roster(sheets) = {
  let columns = if sheets.len() <= 4 { calc.min(2, sheets.len()) } else { 3 }
  // a pool's lines: its number, its fencers, the gap under it
  let lines = calc.max(..sheets.map(s => s.fencers.len())) + 1 + gap
  let room = page-height - head-height - 1mm
  let most = calc.floor(room / (lines * smallest-line))

  // where one page does not hold them, the pages share them evenly
  let pages = calc.ceil(sheets.len() / (most * columns))
  let share = calc.ceil(sheets.len() / pages)
  let rows = calc.ceil(share / columns)
  let line = calc.min(tallest-line, room / (rows * lines))

  for (i, part) in sheets.chunks(share).enumerate() {
    if i > 0 { pagebreak() }
    block(height: head-height, width: 100%, grid(
      columns: 1fr,
      rows: (9mm, 8mm),
      align: center + horizon,
      text(19pt, weight: "bold", fit(part.first().tournament)),
      text(17pt, weight: "bold", fit[#part.first().discipline -- pools]),
    ))
    grid(
      columns: (1fr,) * columns,
      column-gutter: column-gap,
      ..part.map(sheet => block(height: lines * line, width: 100%, pool-list(sheet, line))),
    )
  }
}
