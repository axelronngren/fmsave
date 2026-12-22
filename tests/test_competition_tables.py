from __future__ import annotations

import pytest

import fmsave
import fmsave._save as save_module
from fmsave.readers.competition_tables import (
    build_competition_rows,
    find_competition_tables_layout,
    find_team_tables,
    link_competition,
    parse_frame,
    read_raw_competition_tables,
)
from tests.fixtures.career import (
    FIRST_COMPETITION_ID,
    NORTHBRIDGE_TEAM_A,
    PLAYER_A_PINDEX,
    SOUTHPORT_TEAM,
    career_fragment,
)
from tests.fixtures.competition_tables import (
    PLAYER_FIELDS,
    PLAYER_GAP_BYTES,
    TEAM_HEAD_FIELDS,
    TEAM_TAIL_FIELDS,
    competition_frame,
    player_record_bytes,
    player_table_bytes,
    team_record_bytes,
    team_table_bytes,
)

BUILD = "27.2.1+2536568"
LAYOUT = find_competition_tables_layout(BUILD)
TEAM_A = 70001
TEAM_B = 70002
PLAYER_A_KEY = 101
PLAYER_B_KEY = 102
COMPETITION_ID = 42


def sample_player_values() -> dict[str, int | float | None]:
    values: dict[str, int | float | None] = {}
    for index, (name, (_, code, scale)) in enumerate(PLAYER_FIELDS.items(), start=1):
        if name in ("highest_rating", "lowest_rating"):
            values[name] = 8.5 if name == "highest_rating" else 5.5
        elif "f" in code:
            values[name] = round(1.1 + index / 100, 2)
        elif "I" in code:
            values[name] = 500 + index
        elif "H" in code:
            values[name] = 20 + index
        else:
            values[name] = (index % 200) + 1
    # Keep the sentinel path for a separate test; these are normal ratings.
    values["highest_rating"] = 8.5
    values["lowest_rating"] = 5.5
    return values


def sample_team_values() -> tuple[dict[str, int | float], dict[str, int | float]]:
    head: dict[str, int | float] = {}
    for index, (name, (_, code)) in enumerate(TEAM_HEAD_FIELDS.items()):
        if name == "team_id":
            head[name] = TEAM_A
        elif "f" in code:
            head[name] = round(0.5 + index / 10, 2)
        elif "I" in code:
            head[name] = 1000 + index
        elif "H" in code:
            head[name] = 100 + index
        else:
            head[name] = (index % 200) + 1
    tail: dict[str, int | float] = {}
    for index, (name, (_, code)) in enumerate(TEAM_TAIL_FIELDS.items()):
        if "f" in code:
            tail[name] = round(0.25 + index / 10, 2)
        elif "H" in code:
            tail[name] = 100 + index
        else:
            tail[name] = (index % 200) + 1
    return head, tail


def parse_one(
    *,
    frame: bytes,
    known_keys: frozenset[int] = frozenset({PLAYER_A_KEY}),
    team_ids: tuple[int, ...] = (TEAM_A,),
    player_keys: dict[int, tuple[int, str | None]] | None = None,
    teams_by_competition: dict[int, frozenset[int]] | None = None,
):
    raw = parse_frame(frame, 0, known_keys, LAYOUT)
    result = read_raw_competition_tables(((0, frame),), 1, known_keys, LAYOUT)
    if player_keys is None:
        player_keys = {PLAYER_A_KEY: (900001, "Alex Example")}
    if teams_by_competition is None:
        teams_by_competition = {COMPETITION_ID: frozenset(team_ids)}
    return raw, result


