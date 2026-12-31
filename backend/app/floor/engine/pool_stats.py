"""Pool statistics and their checks (specs floor-pools). The figures are those
of `hema-agent`'s `compute_pool_stats` and `calc_pools`: a victory is the
higher score. The order is the owner's (2026-12-31; design split-pool-results
D2): V/M, the index (TS − TR), fewer TR, then the higher seed number.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

Outcome = Literal["win", "loss", "draw", "no"]


@dataclass(frozen=True)
class Ranked:
    """Who is ranked: the seed number from the draw, unique in a discipline,
    and whether they stopped ("Nepokračuje")."""

    key: str
    seed: int
    stopped: bool = False


@dataclass(frozen=True)
class BoutResult:
    a: str
    b: str
    score_a: int
    score_b: int
    outcome_a: Outcome
    outcome_b: Outcome
    note: str | None = None

    @property
    def fenced(self) -> bool:
        """A bout not fenced counts for neither fencer, in any figure."""
        return "no" not in (self.outcome_a, self.outcome_b)


@dataclass(frozen=True)
class Stats:
    key: str
    v: int
    m: int
    ts: int
    tr: int

    @property
    def ind(self) -> int:
        return self.ts - self.tr

    @property
    def vm(self) -> float:
        return self.v / self.m if self.m > 0 else 0.0


def compute(entrants: Sequence[Ranked], bouts: Sequence[BoutResult]) -> list[Stats]:
    """Each fencer's V, M, TS and TR, in the order of the ranking: those who
    stopped last, then by V/M, the index, fewer TR and the higher seed number.
    A bout naming someone not listed counts for the one who is."""
    tally = {e.key: [0, 0, 0, 0] for e in entrants}  # v, m, ts, tr
    for bout in bouts:
        if not bout.fenced:
            continue
        if bout.a in tally:
            row = tally[bout.a]
            row[2] += bout.score_a
            row[3] += bout.score_b
            row[1] += 1
            if bout.score_a > bout.score_b:
                row[0] += 1
        if bout.b in tally:
            row = tally[bout.b]
            row[2] += bout.score_b
            row[3] += bout.score_a
            row[1] += 1
            if bout.score_b > bout.score_a:
                row[0] += 1

    def order(entrant: Ranked) -> tuple[bool, float, int, int, int]:
        s = found[entrant.key]
        return (entrant.stopped, -s.vm, -s.ind, s.tr, -entrant.seed)

    found = {k: Stats(key=k, v=r[0], m=r[1], ts=r[2], tr=r[3]) for k, r in tally.items()}
    return [found[e.key] for e in sorted(entrants, key=order)]


@dataclass(frozen=True)
class PoolWarning:
    """A check that failed, as `calc_pools` states it."""

    pool: int | None
    code: Literal["no_results", "bouts_missing", "touches_asymmetric", "unknown_fencer"]
    subject: str = ""
    expected: int = 0
    found: int = 0


def _expected(entrant: Ranked, pool: Sequence[Ranked], fenced: dict[frozenset[str], bool]) -> int:
    """How many bouts the fencer should have: one per opponent, less those not
    fenced and those that wait for nobody because one of the two stopped."""
    return sum(
        fenced.get(frozenset((entrant.key, other.key)), not (entrant.stopped or other.stopped))
        for other in pool
        if other.key != entrant.key
    )


def check(
    pools: Sequence[tuple[int, Sequence[Ranked]]], bouts: Sequence[BoutResult]
) -> list[PoolWarning]:
    """`calc_pools`' checks: every fencer has their bouts, each pool's
    touches add up, and no bout names a stranger."""
    everyone = [entrant for _, entrants in pools for entrant in entrants]
    by_key = {s.key: s for s in compute(everyone, bouts)}
    fenced = {frozenset((b.a, b.b)): b.fenced for b in bouts}
    out: list[PoolWarning] = []
    for number, entrants in sorted(pools, key=lambda p: p[0]):
        ts = tr = 0
        for entrant in entrants:
            stats = by_key[entrant.key]
            expected = _expected(entrant, entrants, fenced)
            if stats.m != expected:
                out.append(
                    PoolWarning(pool=number, code="no_results", subject=entrant.key)
                    if stats.m == 0
                    else PoolWarning(
                        pool=number,
                        code="bouts_missing",
                        subject=entrant.key,
                        expected=expected,
                        found=stats.m,
                    )
                )
            ts += stats.ts
            tr += stats.tr
        if ts != tr:
            out.append(PoolWarning(pool=number, code="touches_asymmetric", expected=ts, found=tr))
    known = {entrant.key for entrant in everyone}
    strangers = sorted({k for b in bouts for k in (b.a, b.b) if k not in known})
    out.extend(PoolWarning(pool=None, code="unknown_fencer", subject=key) for key in strangers)
    return out
