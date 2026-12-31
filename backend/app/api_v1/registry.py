"""Every console route, classified (spec public-api, Every console route is
classified; design add-public-api-v1 D7), and every v1 operation's permission.

`CONSOLE_ROUTES` records each `(method, path)` the root application serves
outside `/api/v1` as offered by a named v1 operation or withheld with a reason.
`tests/api_v1/test_registry.py` fails on a route without a record and on a
record without a route, so a new console route forces the question "does the
API need this?".

`OPERATIONS` is each v1 operation's area and level, which its route hands to
`api_principal` and states in its documentation. It lives beside the
classification so that the two cannot disagree.
"""

import enum
from dataclasses import dataclass

from app.models import TokenArea, TokenLevel


@dataclass(frozen=True)
class Offered:
    """The console route a v1 operation stands for."""

    operation: str


@dataclass(frozen=True)
class Withheld:
    """A console route v1 does not offer, and why."""

    reason: str


SETUP_READ = (TokenArea.SETUP, TokenLevel.READ)
SETUP_WRITE = (TokenArea.SETUP, TokenLevel.WRITE)
DATA_READ = (TokenArea.DATA, TokenLevel.READ)
DATA_WRITE = (TokenArea.DATA, TokenLevel.WRITE)

OPERATIONS: dict[str, tuple[TokenArea, TokenLevel]] = {
    # setup
    "list_tournaments": SETUP_READ,
    "create_tournament": SETUP_WRITE,
    "read_tournament": SETUP_READ,
    "update_tournament": SETUP_WRITE,
    "read_features": SETUP_READ,
    "update_features": SETUP_WRITE,
    "set_mode": SETUP_WRITE,
    "set_discipline_exclusions": SETUP_WRITE,
    "add_discipline": SETUP_WRITE,
    "update_discipline": SETUP_WRITE,
    "delete_discipline": SETUP_WRITE,
    "add_extra_item": SETUP_WRITE,
    "update_extra_item": SETUP_WRITE,
    "delete_extra_item": SETUP_WRITE,
    "list_discount_codes": SETUP_READ,
    "create_discount_code": SETUP_WRITE,
    "update_discount_code": SETUP_WRITE,
    "delete_discount_code": SETUP_WRITE,
    "read_discipline_taxonomy": SETUP_READ,
    "read_setup_suggestions": SETUP_READ,
    # fencer data
    "list_fencers": DATA_READ,
    "list_export_tables": DATA_READ,
    "read_export_table": DATA_READ,
    "read_export_summary": DATA_READ,
    "read_export_revenue": DATA_READ,
    "download_export_json": DATA_READ,
    "download_roster": DATA_READ,
    "upload_import": DATA_WRITE,
    "read_import_status": DATA_READ,
    "start_matching": DATA_WRITE,
    "start_dedup": DATA_WRITE,
    "list_dedup_groups": DATA_READ,
    "decide_dedup_group": DATA_WRITE,
    "read_issue_preview": DATA_READ,
    "issue_registrations": DATA_WRITE,
    "list_operations": DATA_READ,
    "read_operation": DATA_READ,
    "list_rules": DATA_READ,
    "create_rule": DATA_WRITE,
    "update_rule": DATA_WRITE,
    "delete_rule": DATA_WRITE,
    "read_rule_journal": DATA_READ,
    "list_transactions": DATA_READ,
    "list_credited_payments": DATA_READ,
    "list_uncredited_payments": DATA_READ,
    "list_order_lines": DATA_READ,
    "list_discount_code_redemptions": DATA_READ,
}


class Effect(enum.Enum):
    """What calling an MCP tool does, which its annotations state (design
    add-organizer-mcp D5)."""

    READ = "read"
    """Reads and changes nothing."""
    WRITE = "write"
    """Adds or starts something; changes nothing already there."""
    UPDATE = "update"
    """Sets the values given; calling it again with them changes nothing more."""
    DESTRUCTIVE = "destructive"
    """Deletes, or decides about people (spec organizer-mcp, Reads, writes and
    decisions about people are told apart). The agent proposes first."""
    FILE = "file"
    """Answers the address and a `curl` command; the agent's shell does the rest
    (design add-organizer-mcp D6)."""