def build_rows(
    frame: bytes,
    *,
    known_keys: frozenset[int],
    player_keys: dict[int, tuple[int, str | None]],
    teams_by_competition: dict[int, frozenset[int]],
):
    result = read_raw_competition_tables(((0, frame),), 1, known_keys, LAYOUT)
    return build_competition_rows(
        result,
        LAYOUT,
        teams_by_competition,
        player_keys,
        {TEAM_A: (5001, 0), TEAM_B: (5002, 1)},
        {
            5001: fmsave.Club(
                5001,
                "Northbridge FC",
                "Northbridge",
                3,
                3,
                None,
                (),
                None,
                None,
                None,
                None,
            )
        },
    )


def test_a_frame_with_one_team_table_and_one_player_table_reads_back_every_field() -> None:
    head, tail = sample_team_values()
    team_record = team_record_bytes(
        team_id=TEAM_A,
        head_values=head,
        tail_values=tail,
        forms=((3, 2, 1), (3, 0), (1, 2, 3, 0, 2)),
        streak_lengths=(1, 2, 3, 4, 5, 6, 7),
    )
    player_values = sample_player_values()
    player_record = player_record_bytes(
        player_key=PLAYER_A_KEY, team_id=TEAM_A, values=player_values
    )
    frame = competition_frame(
        team_tables=(team_table_bytes((team_record,)),),
        player_tables={0: player_table_bytes((player_record,))},
    )
    raw, _result = parse_one(frame=frame)
    assert len(raw.team_tables) == 1
    assert raw.player_tables[0] is not None
    team_rows, player_rows = build_rows(
        frame,
        known_keys=frozenset({PLAYER_A_KEY}),
        player_keys={PLAYER_A_KEY: (900001, "Alex Example")},
        teams_by_competition={COMPETITION_ID: frozenset({TEAM_A})},
    )
    assert len(team_rows) == 1 and len(player_rows) == 1
    team = team_rows[0]
    assert team.competition_id == COMPETITION_ID
    assert team.club_uid == 5001
    assert team.club_name == "Northbridge FC"
    for name in TEAM_HEAD_FIELDS:
        if name == "team_id":
            continue
        expected = head[name]
        actual = getattr(team, name)
        if isinstance(expected, float):
            assert actual == pytest.approx(expected, abs=1e-5)
        else:
            assert actual == expected
    for name in TEAM_TAIL_FIELDS:
        expected = tail[name]
        actual = getattr(team, name)
        if isinstance(expected, float):
            assert actual == pytest.approx(expected, abs=1e-5)
        else:
            assert actual == expected
    assert (team.form_all, team.form_home, team.form_away) == (
        (3, 2, 1),
        (3, 0),
        (1, 2, 3, 0, 2),
    )
    assert (
        team.won_streak,
        team.lost_streak,
        team.without_losing_streak,
        team.without_winning_streak,
        team.without_conceding_streak,
        team.without_scoring_streak,
        team.scored_streak,
    ) == (1, 2, 3, 4, 5, 6, 7)
    player = player_rows[0]
    assert (player.player_key, player.player_uid, player.player_name) == (
        PLAYER_A_KEY,
        900001,
        "Alex Example",
    )
    assert (player.competition_id, player.team_id, player.club_uid) == (
        COMPETITION_ID,
        TEAM_A,
        5001,
    )
    for name in PLAYER_FIELDS:
        expected = player_values[name]
        actual = getattr(player, name)
        if isinstance(expected, float):
            assert actual == pytest.approx(expected, abs=1e-5), name
        else:
            assert actual == expected, name
    assert player.average_rating == pytest.approx(player.rating_sum / 10 / player.rated_appearances)
    assert player.starts == player.appearances - player.substitute_appearances
    assert player.expected_saves == pytest.approx(
        player.shots_on_target_faced - player.expected_goals_faced_for_saves
    )
    assert player.expected_goals_prevented == pytest.approx(
        player.expected_goals_on_target_faced - player.goals_allowed
    )
    assert player.expected_goals_prevented_leaderboard == pytest.approx(
        player.expected_goals_faced_for_saves - player.goals_allowed
    )


