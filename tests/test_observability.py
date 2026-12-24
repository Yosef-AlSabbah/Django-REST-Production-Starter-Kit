import json
import logging

import pytest
from celery import shared_task

from core.observability import (
    JsonFormatter,
    receive_request_id,
    request_id,
    send_request_id,
)


def record(message="Hello", **extra):
    return logging.getLogger("test").makeRecord(
        "test", logging.INFO, __file__, 1, message, (), None, extra=extra
    )


def test_a_request_id_is_created(client):
    first, second = (client.get("/api/")["X-Request-ID"] for _ in range(2))

    assert len(first) == 32
    assert first != second


def test_a_valid_request_id_is_kept(client):
    response = client.get("/api/", headers={"X-Request-ID": "abc-12345"})

    assert response["X-Request-ID"] == "abc-12345"


@pytest.mark.parametrize("value", ["short", "x" * 200, 'forged"} {"level": "ERROR'])
def test_an_unsafe_request_id_is_replaced(client, value):
    assert client.get("/api/", headers={"X-Request-ID": value})["X-Request-ID"] != value


def test_requests_are_logged_without_the_query(client, caplog):
    with caplog.at_level(logging.INFO, "core.requests"):
        client.get("/api/", {"token": "secret"})

    entry = caplog.records[-1]
    assert (entry.method, entry.path, entry.status) == ("GET", "/api/", 200)
    assert "secret" not in caplog.text


def test_json_logs_hold_the_id_and_extra_fields():
    token = request_id.set("abc-12345")
    try:
        entry = json.loads(JsonFormatter().format(record("Line\nbreak", order=7)))
    finally:
        request_id.reset(token)

    assert entry["message"] == "Line\nbreak"
    assert entry["request_id"] == "abc-12345"
    assert entry["order"] == 7


def test_json_logs_include_exceptions():
    try:
        raise ValueError("broken")
    except ValueError as error:
        entry = record()
        entry.exc_info = (type(error), error, error.__traceback__)

    assert (
        "ValueError: broken" in json.loads(JsonFormatter().format(entry))["exception"]
    )


def test_the_request_id_travels_to_tasks():
    @shared_task
    def example():
        pass

    headers = {}
    token = request_id.set("abc-12345")
    send_request_id(headers=headers)
    request_id.reset(token)

    example.push_request(is_eager=False, **headers)
    try:
        receive_request_id(task=example)
        assert request_id.get() == "abc-12345"
    finally:
        example.pop_request()
        request_id.set(None)
