"""Board's API shapes."""

import datetime as dt
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.board.columns import Role


class EntryOut(BaseModel):
    key: str
    place: int | None
    shares: bool
    name: str
    source_name: str
    club: str | None
    nationality: str | None
    hr_id: int | None
    members: list[dict[str, Any]] | None
    # the rule that brought a hand-added row, so the row can be taken away
    added_by: int | None


class SourceOut(BaseModel):
    id: int
    kind: str
    label: str
    rows: int
    loaded_by: str
    loaded_at: datetime
    superseded_at: datetime | None


class DisciplineBoardOut(BaseModel):
    slug: str
    name: str
    team: bool
    # the current source only: a superseded one is kept for the export and
    # stated nowhere in the console (spec board-sources)
    source: SourceOut | None
    published: bool
    placed: list[EntryOut]
    unplaced: list[EntryOut]
    order_rules: int


class PersonOut(BaseModel):
    key: str
    team: bool
    source_names: list[str]
    disciplines: list[str]
    values: dict[str, list[Any]]
    corrected: list[str]
    # the live correction rules on this person, by field, for undoing one
    rules: dict[str, int]


class OrphanOut(BaseModel):
    rule_id: int
    key: str
    field: str
    value: Any


class BoardOut(BaseModel):
    disciplines: list[DisciplineBoardOut]
    persons: list[PersonOut]
    orphaned: list[OrphanOut]


class ReplacingOut(BaseModel):
    has_source: bool
    order_rules: int
    published: bool


class ColumnOut(BaseModel):
    header: str
    role: Role
    samples: list[str]


class PreviewOut(BaseModel):
    columns: list[ColumnOut]
    rows: int
    # a workbook's sheets in workbook order, and the one previewed; a CSV has none
    sheets: list[str] = []
    sheet: str | None = None


class FencingTimeRowOut(BaseModel):
    place: int | None
    name: str
    club: str | None
    nationality: str | None


class FencingTimeEventOut(BaseModel):
    guid: str
    # empty where the organizer gave the event no name of its own
    name: str
    # as Fencing Time writes them: Epee, Mixed
    weapon: str
    gender: str
    # the event's local time, as the file states it
    start: datetime | None
    fencers: int
    # why the event cannot be loaded; None where it can
    reason: Literal["team", "not_final"] | None
    # the first rows as they would load; none where the event cannot be
    samples: list[FencingTimeRowOut]


class FencingTimePreviewOut(BaseModel):
    events: list[FencingTimeEventOut]


class OrderIn(BaseModel):
    op: Literal["place", "share", "unplace", "add"]
    key: str | None = None
    position: int | None = Field(default=None, ge=1, le=10_000)
    on: bool | None = None
    name: str | None = Field(default=None, max_length=200)
    club: str | None = Field(default=None, max_length=200)
    nationality: str | None = Field(default=None, max_length=100)
    hr_id: int | None = Field(default=None, ge=1, le=10_000_000)


class PersonFieldIn(BaseModel):
    key: str = Field(max_length=500)
    field: Literal["name", "club", "nationality", "hr_id"]
    value: str | int | None = None


class DroppedOut(BaseModel):
    dropped: int


class JournalEntryOut(BaseModel):
    rule_id: int
    action: str
    actor: str
    at: datetime
    kind: str
    target: str
    payload: dict[str, Any]


class ResultEntryOut(BaseModel):
    place: int
    name: str
    club: str | None
    nationality: str | None
    # the country read from the nationality, ISO alpha-2, for the flag
    # (spec public-entrants, Nationality is stated as a flag)
    country: str | None
    hr_id: int | None
    members: list[dict[str, Any]] | None


class ResultDisciplineOut(BaseModel):
    slug: str
    name: str
    team: bool
    standing: list[ResultEntryOut]


class ResultsOut(BaseModel):
    disciplines: list[ResultDisciplineOut]


class ResultsPrintIn(BaseModel):
    """What the results printout is asked for beyond the standing it reads:
    only its language (spec results-print)."""

    english: bool = False


class ResultsImageOut(BaseModel):
    filename: str
    # the PNG's bytes, base64-encoded, so several images travel in one answer
    # and one press downloads them all (design add-results-print D7)
    data: str


class ResultsImagesOut(BaseModel):
    files: list[ResultsImageOut]


class ResultsFileMemberOut(BaseModel):
    name: str | None
    club: str | None
    nationality: str | None


class ResultsFileRowOut(BaseModel):
    place: int
    name: str
    club: str | None
    # the two-letter code, or as written where it names no known country
    nationality: str | None
    # null on a team discipline: a team has no HR identity of its own
    hr_id: int | None
    # null on an individual discipline, empty where a team's source named none
    members: list[ResultsFileMemberOut] | None


class ResultsFileDisciplineOut(BaseModel):
    slug: str
    name: str | None
    weapon: str
    gender: str
    material: str
    team: bool
    published: bool
    standing: list[ResultsFileRowOut]


class ResultsFileTournamentOut(BaseModel):
    slug: str
    name: str
    date: dt.date
    city: str | None


class ResultsFileOut(BaseModel):
    """The standings of every discipline with a placed row, for a reader who
    knows nothing of Squire (spec results-data-export). `version` is raised on
    any change that would break such a reader."""

    format: Literal["squire-results"] = "squire-results"
    version: Literal[1] = 1
    tournament: ResultsFileTournamentOut
    disciplines: list[ResultsFileDisciplineOut]
