import pytest

EFFORT_AND_FEELING = [
    pytest.param({"effort": 7, "feeling": 2}, (7, 2), id="wheeling"),
    pytest.param({}, (None, None), id="walking"),
    pytest.param({"feeling": 2}, (None, None), id="feeling-without-effort"),
]

DAILY_TARGET_FILTERS = [
    pytest.param({"date": 12341234}, True, id="date"),
    pytest.param({"start_date": 12341000, "end_date": 12341300}, True, id="date-range"),
    pytest.param({"min_daily_target": 20, "max_daily_target": 20}, True, id="target-range"),
    pytest.param({"min_daily_target": 21}, False, id="above-target"),
    pytest.param({"date": 1}, False, id="other-date"),
]
