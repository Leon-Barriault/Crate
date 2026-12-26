"""Who may talk to Crate. Everything else on the computer may not."""

import http.client

import pytest


@pytest.fixture
def quiet(start):
    return start()


def raw(page, method="GET", path="/api/library", body=None, **headers):
    connection = http.client.HTTPConnection("127.0.0.1", page.port, timeout=5)
    try:
        connection.request(method, path, body, headers)
        reply = connection.getresponse()
        reply.read()
        return reply
    finally:
        connection.close()


def test_without_the_key_there_is_nothing(quiet):
    for path in ("/", "/api/library", "/api/events", "/static/app.js", "/?key=wrong"):
        assert raw(quiet, path=path).status == 403


def test_the_key_becomes_a_cookie_that_scripts_cannot_read(quiet):
    reply = raw(quiet, path=f"/?key={quiet.crate.server.key}")
    assert (reply.status, reply.headers["Location"]) == (303, "/")
    assert "HttpOnly" in reply.headers["Set-Cookie"]
    assert "SameSite=Strict" in reply.headers["Set-Cookie"]


def test_the_cookie_opens_the_page(quiet):
    reply = raw(quiet, path="/", Cookie=quiet.cookie)
    assert reply.status == 200
    assert "default-src 'none'" in reply.headers["Content-Security-Policy"]


@pytest.mark.parametrize(
    "headers",
    [
        {"Host": "evil.example"},
        {"Origin": "https://evil.example"},
        {"Sec-Fetch-Site": "cross-site"},
        {"Sec-Fetch-Site": "same-site"},  # another program on this computer
    ],
)
def test_a_page_from_elsewhere_is_turned_away(quiet, headers):
    assert raw(quiet, Cookie=quiet.cookie, **headers).status == 403


def test_a_form_from_elsewhere_changes_nothing(quiet):
    kind = {"Content-Type": "application/x-www-form-urlencoded"}
    reply = raw(quiet, "POST", "/api/sign-out", "a=b", Cookie=quiet.cookie, **kind)
    assert reply.status == 400


@pytest.mark.parametrize(
    "path",
    [
        "/static/../factory.py",
        "/static/..%2f..%2fsecrets",
        "/static//etc/passwd",
        "/static/nothing",
    ],
)
def test_only_files_of_the_page_are_served(quiet, path):
    assert raw(quiet, path=path, Cookie=quiet.cookie).status in {400, 404}


def test_an_update_does_not_change_a_page_that_is_open(quiet, monkeypatch):
    monkeypatch.setattr("crate.api.server.resources.files", None)
    for path in ("/", "/static/app.js", "/messages/fr.json", "/static/fonts/figtree-latin.woff2"):
        assert raw(quiet, path=path, Cookie=quiet.cookie).status == 200


def test_a_wrong_request_gets_an_answer(quiet):
    json = {"Content-Type": "application/json", "Cookie": quiet.cookie}
    assert raw(quiet, "POST", "/api/copy", "{}", **json).status == 400
    assert raw(quiet, "POST", "/api/copy", "[1]", **json).status == 400
    assert raw(quiet, "POST", "/api/copy", "{", **json).status == 400
    assert raw(quiet, "POST", "/api/nothing", "{}", **json).status == 400


def test_a_second_crate_does_not_take_the_address_of_the_first(start, tmp_path):
    from crate import factory

    first = start()
    second = factory.build(tmp_path / "other", port=first.port)
    try:
        assert second.server.server_address[1] != first.port
    finally:
        second.server.server_close()


def test_the_page_is_told_what_changes(quiet):
    connection = http.client.HTTPConnection("127.0.0.1", quiet.port, timeout=5)
    connection.request("GET", "/api/events", headers={"Cookie": quiet.cookie})
    reply = connection.getresponse()
    assert reply.headers["Content-Type"] == "text/event-stream"
    lines = [reply.readline().decode() for _ in range(15)]
    topics = [line.split()[1] for line in lines if line.startswith("event:")]
    assert topics == ["status", "library", "player", "shelf", "jobs"]
    assert quiet.crate.server.pages == 1
    connection.close()