def test_team_records_with_form_lists_of_zero_one_and_five_entries_share_a_table() -> None:
    records = (
        team_record_bytes(team_id=TEAM_A, forms=((), (), ())),
        team_record_bytes(team_id=TEAM_B, forms=((3,), (0,), (1,))),
        team_record_bytes(
            team_id=70003,
            forms=((3, 2, 1, 0, 3), (2, 2, 1, 0, 3), (0, 1, 2, 3, 2)),
        ),
    )
    frame = competition_frame(team_tables=(team_table_bytes(records),))
    raw = parse_frame(frame, 0, frozenset(), LAYOUT)
    assert len(raw.team_tables) == 1
    assert len(raw.team_tables[0].records) == 3
    assert raw.team_tables[0].records[0]["form_all"] == ()
    assert raw.team_tables[0].records[1]["form_all"] == (3,)
    assert raw.team_tables[0].records[2]["form_all"] == (3, 2, 1, 0, 3)


def test_a_form_list_count_of_six_or_a_streak_byte_that_is_not_three_rejects_the_table() -> None:
    bad_form = team_record_bytes(team_id=TEAM_A, forms=((1, 2, 3, 0, 2, 1), (), ()))
    bad_streak = team_record_bytes(team_id=TEAM_A, streak_markers=(3, 3, 3, 4, 3, 3, 3))
    for record in (bad_form, bad_streak):
        frame = competition_frame(team_tables=(team_table_bytes((record,)),))
        assert find_team_tables(frame, LAYOUT) == ()


def test_two_team_tables_in_one_frame_take_a_player_table_only_after_the_second() -> None:
    first = team_record_bytes(team_id=TEAM_A)
    second = team_record_bytes(team_id=TEAM_B)
    player = player_record_bytes(player_key=PLAYER_A_KEY, team_id=TEAM_B)
    frame = competition_frame(
        team_tables=(team_table_bytes((first,)), team_table_bytes((second,))),
        player_tables={1: player_table_bytes((player,))},
    )
    raw = parse_frame(frame, 0, frozenset({PLAYER_A_KEY}), LAYOUT)
    assert len(raw.team_tables) == 2
    assert raw.player_tables[0] is None
    assert raw.player_tables[1] is not None
    assert raw.player_tables[1].records[0]["team_id"] == TEAM_B


@pytest.mark.parametrize(
    ("player_records", "known_keys"),
    [
        pytest.param(
            (
                player_record_bytes(player_key=PLAYER_A_KEY, team_id=TEAM_A),
                player_record_bytes(player_key=PLAYER_A_KEY, team_id=TEAM_A),
            ),
            frozenset({PLAYER_A_KEY}),
            id="repeated-key",
        ),
        pytest.param(
            (player_record_bytes(player_key=999, team_id=TEAM_A),),
            frozenset({PLAYER_A_KEY}),
            id="unknown-key",
        ),
        pytest.param(
            (player_record_bytes(player_key=PLAYER_A_KEY, team_id=TEAM_B),),
            frozenset({PLAYER_A_KEY}),
            id="team-outside",
        ),
    ],
)
def test_a_bad_candidate_player_position_is_rejected(
    player_records, known_keys: frozenset[int]
) -> None:
    team = team_table_bytes((team_record_bytes(team_id=TEAM_A),))
    bad_table = player_table_bytes(player_records)
    frame = competition_frame(team_tables=(team,), player_tables={0: bad_table})
    raw = parse_frame(frame, 0, known_keys, LAYOUT)
    assert raw.player_tables[0] is None
    # A later valid candidate after the same team table is accepted instead.
    good_record = player_record_bytes(player_key=PLAYER_A_KEY, team_id=TEAM_A)
    good_table = player_table_bytes((good_record,))
    later_frame = competition_frame(
        team_tables=(team,),
        player_tables={0: bad_table + bytes(PLAYER_GAP_BYTES) + good_table},
    )
    later_raw = parse_frame(later_frame, 0, known_keys, LAYOUT)
    assert later_raw.player_tables[0] is not None


