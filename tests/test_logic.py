"""Pure logic tests (winner selection, switch hysteresis, TRV targets)."""

import pytest

from custom_components.cloudless_multiroom_thermostat.logic import (
    RoomDemand,
    remote_option,
    round_to_step,
    select_winner,
    switch_should_run,
    trv_target,
)


def room(rid, heating=True, target=20.0, current=19.0):
    return RoomDemand(rid, rid.title(), heating, target, current)


def test_largest_positive_demand_wins():
    w = select_winner([room("a", target=20, current=19), room("b", target=21, current=18)], 10, None)
    assert w.room_id == "b"
    assert w.target == 21
    assert w.delta == 3


def test_rooms_not_heating_are_ignored():
    w = select_winner([room("a", heating=False, target=25, current=15), room("b")], 10, None)
    assert w.room_id == "b"


def test_rule0_overshoot_only_reports_off():
    w = select_winner([room("a", target=18, current=19.5)], 10, None)
    assert w.room_id is None
    assert w.name == "Off"
    assert w.target == 10
    assert w.current == 19.5
    assert w.delta == -1.5


def test_room_exactly_at_target_fills_current():
    """After a restart there is no fallback; a room at target still gives the heat source a current."""
    w = select_winner([room("a", target=18, current=18.0)], 10, None)
    assert w.room_id is None
    assert w.name == "Off"
    assert w.target == 10
    assert w.current == 18.0
    assert w.delta == 0
    w = select_winner([room("a", target=18, current=18.0), room("b", target=18, current=18.4)], 10, None)
    assert w.current == 18.4, "the largest overshoot still wins over a room at target"


def test_no_rooms_keeps_fallback_current():
    w = select_winner([], 10, 17.2)
    assert w.room_id is None
    assert w.current == 17.2


def test_missing_temperature_has_no_demand():
    w = select_winner([room("a", current=None)], 10, None)
    assert w.room_id is None


def test_room_that_does_not_drive_never_wins():
    hall = RoomDemand("hall", "Hall", True, 20.0, 15.0, drives=False)
    assert select_winner([hall, room("a", target=20, current=19.5)], 10, None).room_id == "a"
    assert select_winner([hall], 10, None).room_id is None
    assert switch_should_run([hall], currently_on=False, hysteresis=0.3) is False
    assert switch_should_run([hall], currently_on=True, hysteresis=0.3) is False


def test_switch_hysteresis():
    rooms = [room("a", target=20, current=19.8)]
    assert switch_should_run(rooms, currently_on=False, hysteresis=0.3) is False
    assert switch_should_run(rooms, currently_on=True, hysteresis=0.3) is True
    assert switch_should_run([room("a", target=20, current=20)], True, 0.3) is False
    assert switch_should_run([room("a", target=20, current=19.7)], False, 0.3) is True


def test_trv_target_buffer_step_and_clamp():
    assert trv_target(20, True, 1.0, 0.5, 5, 30) == 21
    assert trv_target(20, False, 1.0, 0.5, 5, 30) == 20
    assert trv_target(20.3, False, 0, 0.5, 5, 30) == 20.5
    assert trv_target(29.5, True, 1.0, 0.5, 5, 30) == 30
    assert round_to_step(19.26, None) == 19.3


def test_switch_rounds_the_gap_like_the_winner():
    # 0.01 below target rounds to 0.0: nobody calls for heat, so the relay stops
    rooms = [room("a", target=18, current=17.99)]
    assert select_winner(rooms, 10, None).room_id is None
    assert switch_should_run(rooms, currently_on=True, hysteresis=0.3) is False


def test_remote_option_trvzb():
    opts = ["local_temperature", "remote_temperature", "remote_source_offline"]
    assert remote_option(opts) == "remote_temperature"


def test_remote_option_external_names():
    assert remote_option(["internal", "external"]) == "external"


def test_remote_option_ambiguous_or_missing():
    assert remote_option(["external", "external_2"]) is None
    assert remote_option(["local_temperature"]) is None
    assert remote_option(None) is None


# Edge cases found by mutation testing (#224)


