"""Which address of a server is tried first, and which one never."""

import urllib.error
from email.message import Message

import pytest

from crate.domain.errors import CrateError, NotSignedIn, ServerAway
from crate.infrastructure.plex import cloud as module
from crate.infrastructure.plex.cloud import PlexCloud, _addresses
from crate.infrastructure.plex.identity import Identity
from crate.ports import Ticket

ME = Identity("client", "1.0", "Léon’s laptop")


def at(uri, address="10.0.0.5", local=False, relay=False, port=32400, **more):
    return {
        "uri": uri, "address": address, "port": port, "local": local, "relay": relay, **more,
    }  # fmt: skip


HOME = at("https://10-0-0-5.x.plex.direct:32400", local=True)
AWAY = at("https://1-2-3-4.x.plex.direct:32400", "1.2.3.4")
RELAY = at("https://9-9-9-9.x.plex.direct:8443", "9.9.9.9", relay=True, port=8443)


def test_home_comes_first_and_the_relay_last():
    server = {"owned": True, "connections": [RELAY, AWAY, HOME]}
    assert _addresses(server) == (
        "https://10-0-0-5.x.plex.direct:32400",
        "http://10.0.0.5:32400",  # for routers that refuse the secure name
        "https://1-2-3-4.x.plex.direct:32400",
        "https://9-9-9-9.x.plex.direct:8443",
    )


def test_a_server_that_wants_encryption_gets_it():
    server = {"owned": True, "httpsRequired": True, "connections": [HOME]}
    assert _addresses(server) == ("https://10-0-0-5.x.plex.direct:32400",)


def test_an_address_in_the_house_of_a_friend_is_not_ours():
    assert _addresses({"connections": [HOME, AWAY]}) == ("https://1-2-3-4.x.plex.direct:32400",)
    same_house = {"publicAddressMatches": True, "connections": [HOME, AWAY]}
    assert len(_addresses(same_house)) == 3


def test_strange_addresses_are_ignored():
    assert _addresses({"owned": True, "connections": [at("file:///etc/passwd"), {}]}) == ()
    assert _addresses({"owned": True}) == ()


def test_the_name_of_the_computer_fits_in_a_header():
    headers = ME.headers("secret")
    assert headers["X-Plex-Device-Name"] == "L?on?s laptop"
    assert headers["X-Plex-Token"] == "secret"
    assert "X-Plex-Token" not in ME.headers()


@pytest.fixture
def refuse(monkeypatch):
    def with_status(status):
        def urlopen(request, timeout):
            raise urllib.error.HTTPError(request.full_url, status, "", Message(), None)

        monkeypatch.setattr(module.urllib.request, "urlopen", urlopen)
        return PlexCloud(ME)

    return with_status


def test_a_code_that_is_gone_has_expired(refuse):
    with pytest.raises(CrateError, match="error_sign_in_expired"):
        refuse(404).accepted(Ticket("1", "c", "u"))


def test_a_refused_token_needs_a_new_sign_in(refuse):
    with pytest.raises(NotSignedIn):
        refuse(401).servers("old")


@pytest.mark.parametrize("status", [429, 500, 503])
def test_trouble_at_plex_is_not_the_fault_of_the_person(refuse, status):
    with pytest.raises(ServerAway):
        refuse(status).person("token")


def test_no_internet_is_not_a_wrong_token(monkeypatch):
    def urlopen(request, timeout):
        raise urllib.error.URLError("no route")

    monkeypatch.setattr(module.urllib.request, "urlopen", urlopen)
    with pytest.raises(ServerAway):
        PlexCloud(ME).person("token")