@dataclass(frozen=True)
class Tool:
    """The MCP tool that stands for a v1 operation."""

    name: str
    effect: Effect


@dataclass(frozen=True)
class NoTool:
    """A v1 operation the MCP server does not offer, and why."""

    reason: str


R, W, U, D, F = Effect.READ, Effect.WRITE, Effect.UPDATE, Effect.DESTRUCTIVE, Effect.FILE

# Every v1 operation's MCP tool, or why it has none (spec organizer-mcp, A tool
# stands for one v1 operation and does nothing else). `tests/mcp_server/
# test_mcp_registry.py` fails on an operation without an entry, on an entry
# without an operation, and on a tool the server lists without an entry here.
MCP_TOOLS: dict[str, Tool | NoTool] = {
    # setup
    "list_tournaments": Tool("list_tournaments", R),
    "create_tournament": Tool("create_draft", W),
    "read_tournament": Tool("get_setup", R),
    "update_tournament": Tool("update_tournament", U),
    "read_features": Tool("get_features", R),
    "update_features": Tool("update_features", U),
    "set_mode": Tool("set_mode", U),
    "set_discipline_exclusions": Tool("set_discipline_exclusions", U),
    "add_discipline": Tool("add_discipline", W),
    "update_discipline": Tool("update_discipline", U),
    "delete_discipline": Tool("delete_discipline", D),
    "add_extra_item": Tool("add_extra_item", W),
    "update_extra_item": Tool("update_extra_item", U),
    "delete_extra_item": Tool("delete_extra_item", D),
    "list_discount_codes": Tool("list_discount_codes", R),
    "create_discount_code": Tool("add_discount_code", W),
    "update_discount_code": Tool("replace_discount_code", U),
    "delete_discount_code": Tool("delete_discount_code", D),
    "read_discipline_taxonomy": Tool("get_discipline_taxonomy", R),
    "read_setup_suggestions": Tool("get_setup_suggestions", R),
    # fencer data
    "list_fencers": Tool("list_fencers", R),
    "list_export_tables": Tool("list_export_tables", R),
    "read_export_table": Tool("get_export_table", R),
    "read_export_summary": Tool("get_export_summary", R),
    "read_export_revenue": Tool("get_export_revenue", R),
    "download_export_json": Tool("export_json", F),
    "download_roster": Tool("export_roster", F),
    "upload_import": Tool("upload_import", F),
    "read_import_status": Tool("get_import_status", R),
    "start_matching": Tool("start_matching", W),
    "start_dedup": Tool("start_deduplication", W),
    "list_dedup_groups": Tool("list_duplicate_groups", R),
    "decide_dedup_group": Tool("decide_duplicate_group", D),
    "read_issue_preview": Tool("preview_issue", R),
    "issue_registrations": Tool("issue_registrations", D),
    "list_operations": Tool("list_operations", R),
    "read_operation": Tool("get_operation", R),
    "list_rules": Tool("list_rules", R),
    "create_rule": Tool("add_rule", D),
    "update_rule": Tool("update_rule", D),
    "delete_rule": Tool("delete_rule", D),
    "read_rule_journal": Tool("get_rule_journal", R),
    "list_transactions": Tool("list_transactions", R),
    "list_credited_payments": Tool("list_credited_payments", R),
    "list_uncredited_payments": Tool("list_uncredited_payments", R),
    "list_order_lines": Tool("list_order_lines", R),
    "list_discount_code_redemptions": Tool("list_discount_code_redemptions", R),
}

