from conftest import FakeApi, no_sleep

from ingest.players import run_players


def test_run_players_fetches_and_saves_each_landing_separately() -> None:
    api = FakeApi({})
    result = run_players([8473512, 8481596], api.fetch, api.save, sleep=no_sleep)
    assert api.batches == [["/v1/player/8473512/landing"], ["/v1/player/8481596/landing"]]
    assert (result.stored, result.failed, result.ok) == (2, [], True)


def test_run_players_failure_does_not_stop_the_run() -> None:
    api = FakeApi({}, broken={"/v1/player/1/landing"})
    result = run_players([1, 2], api.fetch, api.save, sleep=no_sleep)
    assert result.failed == [1]
    assert result.stored == 1
    assert not result.ok


def test_run_players_pauses_before_each_request() -> None:
    pauses: list[float] = []
    api = FakeApi({})
    run_players([1, 2, 3], api.fetch, api.save, sleep=pauses.append)
    assert pauses == [0.5] * 3
