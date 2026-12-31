// What the pools' prints share: the page's measure and a line that fits it.

#let margin = 12.5mm
#let page-height = 297mm - 2 * margin

// One line, set smaller where it is wider than its place, never cut
#let fit(body) = layout(place => {
  let line = box(body)
  let width = measure(line).width
  if width <= place.width { line } else {
    // a hair under, so rounding never wraps it
    let ratio = place.width / width * 99%
    box(width: place.width, scale(ratio, origin: left + horizon, reflow: true, line))
  }
})
