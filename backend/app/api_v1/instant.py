"""A moment as v1 states it: always with its offset.

Squire keeps operational moments in UTC, and SQLite hands them back without
their zone, so a console answer may write `2026-12-20T15:38:12`. The v1
document promises `format: date-time`, which RFC 3339 defines with an offset;
a moment without one is read as the UTC it was stored in.
"""

import datetime
from typing import Annotated

from pydantic import AfterValidator


def _with_offset(moment: datetime.datetime) -> datetime.datetime:
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=datetime.UTC)


Instant = Annotated[datetime.datetime, AfterValidator(_with_offset)]
