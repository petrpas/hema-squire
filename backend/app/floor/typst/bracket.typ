// The bracket on paper, whole up to 16 places and by parts of sixteen above
// (spec floor-bracket, Brackets print and report progress; design
// print-bracket-by-sixteen). It draws one subtree a page and knows nothing of
// how the bracket is divided.
// The data arrives as JSON in `sys.inputs.bracket`, so a name is always text,
// never syntax:
//   tournament, discipline  their names
//   points                  the point targets for the foot of the page, each a
//                           text; may be empty
//   pages                   each a page:
//     title    what the page is, "Elimination 2/4"
//     places   in the first column: 2, 4, 8 or 16
//     columns  a round each {name, bouts}, the bouts from the top
//     goes     what the winner's line says
//     third    the third-place bout, or null
//   a bout     {sides, winner}; null for a first-round pair with a bye, which
//              is not drawn
//   a side     {seed, name, score, says}, each null where there is none

#import "layout.typ": fit, margin, page-height

#let data = json(bytes(sys.inputs.bracket))

#set page(paper: "a4", margin: margin)
#set text(font: sys.inputs.face, size: 11pt, number-width: "tabular")
#set block(spacing: 0pt)
#set par(spacing: 0pt)

#let page-width = 210mm - 2 * margin
#let heading-height = 13mm
#let footer-height = 7mm
#let rounds-height = 8mm
#let widest-column = 80mm
// the first column has most of the seeds, and the winner's has no score
#let first-share = 1.15
#let winner-share = 0.8
// from a line up to the baseline of what stands on it, clear of the descenders
#let lift = 1.3mm
#let name-height = 5.5mm
#let gap = 1.5mm

#let thin = 0.5pt + black

// a page of few places has room for larger names and higher rows, without
// being stretched over the whole of it (D3)
#let tallest-row(places) = if places <= 2 { 32mm } else if places <= 4 { 28mm } else { 22mm }
#let name-size(places) = if places <= 4 { 13pt } else if places <= 8 { 11pt } else { 10pt }

// one line of three, level however small `fit` has set any of them
#let heading(sheet) = block(height: heading-height, width: 100%, {
  set text(16pt, weight: "bold", bottom-edge: "baseline")
  grid(
    columns: (1fr, auto, 1fr),
    rows: 8mm,
    column-gutter: 5mm,
    align: (left + bottom, center + bottom, right + bottom),
    fit(data.tournament),
    sheet.title,
    fit(data.discipline),
  )
})

#let footer = place(bottom + left, box(
  width: 100%, height: footer-height,
  align(center + bottom, text(10pt, fit(data.points.join(" · ")))),
))

#let at(x, y, body) = place(top + left, dx: x, dy: y, body)

// Text standing on the line at `y`. Its bottom is its baseline, so whatever
// stands on one line is level, however small `fit` has set it.
#let on-line(x, y, width, side, size, body) = at(x, y - lift - name-height, box(
  width: width,
  height: name-height,
  align(side + bottom, text(size, bottom-edge: "baseline", body)),
))

// A line with the seed, the name and the score on it, and what is said of it
// under it. The name's size sets the others.
#let side(x, y, width, size, of, scored: true) = {
  // at the end of the line, for the score and the pen
  let end = if scored { size * 2.3 } else { 0mm }
  at(x, y, line(length: width, stroke: thin))
  let seed = of.at("seed", default: none)
  let indent = if seed != none { size * 1.36 } else { 0mm }
  if seed != none { on-line(x, y, indent, left, size * 0.8, str(seed)) }
  if of.name != none { on-line(x + indent, y, width - indent - end, left, size, fit(of.name)) }
  if scored and of.score != none {
    on-line(x + width - end, y, end - 1mm, right, size * 1.1, strong(str(of.score)))
  }
  let says = of.at("says", default: none)
  if says != none {
    at(x, y + 1.2mm, box(width: width, align(center, text(8pt, fit(says)))))
  }
}

// A bout's two lines and the one that leads on from it
#let bout(x, y1, y2, width, size, of) = {
  for (of-side, y) in of.sides.zip((y1, y2)) { side(x, y, width, size, of-side) }
  at(x + width, y1, line(angle: 90deg, length: y2 - y1, stroke: thin))
  at(x + width, (y1 + y2) / 2, line(length: gap, stroke: thin))
}

// what a column, or the third place, is headed with
#let title(x, y, width, name) = at(x, y, box(
  width: width, height: rounds-height, align(center + horizon, fit(strong(name))),
))

// where the winner of a page's last bout is written
#let winner-line(x, y, width, size, name, says) = side(
  x, y, width, size, (name: name, says: says), scored: false,
)

#let bracket(sheet) = {
  let count = sheet.columns.len()
  let height = page-height - heading-height - footer-height
  let row = calc.min(tallest-row(sheet.places), (height - rounds-height) / sheet.places)
  let size = name-size(sheet.places)
  // the winner's column is one of them, so it cannot leave the page
  let share = (page-width - count * gap) / (first-share + count - 1 + winner-share)
  let shares = (first-share,) + (1,) * (count - 1) + (winner-share,)
  let widths = shares.map(s => calc.min(widest-column, share * s))
  // in the middle of the page where it is narrower
  let aside = (page-width - widths.sum() - count * gap) / 2
  let start(column) = aside + widths.slice(0, column).sum(default: 0mm) + column * gap
  // the line of a place in a column, `i` from the top
  let line-y(column, i) = {
    let span = calc.pow(2, column)
    rounds-height + (i * span + span / 2) * row + name-height / 2
  }
  block(width: 100%, height: height, {
    for (c, column) in sheet.columns.enumerate() {
      title(start(c), 0mm, widths.at(c), column.name)
      for (i, of) in column.bouts.enumerate() {
        if of != none { bout(start(c), line-y(c, 2 * i), line-y(c, 2 * i + 1), widths.at(c), size, of) }
      }
    }
    let last = sheet.columns.last().bouts.first()
    let end = start(count)
    let width = widths.at(count)
    winner-line(end, line-y(count, 0), width, size, last.winner, sheet.goes)
    if sheet.third != none {
      // under the final, which leaves a quarter of the height free
      let x = start(count - 1)
      let top = line-y(count - 1, 1) + 10mm
      // as far under its title as the first column's first line is
      let y1 = top + line-y(0, 0)
      let y2 = y1 + row
      title(x, top, widths.at(count - 1), "Third place")
      bout(x, y1, y2, widths.at(count - 1), size, sheet.third)
      winner-line(end, (y1 + y2) / 2, width, size, sheet.third.winner, "Third")
    }
  })
}

#for (i, sheet) in data.pages.enumerate() {
  if i > 0 { pagebreak() }
  heading(sheet)
  bracket(sheet)
  footer
}
