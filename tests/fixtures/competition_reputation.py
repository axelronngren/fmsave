"""Competition-reputation record bytes for tests, built from fictional values."""

from __future__ import annotations

import struct

from tests.fixtures.game_db import competition_id_pair_bytes

FOOTER_BYTES = 12
NATION_ID_OFFSET = 57
REPUTATION_OFFSET = 71
PERCENT_OFFSET = 77
RANK_OFFSET = 78
SECOND_REPUTATION_OFFSET = 82
RANK_LIST_COUNT_OFFSET = 108
RANK_COUNT_BYTES = 4
RANK_LIST_ENTRY_BYTES = 2
OWN_ID_MARKER = b"\x01\x03"
NO_OWN_ID = b"\x00\xff\xff\xff\xff"
EMPTY_U16 = 0xFFFF
EMPTY_U32 = 0xFFFFFFFF


def reputation_record_bytes(
    *,
    competition_id: int,
    nation_id: int = 44,
    reputation: int = 137,
    rank: int = 23,
    second_reputation: int | None = None,
    own_id: bytes | None = None,
    percent: int = 73,
    rank_count: int = 0,
    rank_entries: bytes = b"",
    include_own_id: bool = True,
) -> bytes:
    """One fictional competition record starting right after the previous footer."""
    if second_reputation is None:
        second_reputation = reputation
    if len(rank_entries) != rank_count * RANK_LIST_ENTRY_BYTES:
        raise ValueError("rank_entries has the wrong length for rank_count")
    tail = RANK_LIST_COUNT_OFFSET + RANK_COUNT_BYTES + len(rank_entries)
    chosen_own_id = OWN_ID_MARKER + struct.pack("<I", competition_id) if own_id is None else own_id
    size = tail + (len(chosen_own_id) if include_own_id else 0)
    record = bytearray(max(size, 112))
    record[0] = 0
    record[3] = 1
    struct.pack_into("<I", record, NATION_ID_OFFSET, nation_id)
    struct.pack_into("<H", record, REPUTATION_OFFSET, reputation)
    record[PERCENT_OFFSET] = percent
    struct.pack_into("<H", record, RANK_OFFSET, rank)
    struct.pack_into("<H", record, SECOND_REPUTATION_OFFSET, second_reputation)
    struct.pack_into("<I", record, RANK_LIST_COUNT_OFFSET, rank_count)
    record[
        RANK_LIST_COUNT_OFFSET + RANK_COUNT_BYTES : RANK_LIST_COUNT_OFFSET
        + RANK_COUNT_BYTES
        + len(rank_entries)
    ] = rank_entries
    if include_own_id:
        record = record[:tail] + chosen_own_id
    return bytes(record)


def game_db_with_record(
    *,
    previous_id: int,
    previous_database_id: int,
    record: bytes,
) -> bytes:
    """The previous footer followed by one reputation record."""
    pair = competition_id_pair_bytes(entity_id=previous_id, database_id=previous_database_id)
    footer = struct.pack("<III", previous_id, previous_database_id, previous_database_id)
    footer_at = pair.index(footer)
    start = footer_at + FOOTER_BYTES
    prefix = pair[:start]
    trailing = pair[start:]
    record_bytes = bytearray(record)
    if len(record_bytes) < len(trailing):
        record_bytes.extend(bytes(len(trailing) - len(record_bytes)))
    record_bytes[: len(trailing)] = trailing
    return prefix + bytes(record_bytes)
