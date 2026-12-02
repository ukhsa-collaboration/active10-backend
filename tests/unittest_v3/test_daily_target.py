from http import HTTPStatus
from uuid import uuid4

import pytest

from tests.unittest_v3.test_users import assert_error, bearer

target_id = None
invalid_target_id = uuid4()


def test_get_daily_targets_before_creating_any_is_not_found(client, authenticated_user):
    response = client.get("/v3/daily_targets", headers=bearer(authenticated_user))

    assert_error(response, HTTPStatus.NOT_FOUND, "NOT_FOUND")


def test_create_daily_target(client, authenticated_user):
    payload = {"daily_target": 20, "date": 12341234}

    response = client.post("/v3/daily_targets", json=payload, headers=bearer(authenticated_user))

    assert response.status_code == HTTPStatus.CREATED
    data = response.json()
    assert data["daily_target"] == 20  # noqa: PLR2004
    global target_id  # noqa: PLW0603
    target_id = data["id"]


def test_create_duplicate_daily_target_already_exists(client, authenticated_user):
    payload = {"daily_target": 20, "date": 12341234}

    response = client.post("/v3/daily_targets", json=payload, headers=bearer(authenticated_user))

    assert_error(response, HTTPStatus.BAD_REQUEST, "ALREADY_EXISTS")


def test_create_daily_target_with_missing_body(client, authenticated_user):
    response = client.post("/v3/daily_targets", headers=bearer(authenticated_user))

    assert response.status_code == HTTPStatus.UNPROCESSABLE_CONTENT


def test_create_daily_target_without_a_session(client, unauthenticated_user):
    payload = {"daily_target": 20, "date": 12341234}

    response = client.post("/v3/daily_targets", json=payload, headers=bearer(unauthenticated_user))

    assert_error(response, HTTPStatus.UNAUTHORIZED, "SESSION_NOT_FOUND")


def test_daily_targets_without_token(client):
    assert_error(client.get("/v3/daily_targets"), HTTPStatus.UNAUTHORIZED, "NOT_AUTHENTICATED")


def test_get_user_all_daily_targets(client, authenticated_user):
    response = client.get("/v3/daily_targets", headers=bearer(authenticated_user))

    assert response.status_code == HTTPStatus.OK
    assert len(response.json()) > 0


@pytest.mark.parametrize(
    ("params", "found"),
    [
        ({"date": 12341234}, True),
        ({"start_date": 12341000, "end_date": 12341300}, True),
        ({"min_daily_target": 20, "max_daily_target": 20}, True),
        ({"min_daily_target": 21}, False),
        ({"date": 1}, False),
    ],
    ids=["date", "date-range", "target-range", "above-target", "other-date"],
)
def test_get_user_daily_targets_with_filters(client, authenticated_user, params, found):
    response = client.get("/v3/daily_targets", params=params, headers=bearer(authenticated_user))

    if found:
        assert response.status_code == HTTPStatus.OK
        assert [t["daily_target"] for t in response.json()] == [20]
    else:
        assert_error(response, HTTPStatus.NOT_FOUND, "NOT_FOUND")


def test_get_user_daily_targets_with_an_invalid_filter(client, authenticated_user):
    response = client.get(
        "/v3/daily_targets", params={"date": "yesterday"}, headers=bearer(authenticated_user)
    )

    assert response.status_code == HTTPStatus.UNPROCESSABLE_CONTENT


def test_get_user_daily_targets_with_a_filter(client, authenticated_user):
    response = client.get(
        "/v3/daily_targets", params={"min_daily_target": 50}, headers=bearer(authenticated_user)
    )

    assert_error(response, HTTPStatus.NOT_FOUND, "NOT_FOUND")


def test_get_user_all_daily_targets_without_a_session(client, unauthenticated_user):
    response = client.get("/v3/daily_targets", headers=bearer(unauthenticated_user))

    assert_error(response, HTTPStatus.UNAUTHORIZED, "SESSION_NOT_FOUND")


def test_get_user_single_daily_target(client, authenticated_user):
    response = client.get(f"/v3/daily_targets/{target_id}", headers=bearer(authenticated_user))

    assert response.status_code == HTTPStatus.OK
    assert response.json()["id"] == target_id


def test_get_user_single_invalid_daily_target(client, authenticated_user):
    response = client.get(
        f"/v3/daily_targets/{invalid_target_id}", headers=bearer(authenticated_user)
    )

    assert_error(response, HTTPStatus.NOT_FOUND, "NOT_FOUND")


def test_update_daily_target(client, authenticated_user):
    payload = {"date": 123499, "daily_target": 10}

    response = client.put(
        f"/v3/daily_targets/{target_id}", json=payload, headers=bearer(authenticated_user)
    )

    assert response.status_code == HTTPStatus.OK
    assert response.json()["daily_target"] == 10  # noqa: PLR2004


def test_update_daily_target_without_a_session(client, unauthenticated_user):
    payload = {"daily_target": 20, "date": 12341234}

    response = client.put(
        f"/v3/daily_targets/{target_id}", json=payload, headers=bearer(unauthenticated_user)
    )

    assert_error(response, HTTPStatus.UNAUTHORIZED, "SESSION_NOT_FOUND")


def test_delete_daily_target_without_a_session(client, unauthenticated_user):
    response = client.delete(f"/v3/daily_targets/{target_id}", headers=bearer(unauthenticated_user))

    assert_error(response, HTTPStatus.UNAUTHORIZED, "SESSION_NOT_FOUND")


def test_delete_daily_target(client, authenticated_user):
    response = client.delete(f"/v3/daily_targets/{target_id}", headers=bearer(authenticated_user))

    assert response.status_code == HTTPStatus.NO_CONTENT


def test_delete_invalid_daily_target(client, authenticated_user):
    response = client.delete(
        f"/v3/daily_targets/{invalid_target_id}", headers=bearer(authenticated_user)
    )

    assert_error(response, HTTPStatus.NOT_FOUND, "NOT_FOUND")
