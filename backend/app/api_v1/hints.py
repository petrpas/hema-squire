"""The one-line English hint beside every v1 refusal code (design
add-public-api-v1 D4). A code reachable through v1 without a line here fails
`tests/api_v1/test_hints.py`.

Written for the reader of a refusal, a script's author or an agent: what the
code means in Squire's terms and, where there is one, what to do about it.
"""

HINTS: dict[str, str] = {
    # ---------------------------------------------------------- credentials
    "not_authenticated": "Send `Authorization: Bearer <token>` with a personal access token.",
    "invalid_token": "The token is unknown, revoked or ended by a password or address change.",
    "token_expired": "The token has passed its expiry; make a new one on the Profile page.",
    "token_not_accepted": "This route does not take a personal access token; use /api/v1.",
    "unknown_account": "The account behind the credential no longer exists.",
    "rate_limited": "Too many requests with this token in the last minute; wait and retry.",
    "token_permission_missing": (
        "The token lacks the area and level in `params`; make one that grants them."
    ),
    "insufficient_role": "The account is not an organizer, so it cannot create tournaments.",
    "not_an_organizer": "The account is neither the tournament's owner nor on its team.",
    "organizer_terms_due": (
        "The owner must accept the current organizer data terms in the browser first."
    ),
    "not_tournament_owner": "Only the tournament's owner may do this.",
    "forbidden": "The request is not allowed for this account.",
    # ---------------------------------------------------------- generic
    "not_found": "Nothing answers at this address.",
    "method_not_allowed": "The address does not take this HTTP method.",
    "invalid": "The request is not valid; `params.message` says why.",
    "refused": "Squire refused the request; `params` carries the details.",
    "unknown_field": "The request names a field this operation does not take; check its spelling.",
    "bad_type": "The value has the wrong type; `params.type` names what was expected.",
    # ---------------------------------------------------------- field validation
    "required": "The field is required and may not be null.",
    "too_short": "The value is shorter than `params.min`.",
    "too_long": "The value is longer than `params.max`.",
    "out_of_range": "The value lies outside `params.min`..`params.max`.",
    "bad_pattern": "The value does not match `params.pattern`.",
    "bad_enum": "The value is not one of the allowed values in `params.expected`.",
    "bad_date": "The value is not a date in YYYY-MM-DD form.",
    "bad_email": "The value is not an e-mail address.",
    "not_a_number": "The value is not a number.",
    "must_be_whole": "The value must be a whole number.",
    "bad_url": "The value is not a web address.",
    "bad_link_scheme": "A link must start with http:// or https://.",
    "forbidden_characters": "The text holds characters Squire does not store, such as controls.",
    "unsupported_language": "Squire cannot write mail in this language.",
    "recorded_on_its_own_endpoint": "The bank feed token is set in the browser, not here.",
    "fixed_by_squire": "This value is fixed by Squire and cannot be set.",
    "no_registrations": "Name at least one registration.",
    "condition_needs_two_disciplines": "A condition must name at least two disciplines.",
    "condition_outside_selection": "The condition names a discipline that is not selected.",
    "return_to_not_relative": "The return address must be a path within Squire.",
    # ---------------------------------------------------------- tournaments
    "tournament_not_found": "No tournament has this slug, or the account cannot open it.",
    "slug_taken": "Another tournament already uses this slug; choose another.",
    "not_published": "The tournament is a draft; data work waits until it is published.",
    "already_published": "The tournament is already published.",
    "cancelled": "The tournament is cancelled.",
    "vs_series_exhausted": "Every variable-symbol series of `params.year` is taken.",
    "vs_series_taken": "Another tournament of that year already uses this series.",
    "vs_series_frozen": "The series cannot change once the tournament has a registration.",
    "mode_frozen": "The mode cannot change once the tournament is published.",
    "has_registrations": "The tournament has registrations, which this change would orphan.",
    "eur_credits_present": "EUR payments are credited; EUR cannot be turned off now.",
    "legacy_fixed_fees_block_eur": (
        "Clear the old fixed rental and afterparty fees before accepting EUR."
    ),
    "amendments_close_after_registration_closes": (
        "Changes must close on or before registration closes."
    ),
    "composition_deadline_after_tournament_date": (
        "The team composition deadline must fall on or before the tournament date."
    ),
    "opening_time_without_date": "An opening time needs an opening date.",
    "opening_time_does_not_exist": "That time does not exist on that day in the time zone.",
    "unknown_timezone": "The value is not an IANA time zone such as Europe/Prague.",
    "deposit_amount_required": "Deposit mode needs a positive deposit amount.",
    "deposit_amount_eur_required": "Deposit mode with EUR needs a positive EUR deposit too.",
    "qualification_criteria_required": "Open qualification needs the criteria written out.",
    "seating_already_settled": "Seating is already settled; the deadline cannot move.",
    "team_disciplines_off": "Turn on the teams feature before adding a team discipline.",
    "fio_token_key_missing": "The server holds no key to store a bank token.",
    "fio_token_rejected": "The bank refused the token.",
    "output_sheet_url_not_set": "The tournament names no spreadsheet to export to.",
    "sheets_not_configured": "The server holds no Google credentials.",
    "account_not_found": "No account has this address.",
    "already_organizer": "The account is already on the tournament's team.",
    "not_a_team_member": "The account is not on the tournament's team.",
    # ---------------------------------------------------------- disciplines and items
    "discipline_not_found": "The tournament has no discipline with this slug.",
    "discipline_slug_taken": "Another discipline of this tournament already uses this slug.",
    "discipline_slug_frozen": "The slug cannot change once a registration references it.",
    "discipline_kind_frozen": "Individual or team cannot change once a registration references it.",
    "discipline_name_required": "A discipline outside the taxonomy needs a name.",
    "discipline_referenced": "Registrations reference the discipline, so it cannot be deleted.",
    "invalid_classification": "Weapon, gender and material do not form a known discipline.",
    "team_discipline_not_found": "The tournament has no team discipline with this slug.",
    "team_not_found": "The tournament has no team with this id.",
    "member_not_on_roster": "That fencer is not on the team's roster.",
    "roster_over_maximum": "The roster would exceed the discipline's largest team size.",
    "exclusion_malformed": "Each pair must name two discipline slugs.",
    "exclusion_same_discipline": "A discipline cannot exclude itself.",
    "exclusion_team_discipline": "Only individual disciplines can exclude each other.",
    "exclusion_unknown_discipline": "A pair names a discipline the tournament does not have.",
    "extra_item_not_found": "The tournament has no extra item with this id.",
    "schedule_fields_not_allowed_for_item_category": (
        "Only seminars, the afterparty and other programme points take a time and place."
    ),
    "logo_not_an_image": "The file is not an image.",
    "logo_too_large": "The image is too large.",
    "no_logo": "The tournament has no logo.",
    "cover_photo_not_an_image": "The file is not an image.",
    "cover_photo_too_large": "The image is too large.",
    "cover_photo_missing": "Upload a cover photo before choosing the photo cover.",
    "no_cover_photo": "The tournament has no cover photo.",
    # ---------------------------------------------------------- discount codes
    "discount_code_not_found": "The tournament has no discount code with this id.",
    "code_taken": "Another discount code of this tournament has this text.",
    "code_in_use": "A registration carries the code, so its text and effect are fixed.",
    "below_uses": "The limit cannot fall below the uses already made, `params.min`.",
    "manual_tournament_takes_no_codes": "A tournament in manual mode takes no discount codes.",
    # ---------------------------------------------------------- import
    "import_needs_manual_mode": "Only a tournament in manual mode with disciplines takes a table.",
    "unsupported_format": "The file is not a table Squire reads (CSV or XLSX).",
    "operation_running": "Another operation of kind `params.kind` is running; wait for it.",
    "operation_not_found": (
        "No running or latest finished operation of the tournament has this id."
    ),
    "llm_not_configured": "The server has no language model for this step.",
    "credited_registrations": "Payments are credited to imported rows; resolve them first.",
    "unknown_group": "No deduplication group has this key; read the groups again.",
    "dedup_pending": "Decide every deduplication group before issuing.",
    "intake_issues_instead": "The tournament collects payments; payment intake issues instead.",
    # ---------------------------------------------------------- rules
    "rule_not_found": "The tournament has no live rule with this id.",
    "rule_kind_not_offered": "This rule kind is a payment write, which v1 does not offer.",
    "row_not_found": "The fencer list has no row with this key.",
    "unknown_rule_kind": "The rule kind is not one Squire knows.",
    "board_rule_elsewhere": "Board rules are made through Board, not here.",
    "row_has_registration": "The row holds a live registration; cancel it instead of deleting.",
    "payload_requires_field_and_value": "The payload needs `field` and `value`.",
    "payload_requires_discipline": "The payload needs `discipline`.",
    "payload_requires_discipline_and_rating": "The payload needs `discipline` and `rating`.",
    "field_is_not_amendable": "Only disciplines and weapon rentals are amended this way.",
    "disciplines_must_be_a_list": "The value must be a non-empty list of discipline slugs.",
    "rentals_must_be_a_list": "The value must be a list of rental items.",
    "unknown_discipline_slug": "A slug names no individual discipline of the tournament.",
    "rating_must_be_a_number_or_null": "A rating must be a number, or null to clear it.",
    "hr_id_must_be_a_whole_number": "A HEMA Ratings ID must be a whole number.",
    "no_registration_for_row": "The row has no registration to change.",
    "registration_not_live": "The registration is cancelled or expired.",
    "amendment_would_queue_paid": "The change would send a paid entry into the queue.",
    "substitute_name_required": "A substitute needs a name.",
    "substitute_email_required": "In automatic mode a substitute needs an e-mail address.",
    "substitute_email_malformed": "The substitute's e-mail address is malformed.",
    "substitute_already_registered": "The substitute is already registered.",
    "substitute_is_the_fencer_on_the_row": "The substitute is the fencer already on the row.",
    "row_is_deleted": "The row is deleted; restore it first.",
    "row_was_absorbed": "The row was merged into another; change that one.",
    # ---------------------------------------------------------- export
    "unknown_export_table": "The tournament exports no table with this kind and key.",
    "roster_width": "Each row needs 7 cells, 8 for a team discipline, or 6 for a category.",
    "roster_one_table": "State either `discipline` or `category`, and only one of them.",
    "repeated_export_table": "State each table once.",
    "roster_item": "The seminar category needs `item`, one of the table's `lists`; no other "
    "table takes it.",
    "nobody_to_export": "No individual discipline lists anyone to export.",
}
