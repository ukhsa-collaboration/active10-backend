import time
from datetime import datetime
from unittest.mock import patch

import pytest

from crud.activities_crud import create_activity
from schemas.activity import UserActivityRequestSchema
from service.activity_service import load_activities_data_in_sns
from tests.unittest.conftest import override_get_db_context_session, user_uuid_pk

current_timestamp = int(datetime.now().timestamp())
REWARDS = [{"earned": 63, "slug": "high_five"}]


def activity_payload(scores=None, **fields) -> dict:
    return {
        "date": current_timestamp,
        "user_postcode": "HD81",
        "user_age_range": "23-39",
        "activity": {"brisk_minutes": 109, "walking_minutes": 30, "steps": 1867, **(scores or {})},
        **fields,
    }


def post_activity(client, user, payload):
    return client.post(
        "/v1/activities",
        json=payload,
        headers={"Authorization": f"Bearer {user.token.token}"},
    )


@pytest.fixture
def add_activity(authenticated_user, db_session):
    with patch(
        "crud.activities_crud.get_db_context_session",
        lambda: override_get_db_context_session(db_session),
    ):
        payload = UserActivityRequestSchema(
            **activity_payload(date=int(time.time()), rewards=REWARDS)
        )
        activity = create_activity(activity_payload=payload, user_id=authenticated_user.id)
        assert activity.id is not None


@pytest.mark.parametrize("extra", [{"rewards": REWARDS}, {}], ids=["with-rewards", "no-rewards"])
def test_create_activities(client, authenticated_user, db_session, extra):
    with (
        patch("fastapi.BackgroundTasks.add_task") as mock_add_task,
        patch(
            "crud.activities_crud.get_db_context_session",
            lambda: override_get_db_context_session(db_session),
        ),
    ):
        response = post_activity(client, authenticated_user, activity_payload(**extra))

        assert response.status_code == 201  # noqa: PLR2004
        assert response.json()["message"] == "Success"

        mock_add_task.assert_called_once()
        args, _kwargs = mock_add_task.call_args
        assert args[0] == load_activities_data_in_sns
        assert str(args[2]) == str(user_uuid_pk)


def test_create_activities_missing_fields(client, authenticated_user):
    payload = activity_payload(rewards=REWARDS)
    del payload["date"]
    del payload["activity"]["walking_minutes"]

    response = post_activity(client, authenticated_user, payload)

    assert response.status_code == 422  # noqa: PLR2004


def test_create_activities_invalid_data_types(client, authenticated_user):
    payload = activity_payload(
        {"brisk_minutes": "ten"}, date=datetime.now().isoformat(), rewards=REWARDS
    )

    response = post_activity(client, authenticated_user, payload)

    assert response.status_code == 422  # noqa: PLR2004


def test_list_activities(client, authenticated_user, db_session, add_activity):
    with patch(
        "crud.activities_crud.get_db_context_session",
        lambda: override_get_db_context_session(db_session),
    ):
        response = client.get(
            "/v1/activities",
            headers={"Authorization": f"Bearer {authenticated_user.token.token}"},
        )

        assert response.status_code == 200  # noqa: PLR2004
        response_data = response.json()
        assert "id" in response_data[0]
        assert response.status_code == 200  # noqa: PLR2004
        response_data = response.json()
        assert "id" in response_data[0]


def test_list_activities_by_unauthenticated_user(client, unauthenticated_user):
    response = client.get(
        "/v1/activities",
        headers={"Authorization": f"Bearer {unauthenticated_user.token.token}"},
    )

    assert response.status_code == 404  # noqa: PLR2004


def test_create_activities_with_effort_and_feeling(client, authenticated_user):
    with patch("fastapi.BackgroundTasks.add_task") as mock_add_task:
        response = post_activity(
            client, authenticated_user, activity_payload({"effort": 7, "feeling": 2})
        )

    assert response.status_code == 201  # noqa: PLR2004
    args, _kwargs = mock_add_task.call_args
    assert args[1].activity.effort == 7  # noqa: PLR2004
    assert args[1].activity.feeling == 2  # noqa: PLR2004


@pytest.mark.parametrize(
    "scores",
    [{}, {"feeling": 2}, {"effort": None, "feeling": 1}],
    ids=["no-scores", "feeling-without-effort", "null-effort"],
)
def test_create_activities_without_effort_publishes_nulls(client, authenticated_user, scores):
    with patch("fastapi.BackgroundTasks.add_task") as mock_add_task:
        response = post_activity(client, authenticated_user, activity_payload(scores))

    assert response.status_code == 201  # noqa: PLR2004
    args, _kwargs = mock_add_task.call_args
    published = args[1].model_dump()["activity"]
    assert published["effort"] is None
    assert published["feeling"] is None


@pytest.mark.parametrize(
    "scores",
    [{"effort": 0}, {"effort": 11}, {"feeling": -1}, {"feeling": 3}, {"effort": "high"}],
)
def test_create_activities_with_out_of_range_effort_or_feeling(client, authenticated_user, scores):
    response = post_activity(client, authenticated_user, activity_payload(scores))

    assert response.status_code == 422  # noqa: PLR2004


def test_list_activities_returns_effort_and_feeling(client, authenticated_user, db_session):
    walking_date = current_timestamp - 200
    wheeling_date = current_timestamp - 100

    with patch(
        "crud.activities_crud.get_db_context_session",
        lambda: override_get_db_context_session(db_session),
    ):
        for date, scores in [(walking_date, {}), (wheeling_date, {"effort": 4, "feeling": 0})]:
            create_activity(
                activity_payload=UserActivityRequestSchema(**activity_payload(scores, date=date)),
                user_id=authenticated_user.id,
            )

        headers = {"Authorization": f"Bearer {authenticated_user.token.token}"}
        walking = client.get(f"/v1/activities?date={walking_date}", headers=headers).json()
        wheeling = client.get(f"/v1/activities?date={wheeling_date}", headers=headers).json()

    assert walking[0]["effort"] is None
    assert walking[0]["feeling"] is None
    assert wheeling[0]["effort"] == 4  # noqa: PLR2004
    assert wheeling[0]["feeling"] == 0