def test_a_frame_with_a_team_table_and_no_player_table_gives_team_rows_only() -> None:
    frame = competition_frame(team_tables=(team_table_bytes((team_record_bytes(team_id=TEAM_A),)),))
    raw, _result = parse_one(frame=frame)
    assert raw.player_tables == (None,)
    team_rows, player_rows = build_rows(
        frame,
        known_keys=frozenset(),
        player_keys={},
        teams_by_competition={COMPETITION_ID: frozenset({TEAM_A})},
    )
    assert len(team_rows) == 1
    assert player_rows == ()


def test_competition_overlap_below_ninety_percent_leaves_the_id_empty() -> None:
    assert link_competition({1, 2, 3, 4}, {7: frozenset({1, 2, 3, 5})}, 0.9) is None
    assert link_competition({1, 2, 3, 4}, {7: frozenset({1, 2, 3, 4})}, 0.9) == 7
    frame = competition_frame(team_tables=(team_table_bytes((team_record_bytes(team_id=TEAM_A),)),))
    result = read_raw_competition_tables(((0, frame),), 1, frozenset(), LAYOUT)
    rows, _ = build_competition_rows(
        result,
        LAYOUT,
        {9: frozenset({TEAM_A, TEAM_B, 70003})},
        {},
        {},
        {},
    )
    assert rows[0].competition_id is None


def test_highest_and_lowest_rating_treat_255_as_none() -> None:
    record = player_record_bytes(
        player_key=PLAYER_A_KEY,
        team_id=TEAM_A,
        values={"highest_rating": None, "lowest_rating": None},
    )
    frame = competition_frame(
        team_tables=(team_table_bytes((team_record_bytes(team_id=TEAM_A),)),),
        player_tables={0: player_table_bytes((record,))},
    )
    _team_rows, player_rows = build_rows(
        frame,
        known_keys=frozenset({PLAYER_A_KEY}),
        player_keys={PLAYER_A_KEY: (900001, "Alex Example")},
        teams_by_competition={COMPETITION_ID: frozenset({TEAM_A})},
    )
    assert player_rows[0].highest_rating is None
    assert player_rows[0].lowest_rating is None


def test_competition_tables_are_only_available_on_the_tested_build() -> None:
    with pytest.raises(fmsave.UnsupportedGameError):
        find_competition_tables_layout("26.3.2+2329565")
    with pytest.raises(fmsave.UnsupportedGameError):
        find_competition_tables_layout("27.2.0+2531741")


def test_save_readers_return_the_linked_team_and_player_rows(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    team_records = (
        team_record_bytes(team_id=NORTHBRIDGE_TEAM_A),
        team_record_bytes(team_id=SOUTHPORT_TEAM),
        team_record_bytes(team_id=70006),
    )
    player_record = player_record_bytes(player_key=PLAYER_A_PINDEX + 1, team_id=SOUTHPORT_TEAM)
    frame = competition_frame(
        team_tables=(team_table_bytes(team_records),),
        player_tables={0: player_table_bytes((player_record,))},
    )
    save_path = career_fragment(season_stats_section=frame).write(tmp_path / "career.fm")
    monkeypatch.setattr(save_module, "find_competition_tables_layout", lambda _build: LAYOUT)
    with fmsave.open(save_path) as career_save:
        team_table = career_save.competition_team_stats()
        player_table = career_save.competition_player_stats()
        assert career_save.competition_team_stats() is team_table
        assert career_save.competition_player_stats() is player_table
    assert [row.team_id for row in team_table] == [
        NORTHBRIDGE_TEAM_A,
        SOUTHPORT_TEAM,
        70006,
    ]
    assert {row.competition_id for row in team_table} == {FIRST_COMPETITION_ID}
    assert len(player_table) == 1
    assert player_table[0].player_uid == 900001
    assert player_table[0].team_id == SOUTHPORT_TEAM
    assert player_table[0].competition_id == FIRST_COMPETITION_ID
