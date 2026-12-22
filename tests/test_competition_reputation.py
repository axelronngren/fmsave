from __future__ import annotations

import pytest

import fmsave
from fmsave.export import column_names
from fmsave.models.competitions import Competition
from fmsave.readers.competition_reputation import (
    find_competition_reputation_layout,
    read_competition_reputations,
)
from fmsave.readers.competitions import find_competition_id_pair_layout
from tests.fixtures.competition_reputation import (
    NO_OWN_ID,
    game_db_with_record,
    reputation_record_bytes,
)

BUILD = "27.2.1+2536568"
LAYOUT = find_competition_reputation_layout(4000, BUILD)
ID_PAIR_LAYOUT = find_competition_id_pair_layout(None, BUILD)
PREVIOUS_ID = 900
PREVIOUS_DATABASE_ID = 12_000
COMPETITION_ID = 901
DATABASE_ID = 12_001


def example_competition() -> Competition:
    return Competition(
        id=COMPETITION_ID,
        database_id=DATABASE_ID,
        name=None,
        stage_ids=(),
    )


def read_one(record: bytes, *, competition: Competition | None = None):
    game_db = game_db_with_record(
        previous_id=PREVIOUS_ID,
        previous_database_id=PREVIOUS_DATABASE_ID,
        record=record,
    )
    return read_competition_reputations(
        game_db=game_db,
        competitions=(example_competition() if competition is None else competition,),
        id_pair_layout=ID_PAIR_LAYOUT,
        layout=LAYOUT,
    )


def test_a_normal_record_reads_its_reputation_and_rank() -> None:
    rows, stats = read_one(
        reputation_record_bytes(
            competition_id=COMPETITION_ID,
            nation_id=44,
            reputation=137,
            rank=23,
        )
    )
    assert stats.records == 1
    assert stats.skipped == 0
    (row,) = rows
    assert row == fmsave.CompetitionReputation(
        competition_id=COMPETITION_ID,
        database_id=DATABASE_ID,
        nation_id=44,
        reputation=137,
        confederation_rank=23,
    )
    assert column_names(fmsave.CompetitionReputation) == (
        "competition_id",
        "database_id",
        "nation_id",
        "reputation",
        "confederation_rank",
    )
    for field_name in column_names(fmsave.CompetitionReputation):
        assert fmsave.field_status(fmsave.CompetitionReputation, field_name) == "unconfirmed"


def test_an_empty_rank_reads_as_none() -> None:
    rows, stats = read_one(
        reputation_record_bytes(
            competition_id=COMPETITION_ID,
            reputation=137,
            rank=0xFFFF,
        )
    )
    assert stats.records == 1
    assert rows[0].confederation_rank is None


def test_a_reputation_above_two_hundred_is_skipped() -> None:
    rows, stats = read_one(
        reputation_record_bytes(
            competition_id=COMPETITION_ID,
            reputation=201,
            rank=1,
        )
    )
    assert rows == ()
    assert stats.skipped == 1
    assert stats.skipped_reputation_range == 1


def test_two_reputation_values_that_disagree_are_skipped() -> None:
    rows, stats = read_one(
        reputation_record_bytes(
            competition_id=COMPETITION_ID,
            reputation=137,
            second_reputation=138,
        )
    )
    assert rows == ()
    assert stats.skipped == 1
    assert stats.skipped_reputation_disagreement == 1


def test_a_wrong_own_id_is_skipped() -> None:
    rows, stats = read_one(
        reputation_record_bytes(
            competition_id=COMPETITION_ID,
            own_id=b"\x01\x03" + (COMPETITION_ID + 1).to_bytes(4, "little"),
        )
    )
    assert rows == ()
    assert stats.skipped == 1
    assert stats.skipped_own_id == 1


def test_an_empty_own_id_record_is_kept() -> None:
    rows, stats = read_one(
        reputation_record_bytes(
            competition_id=COMPETITION_ID,
            own_id=NO_OWN_ID,
            reputation=0,
            rank=0xFFFF,
        )
    )
    assert stats.records == 1
    assert rows[0].reputation == 0
    assert rows[0].confederation_rank is None


def test_a_competition_with_no_previous_footer_is_skipped() -> None:
    record = reputation_record_bytes(competition_id=COMPETITION_ID)
    rows, stats = read_competition_reputations(
        game_db=record,
        competitions=(example_competition(),),
        id_pair_layout=ID_PAIR_LAYOUT,
        layout=LAYOUT,
    )
    assert rows == ()
    assert stats.skipped == 1
    assert stats.skipped_no_previous_footer == 1


def test_a_rank_list_above_the_limit_is_skipped() -> None:
    rows, stats = read_one(
        reputation_record_bytes(
            competition_id=COMPETITION_ID,
            rank_count=101,
            rank_entries=bytes(101 * 2),
        )
    )
    assert rows == ()
    assert stats.skipped_rank_list == 1


def test_other_builds_have_no_competition_reputation_layout() -> None:
    with pytest.raises(fmsave.UnsupportedGameError):
        find_competition_reputation_layout(4000, "27.2.0+2531741")
