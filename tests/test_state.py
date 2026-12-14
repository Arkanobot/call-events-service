from datetime import datetime, timezone

import pytest

from app.schemas import CallStatus as S
from app.state import should_replace

T1 = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
T2 = datetime(2024, 1, 15, 10, 5, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    "current, current_ts, new, new_ts, expected",
    [
        # normal forward progression
        (S.INITIATED, T1, S.RINGING, T2, True),
        (S.RINGING, T1, S.IN_PROGRESS, T2, True),
        (S.IN_PROGRESS, T1, S.COMPLETED, T2, True),
        # out of order: late lower-rank event must not regress state
        (S.COMPLETED, T2, S.RINGING, T1, False),
        (S.COMPLETED, T1, S.IN_PROGRESS, T2, False),  # even with a newer timestamp
        (S.FAILED, T2, S.INITIATED, T1, False),
        # same rank (completed vs failed): later timestamp wins
        (S.COMPLETED, T1, S.FAILED, T2, True),
        (S.FAILED, T2, S.COMPLETED, T1, False),
        # identical state and timestamp: no change
        (S.COMPLETED, T1, S.COMPLETED, T1, False),
    ],
)
def test_should_replace(current, current_ts, new, new_ts, expected):
    assert should_replace(current, current_ts, new, new_ts) is expected