# the reasons, each stated once
HEALTH = Withheld("a liveness probe for the deployment, not an organizer's operation")
SIGN_IN = Withheld("signing up and signing in: a person at a browser")
ACCOUNT = Withheld("an account operation: stays in the browser (spec public-api)")
TOKENS = Withheld("managing tokens needs the password and stays in the browser")
ADMIN = Withheld("administration of the deployment, not of a tournament")
FENCER = Withheld("a fencer-facing operation: v1 is the organizer's API")
PUBLIC = Withheld("a public read that needs no account; the public pages serve it")
PUBLICATION = Withheld("publishing, cancelling or deleting a tournament stays human")
OWNERSHIP = Withheld("ownership and the organizer team stay in the browser")
FIO_TOKEN = Withheld("the bank feed token stays in the browser")
CONTACT_EMAIL = Withheld("the contact address is confirmed from a mailbox, by a person")
MAIL = Withheld("message texts are personal correspondence and stay in the browser")
IMAGES = Withheld("logo and cover photo upload stays in the browser")
SHEETS = Withheld("Google Sheets export is not offered in v1")
EXPORT_PDF = Withheld("composed by the console from every table; v1 prints each list by itself")
FENCING_TIME = Withheld("the Fencing Time file is not offered in v1 yet")
CLEAR_IMPORT = Withheld("clearing an import is irreversible and stays in the browser")
PAYMENT_WRITE = Withheld("writing payments and settling registrations stays in the browser")
RESTORE = Withheld("restoring an export is recovery work for an administrator")
QUEUE = Withheld("seating and queue decisions write registrations; not offered in v1 yet")
TEAMS = Withheld("team rosters and cancellations write registrations; not offered in v1 yet")
HAND_ENTRY = Withheld("hand entry of a registration is not offered in v1 yet")
BOARD = Withheld("Board, the results module, is not offered in v1 yet")
FLOOR = Withheld("Floor, the tournament-day module, is not offered in v1 yet")
SHEET_CODE = Withheld("a pool sheet's printed code opens it, for a phone at the piste")
HR_DEPLOYMENT = Withheld("the HEMA Ratings index belongs to the deployment, not a tournament")
RATINGS = Withheld("ratings snapshots are not offered in v1 yet")
CONSOLE_VIEW = Withheld("a console screen's own view; v1 offers its data elsewhere")
PREVIEW = Withheld("a link preview for chat services, served to their crawlers")

_T = "/api/tournaments/{slug}"

