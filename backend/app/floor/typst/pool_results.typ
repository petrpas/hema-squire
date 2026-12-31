// The ranking after the pools, for the wall (spec floor-pools, The ranking
// prints for the wall; design print-pool-ranking), after the owner's template.
// The data arrives as JSON in `sys.inputs.ranking`, so a name is always text,
// never syntax:
//   tournament  its name
//   sections    each starting a page of its own:
//     discipline, title  what the heading states
//     source             the discipline whose pools rank it, or null
//     advance            how many advance; null draws no line
//     fencers            each {name, club, stopped, figures}; figures
//                        {v, m, ts, tr}, null for one the pools do not place
//     teams              each {name, figure, members, stopped}; members are
//                        pairs of a place and a name. In place of fencers

#import "layout.typ": fit, margin, page-height

#let data = json(bytes(sys.inputs.ranking))

#set page(
  paper: "a4",
  margin: margin,
  footer-descent: 3mm,
  footer: context if counter(page).final().first() > 1 {
    align(center, text(9pt, counter(page).display("1 / 1", both: true)))
  },
)
#set text(font: sys.inputs.face, size: 13pt, number-width: "tabular")
#set block(spacing: 0pt)
#set par(spacing: 0pt)

#let header-height = 6mm
#let cut-height = 6mm
// the table's strokes, and room for rounding
#let spare = 1mm

#let heading-height(section) = if section.source == none { 20mm } else { 27mm }

#let page-heading(section) = block(height: heading-height(section), width: 100%, grid(
  columns: 1fr,
  rows: (9mm, 8mm, 6mm),
  align: left + horizon,
  text(18pt, weight: "bold", fit(data.tournament)),
  text(15pt, weight: "bold", fit[#section.discipline -- #section.title]),
  ..if section.source != none { (fit[from the pools of #section.source],) },
))

#let named(entrant) = fit({
  entrant.name
  if entrant.stopped { text(0.8em)[ (does not continue)] }
})

// The rows share the page's height between the two measures given. Where the
// smaller is not enough the pages share the rows evenly, and the line of who
// advances keeps to the page of the row above it (D4).
#let ranking(section, rows, tallest, smallest, columns, align, head, cells) = {
  let cut = section.advance
  let room = (
    page-height - heading-height(section) - header-height - spare - if cut != none { cut-height } else { 0mm }
  )
  let pages = calc.max(1, calc.ceil(rows.len() / calc.floor(room / smallest)))
  let share = calc.max(1, calc.ceil(rows.len() / pages))
  let line = calc.min(tallest, room / share)

  for (i, part) in rows.chunks(share).enumerate() {
    if i > 0 { pagebreak() }
    page-heading(section)
    let heights = (header-height,)
    let body = ()
    for (j, row) in part.enumerate() {
      let place = i * share + j + 1
      heights.push(line)
      body += cells(place, row, line)
      if place == cut {
        heights.push(cut-height)
        body.push(table.cell(
          colspan: columns.len(),
          align: center + horizon,
          stroke: (top: 1.5pt + black),
          text(10pt)[#cut of #rows.len() advance],
        ))
      }
    }
    table(
      columns: columns,
      rows: heights,
      inset: (x: 3pt, y: 0pt),
      stroke: none,
      align: (x, y) => horizon + align.at(x),
      table.header(..head.map(h => text(11pt, strong(h))), table.hline(stroke: 0.7pt + black)),
      ..body,
    )
  }
}

#let signed(n) = if n > 0 { "+" + str(n) } else if n < 0 { sym.minus + str(-n) } else { "0" }

#let fencer(place, row, line) = {
  let sized = text.with(line * 0.62)
  let figures = if row.figures == none { (sym.dash.en, sym.dash.en, none, none, none, none) } else {
    let (v, m, ts, tr) = row.figures
    ([*#v* / *#m*], strong(signed(ts - tr)), "=", str(ts), sym.minus, str(tr))
  }
  ([#place.], named(row), if row.club != none { fit(row.club) }, ..figures).map(sized)
}

#let average(figure) = {
  let hundredths = str(calc.round(figure * 100))
  let whole = hundredths.slice(0, -2)
  let rest = hundredths.slice(-2)
  whole + "." + if rest.last() == "0" { rest.first() } else { rest }
}

// two lines: the team, and the members its average comes from
#let team(place, row, line) = {
  let lines(side, first, second) = grid(
    columns: 1fr,
    rows: (line * 0.55, line * 0.4),
    align: side + horizon,
    text(line * 0.4, first), text(line * 0.28, second),
  )
  let members = row.members.map(((at, name)) => str(at) + " " + name).join(", ")
  (
    lines(right, [#place.], none),
    lines(left, strong(named(row)), fit(members)),
    lines(right, strong(if row.figure == none { sym.dash.en } else { average(row.figure) }), none),
  )
}

#for (i, section) in data.sections.enumerate() {
  if i > 0 { pagebreak() }
  if section.teams.len() > 0 {
    ranking(
      section, section.teams, 14mm, 11mm,
      (12mm, 1fr, 25mm), (right, left, right),
      ("No.", "Team", "Average"), team,
    )
  } else {
    ranking(
      section, section.fencers, 8mm, 6mm,
      (12mm, 1fr, 1.2fr, 17mm, 14mm, 5mm, 9mm, 5mm, 9mm),
      (right, left, left, center, right, center, right, center, right),
      ("No.", "Fencer", "Club", "Wins", "Index", "", "TS", "", "TR"), fencer,
    )
  }
}
