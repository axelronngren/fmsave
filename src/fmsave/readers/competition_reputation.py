"""Competition reputation and confederation rank, from the game database."""

from __future__ import annotations

import struct
from collections.abc import Iterable, Mapping

from fmsave._errors import UnsupportedGameError
from fmsave._layouts import (
    CompetitionIdPairLayout,
    CompetitionReputationLayout,
    find_layout,
)
from fmsave._layouts.fm27_27_2_1 import BUILD as FM27_27_2_1_BUILD
from fmsave._reader_stats import CompetitionReputationStats
from fmsave.models.competition_reputation import CompetitionReputation
from fmsave.models.competitions import Competition
from fmsave.readers._common import GAME_DB_SECTION
from fmsave.readers.competitions import locate_competition_database_ids

SUPPORTED_BUILD = FM27_27_2_1_BUILD
_FOOTER = struct.Struct("<III")
_U32 = struct.Struct("<I")
_U16 = struct.Struct("<H")


def find_competition_reputation_layout(
    game_db_schema: int | None, build: str
) -> CompetitionReputationLayout:
    """The competition-reputation layout, available only on the tested FM27 build."""
    if build != SUPPORTED_BUILD:
        raise UnsupportedGameError(
            f"competition reputation is only supported on FM27 build {SUPPORTED_BUILD}, not {build}"
        )
    match = find_layout(CompetitionReputationLayout, GAME_DB_SECTION, game_db_schema, build)
    if not match.exact:
        raise UnsupportedGameError(
            f"competition reputation needs the FM27 build {SUPPORTED_BUILD} game_db layout"
        )
    return match.layout


def find_footers(
    *,
    game_db: bytes,
    database_ids: Mapping[int, int],
    constant_bytes: tuple[tuple[int, int], ...],
    footer_bytes: int = 12,
) -> dict[int, int]:
    """Locate each id-pair footer at the start of the record it ends."""
    footers: dict[int, int] = {}
    position = 0
    buffer_length = len(game_db)
    for entity_id in sorted(database_ids):
        database_id = database_ids[entity_id]
        footer = _FOOTER.pack(entity_id, database_id, database_id)
        found = game_db.find(footer, position)
        while found >= 0 and any(
            found + offset < 0
            or found + offset >= buffer_length
            or game_db[found + offset] != value
            for offset, value in constant_bytes
        ):
            found = game_db.find(footer, found + 1)
        if found >= 0:
            footers[entity_id] = found
            position = found + footer_bytes
    return footers


def _parse_record(
    *,
    game_db: bytes,
    start: int,
    competition_id: int,
    database_id: int,
    layout: CompetitionReputationLayout,
) -> tuple[CompetitionReputation | None, str | None]:
    buffer_length = len(game_db)
    count_at = start + layout.rank_list_count_offset
    if count_at < 0 or count_at + layout.rank_count_bytes > buffer_length:
        return None, "truncated"
    rank_count = int.from_bytes(game_db[count_at : count_at + layout.rank_count_bytes], "little")
    if rank_count > layout.maximum_rank_list_entries:
        return None, "rank_list"
    tail = count_at + layout.rank_count_bytes + rank_count * layout.rank_list_entry_bytes
    if tail < 0 or tail >= buffer_length:
        return None, "truncated"
    own_id = layout.own_id_marker + _U32.pack(competition_id)
    if not game_db.startswith((own_id, layout.no_own_id), tail):
        return None, "own_id"
    if (
        start + layout.nation_id_offset + _U32.size > buffer_length
        or start + layout.reputation_offset + _U16.size > buffer_length
        or start + layout.rank_offset + _U16.size > buffer_length
        or start + layout.second_reputation_offset + _U16.size > buffer_length
    ):
        return None, "truncated"
    nation_id = _U32.unpack_from(game_db, start + layout.nation_id_offset)[0]
    reputation = _U16.unpack_from(game_db, start + layout.reputation_offset)[0]
    second = _U16.unpack_from(game_db, start + layout.second_reputation_offset)[0]
    rank = _U16.unpack_from(game_db, start + layout.rank_offset)[0]
    if reputation > layout.maximum_reputation:
        return None, "reputation_range"
    if second not in (reputation, layout.empty_u16):
        return None, "reputation_disagreement"
    return (
        CompetitionReputation(
            competition_id=competition_id,
            database_id=database_id,
            nation_id=None if nation_id == layout.empty_u32 else nation_id,
            reputation=reputation,
            confederation_rank=None if rank == layout.empty_u16 else rank,
        ),
        None,
    )


def parse_record(
    *,
    game_db: bytes,
    start: int,
    competition_id: int,
    database_id: int,
    layout: CompetitionReputationLayout,
) -> CompetitionReputation | None:
    """One competition's row, or None when the record fails a rejection rule."""
    row, _reason = _parse_record(
        game_db=game_db,
        start=start,
        competition_id=competition_id,
        database_id=database_id,
        layout=layout,
    )
    return row


def read_competition_reputations(
    *,
    game_db: bytes,
    competitions: Iterable[Competition],
    id_pair_layout: CompetitionIdPairLayout,
    layout: CompetitionReputationLayout,
) -> tuple[tuple[CompetitionReputation, ...], CompetitionReputationStats]:
    """Read every decodable competition reputation and count skipped competitions by reason."""
    database_ids = locate_competition_database_ids(game_db, id_pair_layout)
    footers = find_footers(
        game_db=game_db,
        database_ids=database_ids,
        constant_bytes=id_pair_layout.constant_bytes,
        footer_bytes=layout.footer_bytes,
    )
    rows: list[CompetitionReputation] = []
    reasons: dict[str, int] = {}
    competition_count = 0
    for competition in competitions:
        competition_count += 1
        if competition.database_id is None:
            reasons["no_database_id"] = reasons.get("no_database_id", 0) + 1
            continue
        previous = footers.get(competition.id - 1)
        if previous is None:
            reasons["no_previous_footer"] = reasons.get("no_previous_footer", 0) + 1
            continue
        row, reason = _parse_record(
            game_db=game_db,
            start=previous + layout.footer_bytes,
            competition_id=competition.id,
            database_id=competition.database_id,
            layout=layout,
        )
        if row is None:
            key = reason or "truncated"
            reasons[key] = reasons.get(key, 0) + 1
        else:
            rows.append(row)
    stats = CompetitionReputationStats(
        competitions=competition_count,
        records=len(rows),
        skipped=competition_count - len(rows),
        skipped_no_previous_footer=reasons.get("no_previous_footer", 0),
        skipped_no_database_id=reasons.get("no_database_id", 0),
        skipped_rank_list=reasons.get("rank_list", 0),
        skipped_own_id=reasons.get("own_id", 0),
        skipped_reputation_range=reasons.get("reputation_range", 0),
        skipped_reputation_disagreement=reasons.get("reputation_disagreement", 0),
        skipped_truncated=reasons.get("truncated", 0),
    )
    return tuple(rows), stats
