"""The floor's tables (design add-floor-console D2, D3).

Every table is prefixed `floor_`. A reference to an office table is a string
foreign key (`"tournaments.id"`, `"disciplines.id"`), so nothing here imports
`app.models`. A person is referred to by the roster's opaque key string, with
no foreign key: a key names a replay row, not a table row.

`app.tournament_delete` removes these tables by their prefix, children first,
without importing this module.
"""

from datetime import date, datetime, time
from typing import TypedDict

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Time,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class FloorDay(Base):
    """One working window of the tournament, in its own timezone's wall clock."""

    __tablename__ = "floor_days"
    __table_args__ = (UniqueConstraint("tournament_id", "date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    date: Mapped[date] = mapped_column(Date)
    start: Mapped[time] = mapped_column(Time)
    # the day's hard ceiling (owner decision 2026-11-21: venue rental)
    end: Mapped[time] = mapped_column(Time)


class FloorSegment(Base):
    """One segment of a day's skeleton, in order (spec floor-day-skeleton).
    Durations are minutes; a window is wall-clock times the whole segment
    lies inside. A segment with no items is a ceremony or a break."""

    __tablename__ = "floor_segments"

    id: Mapped[int] = mapped_column(primary_key=True)
    day_id: Mapped[int] = mapped_column(ForeignKey("floor_days.id", ondelete="CASCADE"), index=True)
    ordinal: Mapped[int] = mapped_column(Integer)
    name: Mapped[str] = mapped_column(String(80))
    fixed_min: Mapped[int | None] = mapped_column(Integer)
    min_min: Mapped[int | None] = mapped_column(Integer)
    max_min: Mapped[int | None] = mapped_column(Integer)
    window_start: Mapped[time | None] = mapped_column(Time)
    window_end: Mapped[time | None] = mapped_column(Time)


class FloorSegmentLane(Base):
    """A lane of a segment (design add-day-skeleton D1): an undivided segment
    has exactly one, unnamed; a split one two or more, named."""

    __tablename__ = "floor_segment_lanes"

    id: Mapped[int] = mapped_column(primary_key=True)
    segment_id: Mapped[int] = mapped_column(
        ForeignKey("floor_segments.id", ondelete="CASCADE"), index=True
    )
    ordinal: Mapped[int] = mapped_column(Integer)
    name: Mapped[str | None] = mapped_column(String(80))


class FloorLanePiste(Base):
    """A piste a lane uses, as regular or as reserve."""

    __tablename__ = "floor_lane_pistes"

    lane_id: Mapped[int] = mapped_column(
        ForeignKey("floor_segment_lanes.id", ondelete="CASCADE"), primary_key=True
    )
    piste_id: Mapped[int] = mapped_column(ForeignKey("floor_pistes.id"), primary_key=True)
    reserve: Mapped[bool] = mapped_column(Boolean, default=False)


class FloorLaneItem(Base):
    """An item a lane may hold: a discipline's pools, elimination or finals."""

    __tablename__ = "floor_lane_items"

    lane_id: Mapped[int] = mapped_column(
        ForeignKey("floor_segment_lanes.id", ondelete="CASCADE"), primary_key=True
    )
    discipline_id: Mapped[int] = mapped_column(
        ForeignKey("disciplines.id", ondelete="CASCADE"), primary_key=True
    )
    # pools | elim | finals
    item: Mapped[str] = mapped_column(String(8), primary_key=True)


class FloorPiste(Base):
    __tablename__ = "floor_pistes"
    __table_args__ = (UniqueConstraint("tournament_id", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    # the display order
    ordinal: Mapped[int] = mapped_column(Integer)
    # a finals piste, whatever the discipline (spec floor-setup, Finals pistes)
    finals: Mapped[bool] = mapped_column(Boolean, default=False)


class FloorFormat(Base):
    """How one discipline is fought. Absent means the discipline is incomplete."""

    __tablename__ = "floor_formats"

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    # by id, never by slug; a discipline deleted in the office takes its format
    # with it, so the office's delete needs no knowledge of the floor
    discipline_id: Mapped[int] = mapped_column(
        ForeignKey("disciplines.id", ondelete="CASCADE"), unique=True
    )
    pool_min: Mapped[int] = mapped_column(Integer)
    pool_max: Mapped[int] = mapped_column(Integer)
    # how many advance; NULL is "all", the one meaning NULL has here
    advance: Mapped[int | None] = mapped_column(Integer)
    third_place: Mapped[bool] = mapped_column(default=True)
    # referees per bout, for the pools and for the elimination
    referees_pool: Mapped[int] = mapped_column(Integer, default=1)
    referees_elim: Mapped[int] = mapped_column(Integer, default=1)
    slot_pool_bout: Mapped[int] = mapped_column(Integer)
    slot_elim_bout: Mapped[int] = mapped_column(Integer)
    # the pause a piste keeps after each pool
    pause_between_pools: Mapped[int] = mapped_column(Integer, default=10)
    # team disciplines only
    slot_team_match: Mapped[int | None] = mapped_column(Integer)
    # point targets, each optional: a pool bout; an individual discipline's
    # elimination bout and final; a team discipline's points per bout in the
    # elimination and in the final (the match total is computed)
    points_pool: Mapped[int | None] = mapped_column(Integer)
    points_elim: Mapped[int | None] = mapped_column(Integer)
    points_final: Mapped[int | None] = mapped_column(Integer)
    points_team_bout: Mapped[int | None] = mapped_column(Integer)
    points_team_final: Mapped[int | None] = mapped_column(Integer)
    # the discipline whose pool results this one takes over; it then has no
    # pools of its own
    takes_pools_from: Mapped[int | None] = mapped_column(
        ForeignKey("disciplines.id", ondelete="SET NULL")
    )


class FloorOfficial(Base):
    __tablename__ = "floor_officials"

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    # the roster person this official is, when they also fence
    person_key: Mapped[str | None] = mapped_column(String(80))
    ordinal: Mapped[int] = mapped_column(Integer)


class FloorOfficialDiscipline(Base):
    """An official serves this discipline, as regular or as reserve."""

    __tablename__ = "floor_official_disciplines"

    official_id: Mapped[int] = mapped_column(ForeignKey("floor_officials.id"), primary_key=True)
    discipline_id: Mapped[int] = mapped_column(
        ForeignKey("disciplines.id", ondelete="CASCADE"), primary_key=True
    )
    reserve: Mapped[bool] = mapped_column(Boolean, default=False)
    # may lead a piste of this discipline: "hlavní" (spec floor-officials,
    # The main place takes a main referee)
    main: Mapped[bool] = mapped_column(Boolean, default=True)
    # the discipline's finals referee: regular, main, and taken first on its finals
    finals: Mapped[bool] = mapped_column(Boolean, default=False)


class FloorOfficialDay(Base):
    """An official is available on this day."""

    __tablename__ = "floor_official_days"

    official_id: Mapped[int] = mapped_column(ForeignKey("floor_officials.id"), primary_key=True)
    day_id: Mapped[int] = mapped_column(ForeignKey("floor_days.id"), primary_key=True)


class FloorSettings(Base):
    """The organizer's parameters, one document per tournament. Read through
    `app.floor.setup.Params`, whose defaults stand in for absent keys."""

    __tablename__ = "floor_settings"

    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), primary_key=True)
    params: Mapped[dict[str, object]] = mapped_column(JSON, default=dict)
    # scope (spec floor-setup, Scope decides what is planned)
    plan_schedule: Mapped[bool] = mapped_column(Boolean, default=True)
    multi_day: Mapped[bool] = mapped_column(Boolean, default=False)
    plan_officials: Mapped[bool] = mapped_column(Boolean, default=False)
    # some officials also fence: their "Šermuje jako" link is read
    fencing_referees: Mapped[bool] = mapped_column(Boolean, default=False)


class FloorPlan(Base):
    """One version of the tournament's plan (spec floor-plan, A plan is a
    stored version): at most one working, at most one published, the earlier
    published ones kept as history."""

    __tablename__ = "floor_plans"
    __table_args__ = (
        UniqueConstraint("tournament_id", "version"),
        Index(
            "uq_floor_plans_working",
            "tournament_id",
            unique=True,
            sqlite_where=text("status = 'working'"),
        ),
        Index(
            "uq_floor_plans_published",
            "tournament_id",
            unique=True,
            sqlite_where=text("status = 'published'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    # working | published | history
    status: Mapped[str] = mapped_column(String(16))
    # [{"discipline_id", "k", "sizes"}]
    variant: Mapped[list[dict[str, object]]] = mapped_column(JSON, default=list)
    metrics: Mapped[dict[str, object]] = mapped_column(JSON, default=dict)
    exclusions: Mapped[list[dict[str, object]]] = mapped_column(JSON, default=list)
    collisions: Mapped[list[dict[str, object]]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # the account that made it, by id; no foreign key into the office, and no
    # text that would need redacting when the account goes
    created_by: Mapped[int | None] = mapped_column(Integer)


class FloorPlanActivity(Base):
    __tablename__ = "floor_plan_activities"

    id: Mapped[int] = mapped_column(primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("floor_plans.id"), index=True)
    # the engine's deterministic id, "LS:pool:3", by which versions are compared
    activity_id: Mapped[str] = mapped_column(String(80))
    discipline_id: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(8))
    ordinal: Mapped[int] = mapped_column(Integer)
    round: Mapped[int] = mapped_column(Integer)
    # NULL in a plan made without a schedule: a pool with no piste and no time
    # (design rework-floor-setup D9)
    piste_id: Mapped[int | None] = mapped_column(Integer)
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    final: Mapped[bool] = mapped_column(Boolean, default=False)
    # a pool's participants
    size: Mapped[int] = mapped_column(Integer, default=0)
    # the skeleton segment it was placed in and its lane's index there; NULL
    # without a schedule and in versions stored before add-plan-workbench D7
    segment_id: Mapped[int | None] = mapped_column(Integer)
    lane: Mapped[int | None] = mapped_column(Integer)


class FloorPlanSeat(Base):
    """An official the version seats on an activity's place, slot 0 the main
    place (design add-referee-planning D6)."""

    __tablename__ = "floor_plan_seats"

    id: Mapped[int] = mapped_column(primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("floor_plans.id"), index=True)
    activity_id: Mapped[str] = mapped_column(String(80))
    slot: Mapped[int] = mapped_column(Integer)
    official_id: Mapped[int] = mapped_column(ForeignKey("floor_officials.id", ondelete="CASCADE"))
    reserve: Mapped[bool] = mapped_column(Boolean, default=False)


class FloorPlanSegment(Base):
    """A segment as a version planned it (design add-day-skeleton D6). The
    name and lanes are copied, so a published program holds when the
    skeleton is edited afterwards."""

    __tablename__ = "floor_plan_segments"

    id: Mapped[int] = mapped_column(primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("floor_plans.id"), index=True)
    segment_id: Mapped[int | None] = mapped_column(
        ForeignKey("floor_segments.id", ondelete="SET NULL")
    )
    name: Mapped[str] = mapped_column(String(80))
    # lane names, in order; empty for an undivided segment
    lanes: Mapped[list[str]] = mapped_column(JSON, default=list)
    has_items: Mapped[bool] = mapped_column(Boolean, default=True)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    content_ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    shortfall: Mapped[int] = mapped_column(Integer, default=0)
    surplus: Mapped[int] = mapped_column(Integer, default=0)
    idle_before: Mapped[int] = mapped_column(Integer, default=0)
    # what bounds its end: fixed | max | window | day_end | min, or none
    bound: Mapped[str | None] = mapped_column(String(8))


class FloorPin(Base):
    """A decision the planner does not move (spec floor-plan, Decisions are
    pinned and unpinned). `gate` names the gate that added it; such a pin goes
    only by reopening that gate."""

    __tablename__ = "floor_pins"

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    # k | n | place
    kind: Mapped[str] = mapped_column(String(16))
    # what it fixes: a discipline id, or an activity id
    target: Mapped[str] = mapped_column(String(80))
    value: Mapped[dict[str, object]] = mapped_column(JSON, default=dict)
    gate: Mapped[str | None] = mapped_column(String(40))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[int | None] = mapped_column(Integer)


# ------------------------------------------------------------ check-in
# (spec floor-checkin; design add-floor-checkin D1). State is rows over roster
# keys; undoing deletes the row. Nothing here is written to the office.


class FloorArrival(Base):
    __tablename__ = "floor_arrivals"
    __table_args__ = (UniqueConstraint("tournament_id", "person_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    person_key: Mapped[str] = mapped_column(String(80))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    by: Mapped[int | None] = mapped_column(Integer)


class FloorWithdrawal(Base):
    __tablename__ = "floor_withdrawals"
    __table_args__ = (UniqueConstraint("tournament_id", "entry_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    # "<person key>@<discipline id>", or a team's "team:<id>"
    entry_key: Mapped[str] = mapped_column(String(120))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    by: Mapped[int | None] = mapped_column(Integer)


class FloorLineup(Base):
    """The day's lineup of a team; absent means the roster's members."""

    __tablename__ = "floor_lineups"
    __table_args__ = (UniqueConstraint("tournament_id", "team_key", "person_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    team_key: Mapped[str] = mapped_column(String(80))
    person_key: Mapped[str] = mapped_column(String(80))
    ordinal: Mapped[int] = mapped_column(Integer)


class FloorLocalPerson(Base):
    """A person who exists only on the floor: a substitute named at the desk.
    Keyed `local:<id>`, a prefix the office never issues."""

    __tablename__ = "floor_local_persons"

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    club: Mapped[str | None] = mapped_column(String(200))
    nationality: Mapped[str | None] = mapped_column(String(80))
    # named at the Data sheet, so a walk-in's figures can be fetched
    hr_id: Mapped[int | None] = mapped_column(Integer)


# ------------------------------------------------------------ the Data sheet
# (spec floor-data; design floor-data-sheet D3). A layer over the floor roster:
# nothing here is ever written to the office.


class FloorSheetEdit(Base):
    """A hand correction of one cell. `subject` is a person key for name,
    club, nationality and hr_id, an entry key `<person>@<discipline id>` for
    rating and rank, and an office team's key for the team's name."""

    __tablename__ = "floor_sheet_edits"
    __table_args__ = (UniqueConstraint("tournament_id", "subject", "field"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    subject: Mapped[str] = mapped_column(String(120))
    field: Mapped[str] = mapped_column(String(16))
    value: Mapped[object] = mapped_column(JSON)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    by: Mapped[int | None] = mapped_column(Integer)


class FloorSheetEntry(Base):
    """An individual entry added on the floor: a walk-in, or a person already
    on the floor entering one more discipline."""

    __tablename__ = "floor_sheet_entries"
    __table_args__ = (UniqueConstraint("tournament_id", "person_key", "discipline_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    person_key: Mapped[str] = mapped_column(String(80))
    discipline_id: Mapped[int] = mapped_column(ForeignKey("disciplines.id", ondelete="CASCADE"))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    by: Mapped[int | None] = mapped_column(Integer)


class FloorSheetTeam(Base):
    """A team formed on the floor, keyed `floorteam:<id>`. Its members are
    its `FloorLineup` rows."""

    __tablename__ = "floor_sheet_teams"

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    discipline_id: Mapped[int] = mapped_column(ForeignKey("disciplines.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(200))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    by: Mapped[int | None] = mapped_column(Integer)


class FloorSheetFetch(Base):
    """The floor's last ratings fetch of one discipline; replaced by the next."""

    __tablename__ = "floor_sheet_fetches"
    __table_args__ = (UniqueConstraint("tournament_id", "discipline_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    discipline_id: Mapped[int] = mapped_column(ForeignKey("disciplines.id", ondelete="CASCADE"))
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # the HR ids asked, so the panel can say whose figures were never fetched
    asked: Mapped[list[int]] = mapped_column(JSON, default=list)


class FloorSheetRating(Base):
    __tablename__ = "floor_sheet_ratings"

    id: Mapped[int] = mapped_column(primary_key=True)
    fetch_id: Mapped[int] = mapped_column(
        ForeignKey("floor_sheet_fetches.id", ondelete="CASCADE"), index=True
    )
    hr_id: Mapped[int] = mapped_column(Integer)
    rating: Mapped[float | None] = mapped_column()
    rank: Mapped[int | None] = mapped_column(Integer)


class FloorSnapshot(Base):
    """A discipline's entrants as check-in closed on them."""

    __tablename__ = "floor_snapshots"
    __table_args__ = (UniqueConstraint("tournament_id", "discipline_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    discipline_id: Mapped[int] = mapped_column(ForeignKey("disciplines.id", ondelete="CASCADE"))
    closed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    closed_by: Mapped[int | None] = mapped_column(Integer)
    n: Mapped[int] = mapped_column(Integer)


class SnapshotMember(TypedDict):
    """A team member as the snapshot froze them."""

    key: str
    name: str
    club: str | None
    nationality: str | None
    hr_id: int | None
    rating: float | None
    rank: int | None


class FloorSnapshotEntrant(Base):
    __tablename__ = "floor_snapshot_entrants"

    id: Mapped[int] = mapped_column(primary_key=True)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey("floor_snapshots.id"), index=True)
    entrant_key: Mapped[str] = mapped_column(String(80))
    # person | team
    kind: Mapped[str] = mapped_column(String(8))
    name: Mapped[str] = mapped_column(String(200))
    club: Mapped[str | None] = mapped_column(String(200))
    nationality: Mapped[str | None] = mapped_column(String(80))
    hr_id: Mapped[int | None] = mapped_column(Integer)
    rating: Mapped[float | None] = mapped_column()
    rank: Mapped[int | None] = mapped_column(Integer)
    # a team's arrived lineup, person keys in order
    members: Mapped[list[str]] = mapped_column(JSON, default=list)
    # the same members with their figures, which the draw seeds by; empty in
    # a snapshot taken before they were kept (design draw-teams-apart D5)
    lineup: Mapped[list[SnapshotMember]] = mapped_column(JSON, default=list, server_default="[]")


# ------------------------------------------------------------ pools
# (specs floor-draw, floor-pools; design add-floor-pools D3)


class DrawnMember(TypedDict):
    key: str
    seed: int


class DrawnPool(TypedDict):
    """One pool of a draw as it was drawn, before any swap."""

    number: int
    snake: int
    members: list[DrawnMember]


class FloorDraw(Base):
    """A discipline's draw; announced, it is frozen and its bouts exist."""

    __tablename__ = "floor_draws"
    __table_args__ = (UniqueConstraint("tournament_id", "discipline_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    discipline_id: Mapped[int] = mapped_column(ForeignKey("disciplines.id", ondelete="CASCADE"))
    # orders the unrated: the same seed reproduces the same pools
    seed: Mapped[int] = mapped_column(BigInteger)
    weights: Mapped[dict[str, float]] = mapped_column(JSON, default=dict)
    score: Mapped[dict[str, float]] = mapped_column(JSON, default=dict)
    # the pools as they were drawn, which taking swaps back restores, and the
    # score they had, shown beside the current one (design
    # rework-floor-draw-screen D5)
    drawn: Mapped[list[DrawnPool]] = mapped_column(JSON, default=list)
    drawn_score: Mapped[dict[str, float]] = mapped_column(JSON, default=dict)
    announced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    announced_by: Mapped[int | None] = mapped_column(Integer)
    # the pools closed: the ranking is frozen
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_by: Mapped[int | None] = mapped_column(Integer)


class FloorPool(Base):
    __tablename__ = "floor_pools"
    __table_args__ = (UniqueConstraint("draw_id", "number"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    draw_id: Mapped[int] = mapped_column(ForeignKey("floor_draws.id"), index=True)
    # the number, wave, piste and start are the place's, which the plan gave
    number: Mapped[int] = mapped_column(Integer)
    wave: Mapped[int] = mapped_column(Integer)
    # the fencers' place in the draw's snake, from 0: it goes with them when
    # two pools swap (design rework-floor-draw-screen D1)
    snake: Mapped[int] = mapped_column(Integer)
    # the published plan's activity this pool is, "SB:pool:3"
    activity_id: Mapped[str | None] = mapped_column(String(80))
    piste_id: Mapped[int | None] = mapped_column(Integer)
    planned_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class FloorPoolMember(Base):
    __tablename__ = "floor_pool_members"
    __table_args__ = (UniqueConstraint("pool_id", "entrant_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    pool_id: Mapped[int] = mapped_column(ForeignKey("floor_pools.id"), index=True)
    entrant_key: Mapped[str] = mapped_column(String(80))
    # position on the sheet, from 1
    ordinal: Mapped[int] = mapped_column(Integer)
    # the draw's seed, from 1
    seed: Mapped[int] = mapped_column(Integer)


class FloorBout(Base):
    """One bout, recorded by the adopted model: each side's score and
    outcome, and a note. `version` guards against two writers."""

    __tablename__ = "floor_bouts"

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    discipline_id: Mapped[int] = mapped_column(ForeignKey("disciplines.id", ondelete="CASCADE"))
    # a pool's bout, or an elimination bout: exactly one of the two is set
    pool_id: Mapped[int | None] = mapped_column(ForeignKey("floor_pools.id"), index=True)
    bracket_id: Mapped[int | None] = mapped_column(ForeignKey("floor_brackets.id"), index=True)
    # an elimination bout's round (0 the first) and its position in the round;
    # the third-place bout is the last round's position 1
    round: Mapped[int | None] = mapped_column(Integer)
    position: Mapped[int | None] = mapped_column(Integer)
    # the piste an elimination bout is planned on
    piste_id: Mapped[int | None] = mapped_column(Integer)
    ordinal: Mapped[int] = mapped_column(Integer)
    a_key: Mapped[str] = mapped_column(String(80))
    b_key: Mapped[str] = mapped_column(String(80))
    score_a: Mapped[int | None] = mapped_column(Integer)
    score_b: Mapped[int | None] = mapped_column(Integer)
    # win | loss | draw | no
    outcome_a: Mapped[str | None] = mapped_column(String(8))
    outcome_b: Mapped[str | None] = mapped_column(String(8))
    note: Mapped[str | None] = mapped_column(String(200))
    recorded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # "user:<id>"; "ring:<piste id>" on results from the retired piste screen
    recorded_by: Mapped[str | None] = mapped_column(String(40))
    version: Mapped[int] = mapped_column(Integer, default=0)


class FloorStoppedEntrant(Base):
    """ "Nepokračuje": a fencer or a team that has to stop. Results stay, they
    rank last and do not advance (design split-pool-results D4)."""

    __tablename__ = "floor_stopped_entrants"
    __table_args__ = (UniqueConstraint("discipline_id", "entrant_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    discipline_id: Mapped[int] = mapped_column(ForeignKey("disciplines.id", ondelete="CASCADE"))
    # a person's or a team's
    entrant_key: Mapped[str] = mapped_column(String(80))
    marked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    marked_by: Mapped[int | None] = mapped_column(Integer)


class ReadingDoubt(TypedDict):
    # as `sheetreading.DoubtCode`; the scores are what the score table says
    code: str
    score_a: int | None
    score_b: int | None


class ReadingBout(TypedDict):
    """A bout as read from a photo of its sheet."""

    # the bout's ordinal in its pool, as the sheet prints it
    number: int
    score_a: int | None
    score_b: int | None
    note: str | None
    doubts: list[ReadingDoubt]


class FloorSheetReading(Base):
    """What was read from a photo of a pool's paper sheet, until an organizer
    confirms or discards it (spec floor-sheet-photo; design read-sheet-photo
    D7). One a pool: a new photo takes the place of the older. The photo is
    kept nowhere, and neither are the names the model read."""

    __tablename__ = "floor_sheet_readings"

    id: Mapped[int] = mapped_column(primary_key=True)
    pool_id: Mapped[int] = mapped_column(ForeignKey("floor_pools.id"), unique=True)
    # new with each photo: a reading that finishes late, or a form opened over
    # an older photo, does not take this one for its own
    token: Mapped[str] = mapped_column(String(32))
    # reading | ready | failed
    state: Mapped[str] = mapped_column(String(8))
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # per bout its number, scores, note and doubts; empty until read
    bouts: Mapped[list[ReadingBout]] = mapped_column(JSON, default=list)


class FloorPoolRanking(Base):
    """The overall pool ranking as closing the pools froze it."""

    __tablename__ = "floor_pool_rankings"
    __table_args__ = (UniqueConstraint("tournament_id", "discipline_id", "entrant_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    discipline_id: Mapped[int] = mapped_column(ForeignKey("disciplines.id", ondelete="CASCADE"))
    entrant_key: Mapped[str] = mapped_column(String(80))
    place: Mapped[int] = mapped_column(Integer)
    stats: Mapped[dict[str, float]] = mapped_column(JSON, default=dict)


# ------------------------------------------------------------ the bracket
# (spec floor-bracket; design add-floor-bracket D2)


class FloorBracket(Base):
    __tablename__ = "floor_brackets"
    __table_args__ = (UniqueConstraint("tournament_id", "discipline_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    discipline_id: Mapped[int] = mapped_column(ForeignKey("disciplines.id", ondelete="CASCADE"))
    size: Mapped[int] = mapped_column(Integer)
    advancing: Mapped[int] = mapped_column(Integer)
    third_place: Mapped[bool] = mapped_column(Boolean, default=False)
    confirmed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    confirmed_by: Mapped[int | None] = mapped_column(Integer)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class FloorBracketSlot(Base):
    """A place in the bracket: the first round's from the seeding, later ones
    filled as winners advance."""

    __tablename__ = "floor_bracket_slots"
    __table_args__ = (UniqueConstraint("bracket_id", "round", "position"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    bracket_id: Mapped[int] = mapped_column(ForeignKey("floor_brackets.id"), index=True)
    round: Mapped[int] = mapped_column(Integer)
    position: Mapped[int] = mapped_column(Integer)
    # NULL until filled, and for a bye
    entrant_key: Mapped[str | None] = mapped_column(String(80))
    seed: Mapped[int | None] = mapped_column(Integer)
    bye: Mapped[bool] = mapped_column(Boolean, default=False)


# ------------------------------------------------------------ officials on blocks
# (spec floor-officials; design add-floor-officials D3)


class FloorAssignment(Base):
    """One seat of a block's staffing: a role's slot, its official or none."""

    __tablename__ = "floor_assignments"
    __table_args__ = (UniqueConstraint("tournament_id", "block_key", "role", "slot"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("floor_plans.id"), index=True)
    # "<piste id>:<first activity id>"
    block_key: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(16))
    slot: Mapped[int] = mapped_column(Integer)
    # NULL where the role cannot be filled
    official_id: Mapped[int | None] = mapped_column(ForeignKey("floor_officials.id"))
    pinned: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
