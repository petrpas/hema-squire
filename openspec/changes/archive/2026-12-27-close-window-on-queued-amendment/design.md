# Design

The window is closed in `apply_amendment`, after the re-pricing, because the
fencer's amendment and the organizer's correction both pass through it. This is
what returning a placement to the queue and demotion already do.