CONSOLE_ROUTES: dict[tuple[str, str], Offered | Withheld] = {
    ("GET", "/api/health"): HEALTH,
    # auth
    ("POST", "/api/auth/signup"): SIGN_IN,
    ("POST", "/api/auth/verify"): SIGN_IN,
    ("POST", "/api/auth/resend-verification"): SIGN_IN,
    ("POST", "/api/auth/guest-check"): SIGN_IN,
    ("POST", "/api/auth/login"): SIGN_IN,
    ("POST", "/api/auth/password-reset"): SIGN_IN,
    ("POST", "/api/auth/password-reset/inspect"): SIGN_IN,
    ("POST", "/api/auth/password-reset/confirm"): SIGN_IN,
    # HEMA Ratings index
    ("GET", "/api/hr/search"): PUBLIC,
    ("GET", "/api/hr/nationalities"): PUBLIC,
    ("GET", "/api/hr/clubs"): PUBLIC,
    ("GET", "/api/hr/status"): HR_DEPLOYMENT,
    ("POST", "/api/hr/refresh"): HR_DEPLOYMENT,
    # account
    ("GET", "/api/account"): ACCOUNT,
    ("PATCH", "/api/account"): ACCOUNT,
    ("POST", "/api/account/organizer-terms"): ACCOUNT,
    ("GET", "/api/account/deletion"): ACCOUNT,
    ("POST", "/api/account/deletion"): ACCOUNT,
    ("POST", "/api/account/deletion/withdraw"): ACCOUNT,
    ("GET", "/api/account/export"): ACCOUNT,
    ("POST", "/api/account/password"): ACCOUNT,
    ("POST", "/api/account/email"): ACCOUNT,
    ("POST", "/api/account/email/inspect"): ACCOUNT,
    ("POST", "/api/account/email/confirm"): ACCOUNT,
    ("POST", "/api/account/hr-binding"): ACCOUNT,
    ("POST", "/api/account/plea"): ACCOUNT,
    ("POST", "/api/account/plea/cancel"): ACCOUNT,
    ("GET", "/api/account/plea"): ACCOUNT,
    ("GET", "/api/account/tokens"): TOKENS,
    ("POST", "/api/account/tokens"): TOKENS,
    ("POST", "/api/account/tokens/{token_id}/revoke"): TOKENS,
    # admin
    ("GET", "/api/admin/accounts"): ADMIN,
    ("PATCH", "/api/admin/accounts/{fencer_id}/role"): ADMIN,
    ("POST", "/api/admin/accounts/{fencer_id}/hr-unbind"): ADMIN,
    ("GET", "/api/admin/deletions"): ADMIN,
    ("POST", "/api/admin/accounts/{fencer_id}/erase-identity"): ADMIN,
    ("GET", "/api/admin/pleas"): ADMIN,
    ("POST", "/api/admin/pleas/{plea_id}/grant"): ADMIN,
    ("POST", "/api/admin/pleas/{plea_id}/deny"): ADMIN,
    ("GET", "/api/admin/tournaments"): ADMIN,
    ("DELETE", "/api/admin/tournaments/{slug}"): ADMIN,
    # tournaments: listings and setup
    ("POST", "/api/tournaments"): Offered("create_tournament"),
    ("GET", "/api/tournaments"): Offered("list_tournaments"),
    ("GET", "/api/tournaments/open"): PUBLIC,
    ("GET", "/api/tournaments/held"): PUBLIC,
    ("GET", "/api/tournaments/mine"): FENCER,
    ("GET", "/api/tournaments/suggestions"): Offered("read_setup_suggestions"),
    ("GET", _T): Offered("read_tournament"),
    ("GET", f"{_T}/public"): PUBLIC,
    ("PATCH", _T): Offered("update_tournament"),
    ("PUT", f"{_T}/fio-token"): FIO_TOKEN,
    ("DELETE", f"{_T}/fio-token"): FIO_TOKEN,
    ("GET", f"{_T}/contact-email"): CONTACT_EMAIL,
    ("PUT", f"{_T}/contact-email"): CONTACT_EMAIL,
    ("DELETE", f"{_T}/contact-email"): CONTACT_EMAIL,
    ("POST", "/api/contact-email/inspect"): CONTACT_EMAIL,
    ("POST", "/api/contact-email/confirm"): CONTACT_EMAIL,
    ("GET", f"{_T}/features"): Offered("read_features"),
    ("PATCH", f"{_T}/features"): Offered("update_features"),
    ("PUT", f"{_T}/discipline-exclusions"): Offered("set_discipline_exclusions"),
    ("PATCH", f"{_T}/registrations-kept-by"): Offered("set_mode"),
    ("POST", f"{_T}/logo"): IMAGES,
    ("DELETE", f"{_T}/logo"): IMAGES,
    ("GET", f"{_T}/logo"): PUBLIC,
    ("POST", f"{_T}/cover-photo"): IMAGES,
    ("DELETE", f"{_T}/cover-photo"): IMAGES,
    ("GET", f"{_T}/cover-photo"): PUBLIC,
    ("POST", f"{_T}/disciplines"): Offered("add_discipline"),
    ("PATCH", f"{_T}/disciplines/{{discipline_slug}}"): Offered("update_discipline"),
    ("DELETE", f"{_T}/disciplines/{{discipline_slug}}"): Offered("delete_discipline"),
    ("POST", f"{_T}/extra-items"): Offered("add_extra_item"),
    ("PATCH", f"{_T}/extra-items/{{item_id}}"): Offered("update_extra_item"),
    ("DELETE", f"{_T}/extra-items/{{item_id}}"): Offered("delete_extra_item"),
    ("GET", f"{_T}/team"): OWNERSHIP,
    ("POST", f"{_T}/team"): OWNERSHIP,
    ("DELETE", f"{_T}/team/{{fencer_id}}"): OWNERSHIP,
    ("POST", f"{_T}/transfer-ownership"): OWNERSHIP,
    ("POST", f"{_T}/assign-owner"): OWNERSHIP,
    ("POST", f"{_T}/cancel"): PUBLICATION,
    ("POST", f"{_T}/publish"): PUBLICATION,
    ("DELETE", _T): PUBLICATION,
    # teams and the queue
    ("GET", f"{_T}/teams"): TEAMS,
    ("PUT", f"{_T}/teams/{{team_id}}/roster"): TEAMS,
    ("POST", f"{_T}/teams/{{team_id}}/cancel"): TEAMS,
    ("GET", f"{_T}/queue"): QUEUE,
    ("GET", f"{_T}/queue/teams/{{discipline_slug}}"): QUEUE,
    ("GET", f"{_T}/queue/teams/{{discipline_slug}}/lapsed"): QUEUE,
    ("POST", f"{_T}/settle-seating"): QUEUE,
    # fencer-facing
    ("GET", f"{_T}/availability"): PUBLIC,
    ("GET", f"{_T}/item-availability"): PUBLIC,
    ("GET", f"{_T}/entrants"): PUBLIC,
    ("POST", f"{_T}/price-preview"): FENCER,
    ("POST", f"{_T}/price-preview/code"): FENCER,
    ("POST", f"{_T}/register"): FENCER,
    ("GET", f"{_T}/my-registration"): FENCER,
    ("POST", f"{_T}/my-registration/amend"): FENCER,
    ("POST", f"{_T}/my-registration/price-preview"): FENCER,
    ("POST", f"{_T}/my-registration/amend/preview"): FENCER,
    ("GET", f"{_T}/my-registration/payment"): FENCER,
    ("POST", f"{_T}/my-registration/cancel"): FENCER,
    ("PUT", f"{_T}/my-registration/teams/{{team_id}}/roster"): FENCER,
    ("POST", f"{_T}/guest-register"): FENCER,
    # an organizer's acts on one registration
    ("POST", f"{_T}/registrations/{{registration_id}}/cancel"): QUEUE,
    ("POST", f"{_T}/registrations/{{registration_id}}/manage-link"): QUEUE,
    ("POST", f"{_T}/registrations/{{registration_id}}/settled"): PAYMENT_WRITE,
    ("POST", f"{_T}/registrations/{{registration_id}}/admit/{{discipline_slug}}"): QUEUE,
    (
        "POST",
        f"{_T}/registrations/{{registration_id}}/return-to-queue/{{discipline_slug}}",
    ): QUEUE,
    ("POST", f"{_T}/registrations/{{registration_id}}/teams/{{team_id}}/admit"): QUEUE,
    (
        "POST",
        f"{_T}/registrations/{{registration_id}}/teams/{{team_id}}/return-to-waitlist",
    ): QUEUE,
    # payments
    ("POST", f"{_T}/payments/import-statement"): PAYMENT_WRITE,
    ("POST", f"{_T}/payments/fio-poll"): PAYMENT_WRITE,
    ("POST", f"{_T}/payments/process"): PAYMENT_WRITE,
    ("POST", f"{_T}/payments/link"): PAYMENT_WRITE,
    ("POST", f"{_T}/payments/likely/{{transaction_id}}/confirm"): PAYMENT_WRITE,
    ("POST", f"{_T}/payments/likely/{{transaction_id}}/reject"): PAYMENT_WRITE,
    ("GET", f"{_T}/payments/transactions/{{transaction_id}}/roster"): CONSOLE_VIEW,
    ("GET", f"{_T}/payments/order-lines"): Offered("list_order_lines"),
    ("GET", f"{_T}/payments/resettle"): PAYMENT_WRITE,
    ("POST", f"{_T}/payments/resettle"): PAYMENT_WRITE,
    ("GET", f"{_T}/payments/clear"): PAYMENT_WRITE,
    ("DELETE", f"{_T}/payments"): PAYMENT_WRITE,
    ("GET", f"{_T}/payments/expired-holding"): CONSOLE_VIEW,
    ("GET", f"{_T}/payments/transactions"): Offered("list_transactions"),
    ("POST", f"{_T}/payments/transactions/{{transaction_id}}/reinstate"): PAYMENT_WRITE,
    ("GET", f"{_T}/payments/credited"): Offered("list_credited_payments"),
    ("GET", f"{_T}/payments/uncredited"): Offered("list_uncredited_payments"),
    ("GET", f"{_T}/payments/transactions/{{transaction_id}}/reversal"): PAYMENT_WRITE,
    ("POST", f"{_T}/payments/transactions/{{transaction_id}}/reverse"): PAYMENT_WRITE,
    ("POST", f"{_T}/payments/transactions/{{transaction_id}}/mark-for-refund"): PAYMENT_WRITE,
    ("POST", f"{_T}/payments/manual"): PAYMENT_WRITE,
    ("DELETE", f"{_T}/payments/manual/{{payment_id}}"): PAYMENT_WRITE,
    # messages sent about registrations
    ("GET", f"{_T}/mail"): MAIL,
    ("GET", f"{_T}/mail/{{message_id}}"): MAIL,
    # rules and the fencer list
    ("GET", f"{_T}/rules"): Offered("list_rules"),
    ("POST", f"{_T}/rules"): Offered("create_rule"),
    ("PATCH", f"{_T}/rules/{{rule_id}}"): Offered("update_rule"),
    ("DELETE", f"{_T}/rules/{{rule_id}}"): Offered("delete_rule"),
    ("GET", f"{_T}/rules/journal"): Offered("read_rule_journal"),
    ("GET", f"{_T}/sheet"): Offered("list_fencers"),
    # Board
    ("GET", f"{_T}/board"): BOARD,
    ("GET", f"{_T}/board/{{discipline}}/replacing"): BOARD,
    ("POST", f"{_T}/board/{{discipline}}/roster"): BOARD,
    ("POST", f"{_T}/board/preview"): BOARD,
    ("POST", f"{_T}/board/{{discipline}}/table"): BOARD,
    ("POST", f"{_T}/board/fencing-time/preview"): BOARD,
    ("POST", f"{_T}/board/{{discipline}}/fencing-time"): BOARD,
    ("POST", f"{_T}/board/{{discipline}}/order"): BOARD,
    ("POST", f"{_T}/board/{{discipline}}/drop-order"): BOARD,
    ("POST", f"{_T}/board/persons"): BOARD,
    ("DELETE", f"{_T}/board/rules/{{rule_id}}"): BOARD,
    ("GET", f"{_T}/board/journal"): BOARD,
    ("POST", f"{_T}/board/{{discipline}}/publish"): BOARD,
    ("POST", f"{_T}/board/{{discipline}}/withdraw"): BOARD,
    ("POST", f"{_T}/board/{{discipline}}/results.pdf"): BOARD,
    ("POST", f"{_T}/board/{{discipline}}/results.png"): BOARD,
    ("POST", f"{_T}/board/results.xlsx"): BOARD,
    ("GET", f"{_T}/board/results.json"): BOARD,
    ("GET", f"{_T}/results"): PUBLIC,
    ("GET", f"{_T}/results.csv"): PUBLIC,
    # floor, the tournament day
    ("GET", f"{_T}/floor/roster"): FLOOR,
    ("GET", f"{_T}/floor/setup"): FLOOR,
    ("PUT", f"{_T}/floor/setup/scope"): FLOOR,
    ("PUT", f"{_T}/floor/setup/days"): FLOOR,
    ("PUT", f"{_T}/floor/setup/pistes"): FLOOR,
    ("PUT", f"{_T}/floor/setup/formats"): FLOOR,
    ("PUT", f"{_T}/floor/setup/officials"): FLOOR,
    ("PUT", f"{_T}/floor/setup/params"): FLOOR,
    ("PUT", f"{_T}/floor/setup/preferences"): FLOOR,
    ("GET", f"{_T}/floor/summary"): FLOOR,
    ("GET", f"{_T}/floor/plan"): FLOOR,
    ("GET", f"{_T}/floor/plan/skeleton"): FLOOR,
    ("PUT", f"{_T}/floor/plan/skeleton"): FLOOR,
    ("POST", f"{_T}/floor/plan/variants"): FLOOR,
    ("POST", f"{_T}/floor/plan/choose"): FLOOR,
    ("POST", f"{_T}/floor/plan/publish"): FLOOR,
    ("POST", f"{_T}/floor/plan/replan"): FLOOR,
    ("POST", f"{_T}/floor/plan/pins"): FLOOR,
    ("DELETE", f"{_T}/floor/plan/pins/{{pin_id}}"): FLOOR,
    ("GET", f"{_T}/floor/checkin"): FLOOR,
    ("POST", f"{_T}/floor/checkin/arrivals"): FLOOR,
    ("DELETE", f"{_T}/floor/checkin/arrivals/{{person_key}}"): FLOOR,
    ("POST", f"{_T}/floor/checkin/withdrawals"): FLOOR,
    ("DELETE", f"{_T}/floor/checkin/withdrawals/{{entry_key}}"): FLOOR,
    ("GET", f"{_T}/floor/checkin/{{discipline_id}}/close"): FLOOR,
    ("POST", f"{_T}/floor/checkin/{{discipline_id}}/close"): FLOOR,
    ("GET", f"{_T}/floor/checkin/{{discipline_id}}/reopen"): FLOOR,
    ("POST", f"{_T}/floor/checkin/{{discipline_id}}/reopen"): FLOOR,
    ("GET", f"{_T}/floor/today"): FLOOR,
    ("GET", f"{_T}/floor/pools/{{discipline_id}}"): FLOOR,
    ("POST", f"{_T}/floor/pools/{{discipline_id}}/draw"): FLOOR,
    ("POST", f"{_T}/floor/pools/{{discipline_id}}/swap"): FLOOR,
    ("POST", f"{_T}/floor/pools/{{discipline_id}}/swap-pools"): FLOOR,
    ("POST", f"{_T}/floor/pools/{{discipline_id}}/reset"): FLOOR,
    ("POST", f"{_T}/floor/pools/{{discipline_id}}/announce"): FLOOR,
    ("GET", f"{_T}/floor/pools/{{discipline_id}}/reopen"): FLOOR,
    ("POST", f"{_T}/floor/pools/{{discipline_id}}/reopen"): FLOOR,
    ("PUT", f"{_T}/floor/pools/bouts/{{bout_id}}"): FLOOR,
    ("PUT", f"{_T}/floor/pools/{{discipline_id}}/sheet"): FLOOR,
    ("DELETE", f"{_T}/floor/pools/{{discipline_id}}/readings/{{token}}"): FLOOR,
    ("PUT", f"{_T}/floor/pools/{{discipline_id}}/stopped/{{entrant_key}}"): FLOOR,
    ("DELETE", f"{_T}/floor/pools/{{discipline_id}}/stopped/{{entrant_key}}"): FLOOR,
    ("PUT", f"{_T}/floor/pools/{{discipline_id}}/advance"): FLOOR,
    ("POST", f"{_T}/floor/pools/{{discipline_id}}/close"): FLOOR,
    ("POST", f"{_T}/floor/pools/{{discipline_id}}/reopen-pools"): FLOOR,
    ("GET", f"{_T}/floor/pools/{{discipline_id}}/ranking.pdf"): FLOOR,
    ("GET", f"{_T}/floor/pools/{{discipline_id}}/sheets"): FLOOR,
    ("GET", f"{_T}/floor/pools/{{discipline_id}}/sheets/{{number}}"): FLOOR,
    ("GET", f"{_T}/floor/bracket/{{discipline_id}}"): FLOOR,
    ("POST", f"{_T}/floor/bracket/{{discipline_id}}/confirm"): FLOOR,
    ("POST", f"{_T}/floor/bracket/{{discipline_id}}/reopen"): FLOOR,
    ("PUT", f"{_T}/floor/bracket/{{discipline_id}}/bouts/{{bout_id}}"): FLOOR,
    ("DELETE", f"{_T}/floor/bracket/{{discipline_id}}/bouts/{{bout_id}}/result"): FLOOR,
    ("GET", f"{_T}/floor/bracket/{{discipline_id}}/sheet"): FLOOR,
    ("GET", f"{_T}/floor/officials"): FLOOR,
    ("POST", f"{_T}/floor/officials/run"): FLOOR,
    ("PUT", f"{_T}/floor/officials/seats/{{seat_id}}"): FLOOR,
    ("POST", f"{_T}/floor/officials/swap"): FLOOR,
    ("GET", f"{_T}/floor/officials/print/{{kind}}/{{subject_id}}"): FLOOR,
    ("GET", f"{_T}/floor/results"): FLOOR,
    ("GET", f"{_T}/floor/results/{{discipline_id}}/{{fmt}}"): FLOOR,
    ("GET", f"{_T}/floor/public"): PUBLIC,
    ("GET", "/api/floor/sheet"): SHEET_CODE,
    ("POST", "/api/floor/sheet"): SHEET_CODE,
    ("GET", f"{_T}/floor/public/program"): PUBLIC,
    ("GET", f"{_T}/floor/public/itinerary"): FENCER,
    ("GET", f"{_T}/floor/sheet/{{discipline_id}}"): FLOOR,
    ("PUT", f"{_T}/floor/sheet/cells"): FLOOR,
    ("POST", f"{_T}/floor/sheet/{{discipline_id}}/entries"): FLOOR,
    ("DELETE", f"{_T}/floor/sheet/{{discipline_id}}/entries/{{person_key}}"): FLOOR,
    ("POST", f"{_T}/floor/sheet/{{discipline_id}}/teams"): FLOOR,
    ("PUT", f"{_T}/floor/sheet/{{discipline_id}}/teams/{{team_key}}"): FLOOR,
    ("DELETE", f"{_T}/floor/sheet/{{discipline_id}}/teams/{{team_key}}"): FLOOR,
    ("POST", f"{_T}/floor/sheet/{{discipline_id}}/ratings"): FLOOR,
    # import
    ("POST", f"{_T}/import"): Offered("upload_import"),
    ("DELETE", f"{_T}/import"): CLEAR_IMPORT,
    ("POST", f"{_T}/import/match"): Offered("start_matching"),
    ("POST", f"{_T}/import/dedup"): Offered("start_dedup"),
    ("GET", f"{_T}/import/dedup/groups"): Offered("list_dedup_groups"),
    ("GET", f"{_T}/import/issue"): Offered("read_issue_preview"),
    ("POST", f"{_T}/import/issue"): Offered("issue_registrations"),
    ("POST", f"{_T}/import/dedup/decide"): Offered("decide_dedup_group"),
    ("GET", f"{_T}/import/status"): Offered("read_import_status"),
    ("GET", f"{_T}/operations"): Offered("list_operations"),
    ("POST", f"{_T}/manual-rows"): HAND_ENTRY,
    # discount codes
    ("GET", f"{_T}/discount-codes"): Offered("list_discount_codes"),
    ("POST", f"{_T}/discount-codes"): Offered("create_discount_code"),
    ("PUT", f"{_T}/discount-codes/{{code_id}}"): Offered("update_discount_code"),
    ("DELETE", f"{_T}/discount-codes/{{code_id}}"): Offered("delete_discount_code"),
    ("GET", f"{_T}/discount-codes/redemptions"): Offered("list_discount_code_redemptions"),
    # export
    ("GET", f"{_T}/export/json"): Offered("download_export_json"),
    ("GET", f"{_T}/export/tables"): Offered("list_export_tables"),
    ("GET", f"{_T}/export/table"): Offered("read_export_table"),
    ("GET", f"{_T}/export/summary"): Offered("read_export_summary"),
    ("GET", f"{_T}/export/revenue"): Offered("read_export_revenue"),
    ("POST", f"{_T}/export/roster.{{fmt}}"): Offered("download_roster"),
    ("POST", f"{_T}/export/tables.pdf"): EXPORT_PDF,
    ("GET", f"{_T}/export/fencing-time"): FENCING_TIME,
    ("POST", f"{_T}/export/fencing-time"): FENCING_TIME,
    ("GET", f"{_T}/export/sheet-config"): SHEETS,
    ("POST", f"{_T}/export/sheet"): SHEETS,
    ("POST", "/api/tournaments/restore"): RESTORE,
    # ratings
    ("POST", f"{_T}/ratings/snapshot"): RATINGS,
    ("GET", f"{_T}/ratings"): RATINGS,
    ("GET", "/api/taxonomy/disciplines"): Offered("read_discipline_taxonomy"),
    # link previews
    ("GET", f"{_T}/preview"): PREVIEW,
    ("GET", f"{_T}/preview.{{image_format}}"): PREVIEW,
    ("GET", f"{_T}/results-preview"): PREVIEW,
    ("GET", f"{_T}/results-preview/{{discipline}}"): PREVIEW,
}