def test_no_rooms_reports_off_with_off_temperature():
    w = select_winner([], 10, 18.5)
    assert w.room_id is None
    assert w.name == "Off"
    assert w.target == 10
    assert w.current == 18.5
    assert w.delta == 0.0


def test_a_small_demand_still_wins():
    w = select_winner([room("a", target=20, current=19.5)], 10, None)
    assert w.room_id == "a"
    assert w.name == "A"
    assert w.current == 19.5
    assert w.delta == 0.5


def test_tie_keeps_the_first_room():
    w = select_winner([room("a", target=20, current=19), room("b", target=21, current=20)], 10, None)
    assert w.room_id == "a"


def test_demand_beats_an_earlier_room_at_target():
    w = select_winner([room("a", target=20, current=20), room("b", target=20, current=19.5)], 10, None)
    assert w.room_id == "b"
    assert w.delta == 0.5


def test_demand_beats_a_bigger_overshoot_first():
    w = select_winner([room("a", target=18, current=21), room("b", target=20, current=19.9)], 10, None)
    assert w.room_id == "b"


def test_largest_overshoot_fills_current_without_demand():
    rooms = [room("a", target=20, current=20.4), room("b", target=20, current=21.5), room("c", target=20, current=20.2)]
    w = select_winner(rooms, 10, None)
    assert w.room_id is None
    assert w.current == 21.5
    assert w.delta == -1.5


def test_equal_overshoot_keeps_the_first_room():
    rooms = [room("a", target=20, current=21), room("b", target=19, current=20)]
    w = select_winner(rooms, 10, None)
    assert w.current == 21


def test_round_to_step_zero_step_falls_back():
    assert round_to_step(20.04, 0) == 20.0
    assert round_to_step(20.04, None) == 20.0


def test_round_to_step_two_decimals():
    assert round_to_step(20.3, 0.333) == 20.31


def test_trv_target_clamps_low_and_high():
    assert trv_target(4.0, False, 1.0, 0.5, 5.0, 30.0) == 5.0
    assert trv_target(35.0, False, 1.0, 0.5, 5.0, 30.0) == 30.0


def test_room_at_target_does_not_replace_a_bigger_overshoot():
    w = select_winner([room("a", target=20, current=21), room("b", target=20, current=20)], 10, None)
    assert w.current == 21


def test_overshoot_never_replaces_a_room_with_demand():
    w = select_winner([room("a", target=20, current=19.5), room("b", target=18, current=20)], 10, None)
    assert w.room_id == "a"
    assert w.current == 19.5


def test_remote_option_skips_lost_and_fallback_states():
    assert remote_option(["local", "remote", "remote_lost"]) == "remote"
    assert remote_option(["local", "remote", "remote_fallback"]) == "remote"
    assert remote_option(["local", "remote", "external_offline"]) == "remote"


# The winner keeps its place between two equally cold rooms (#561)


@pytest.mark.parametrize(("other", "winner"), [(18.9, "a"), (18.8, "b"), (18.0, "b")])
def test_winner_keeps_its_place_until_another_is_clearly_colder(other: float, winner: str) -> None:
    rooms = [room("a", target=20, current=19), room("b", target=20, current=other)]
    w = select_winner(rooms, 10, None, "a")
    assert w.room_id == winner
    assert w.delta == round(20 - (19 if winner == "a" else other), 1)


def test_winner_keeps_its_place_on_a_tie_wherever_it_is_listed() -> None:
    rooms = [room("a", target=20, current=19), room("b", target=20, current=19)]
    assert select_winner(rooms, 10, None, "b").room_id == "b"


@pytest.mark.parametrize(
    "previous",
    [
        room("p", target=20, current=20),
        room("p", heating=False, target=20, current=19),
        room("p", target=20, current=None),
        RoomDemand("p", "P", True, 20.0, 19.0, drives=False),
    ],
)
def test_a_previous_winner_without_demand_loses_its_place(previous: RoomDemand) -> None:
    rooms = [previous, room("a", target=20, current=19.9)]
    assert select_winner(rooms, 10, None, "p").room_id == "a"
