"""Signing in once, choosing at most once, and coming back by itself."""

import pytest

from crate.application.session import Session
from crate.domain.errors import CrateError, NotSignedIn, ServerAway
from crate.domain.music import Library
from tests.fakes import (
    FakeAccount,
    FakeFinder,
    FakeNews,
    FakeServer,
    FakeSettings,
    card,
    make_page,
)


class World:
    def __init__(self, *servers, token="t", **settings):
        self.servers = servers or (FakeServer(pages=[make_page()]),)
        self.account = FakeAccount([card(s) for s in self.servers])
        self.finder = FakeFinder(*self.servers)
        self.settings = FakeSettings(**settings)
        if token:
            self.settings.keep_secret("token", token)
        self.later = []
        self.session = Session(
            self.account, self.finder, self.settings, FakeNews(), self.later.append, lambda s: None
        )

    def run(self):
        """Do what is waiting in the background, but not the retries it starts."""
        waiting, self.later[:] = list(self.later), []
        for task in waiting:
            task()


def test_a_first_visit_asks_for_a_sign_in():
    world = World(token=None)
    world.session.start()
    assert world.session.state == "signed_out"


def test_signing_in_leads_to_the_music():
    world = World(token=None)
    world.account.answers = [None, None, "new-token"]
    assert world.session.sign_in().startswith("https://plex.example")
    assert world.session.state == "signing_in"
    world.run()
    assert world.session.state == "ready"
    assert world.session.person == "Léon"
    assert [a.title for a in world.session.albums()] == ["Album"]
    assert world.settings.secret("token") == "new-token"


def test_an_expired_code_says_so():
    world = World(token=None)
    world.account.answers = [None, CrateError("error_sign_in_expired")]
    world.session.sign_in()
    world.run()
    assert world.session.state == "signed_out"
    assert world.session.error.key == "error_sign_in_expired"


def test_a_lost_connection_does_not_end_the_sign_in():
    world = World(token=None)
    world.account.answers = [ServerAway("plex.tv"), "new-token"]
    world.session.sign_in()
    world.run()
    assert world.session.state == "ready"


def test_a_cancelled_sign_in_is_over():
    world = World(token=None)
    world.account.answers = ["new-token"]
    world.session.sign_in()
    world.session.stop_signing_in()
    world.run()
    assert world.session.state == "signed_out"
    assert world.settings.secret("token") is None


def test_one_server_with_one_library_needs_no_question():
    world = World()
    world.session.start()
    world.run()
    assert world.session.state == "ready"
    assert world.session.library == Library("3", "Music")


def test_two_libraries_are_a_question_once():
    server = FakeServer(
        pages=[make_page()], libraries=[Library("3", "Music"), Library("4", "Kids")]
    )
    world = World(server)
    world.session.start()
    world.run()
    assert world.session.state == "choosing"
    assert [c.title for c in world.session.choices] == ["Music", "Kids"]
    world.session.choose("s", "4")
    world.run()
    assert world.session.library.title == "Kids"

    again = World(server, server="s", library="4")
    again.session.start()
    again.run()
    assert (again.session.state, again.session.library.title) == ("ready", "Kids")


def test_only_offered_libraries_can_be_chosen():
    world = World()
    with pytest.raises(CrateError, match="error_not_found"):
        world.session.choose("s", "99")


def test_a_server_that_is_off_is_named_and_tried_again():
    server = FakeServer(pages=[make_page()])
    server.away = True
    world = World(server, server_name="Maison")
    world.session.start()
    world.run()
    assert world.session.state == "away"
    assert world.session.error.values == {"name": "Maison"}
    server.away = False
    world.run()
    assert world.session.state == "ready"


def test_music_plays_on_without_internet():
    server = FakeServer(pages=[make_page()])
    world = World(server)
    world.session.start()
    world.run()
    world.account.away = True
    world.session.reconnect()
    world.run()
    assert world.session.state == "ready"
    assert world.finder.asked[-1].token == "server-token"


def test_a_revoked_token_asks_for_a_sign_in():
    world = World(token="revoked")
    world.session.start()
    world.run()
    assert world.session.state == "signed_out"
    assert isinstance(world.session.error, NotSignedIn)
    assert world.settings.secret("token") is None


def test_signing_out_forgets_everything():
    world = World()
    world.session.start()
    world.run()
    world.session.sign_out()
    assert world.session.state == "signed_out"
    assert world.account.left == ["t"]
    assert not any(world.settings.secrets.values())
    assert world.session.albums() == []


def test_a_server_that_leaves_is_looked_for():
    world = World()
    world.session.start()
    world.run()
    world.servers[0].away = True
    with pytest.raises(ServerAway):
        world.session.album("1")
    assert world.session.state == "connecting"
    world.servers[0].away = False
    world.run()
    assert world.session.state == "ready"


def test_new_albums_appear_on_refresh():
    server = FakeServer(pages=[make_page("1")])
    world = World(server)
    world.session.start()
    world.run()
    server.pages["2"] = make_page("2", title="New")
    world.session.refresh()
    assert [a.title for a in world.session.albums()] == ["Album", "New"]


def test_an_account_without_music_says_so():
    world = World(FakeServer(libraries=[]))
    world.session.start()
    world.run()
    assert world.session.error.key == "error_no_music"


def test_an_empty_search_asks_nothing():
    world = World()
    world.session.start()
    world.run()
    world.servers[0].away = True
    assert world.session.search("   ").songs == []
