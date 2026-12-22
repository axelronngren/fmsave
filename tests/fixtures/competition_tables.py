"""Competition team and player table bytes for tests, built from fictional values."""

from __future__ import annotations

import struct
from collections.abc import Mapping, Sequence

from tests.fixtures.container import section_body

FRAME_SCHEMA = 0x020B
FRAME_HEAD = b"\x03\x01tad.\x0b\x02"
TEAM_MARKER = b"\x01\xad\x00\x00\x00"
TEAM_HEAD_BYTES = 169
TEAM_TAIL_BYTES = 170
TEAM_FLAG = 0
FORM_LISTS = 3
STREAKS = 7
STREAK_BYTES = 13
STREAK_MARKER = 3
PLAYER_RECORD_BYTES = 168
PLAYER_GAP_BYTES = 4_648

TEAM_HEAD_FIELDS: Mapping[str, tuple[int, str]] = {
    "team_id": (0, "<I"),
    "matches_played": (37, "B"),
    "home_matches_played": (39, "B"),
    "attendance_sum": (40, "<I"),
    "highest_attendance": (44, "<I"),
    "lowest_attendance": (48, "<I"),
    "possession_sum": (52, "<H"),
    "attendance_percent_of_capacity_sum": (56, "<f"),
    "expected_goals": (60, "<f"),
    "expected_goals_against": (64, "<f"),
    "expected_points": (68, "<f"),
    "ground_sellouts": (72, "B"),
}

TEAM_TAIL_FIELDS: Mapping[str, tuple[int, str]] = {
    "passes_completed": (0, "<H"),
    "passes_attempted": (4, "<H"),
    "fouls_made": (8, "<H"),
    "fouls_against": (10, "<H"),
    "tackles_completed": (12, "<H"),
    "tackles_attempted": (14, "<H"),
    "headers_won": (16, "<H"),
    "aerial_challenges_attempted": (18, "<H"),
    "crosses_completed": (20, "<H"),
    "crosses_attempted": (22, "<H"),
    "dribbles": (24, "<H"),
    "shots_on_target": (26, "<H"),
    "shots": (28, "<H"),
    "clear_cut_chances_created": (30, "<H"),
    "shots_on_target_against": (32, "<H"),
    "shots_against": (34, "<H"),
    "blocks": (36, "<H"),
    "possession_lost": (38, "<H"),
    "possession_won": (40, "<H"),
    "clearances": (42, "<H"),
    "interceptions": (44, "<H"),
    "corners_taken": (46, "<H"),
    "corners_against": (48, "<H"),
    "minutes_since_last_goal": (74, "<H"),
    "points": (76, "B"),
    "clean_sheets": (84, "B"),
    "goals_for": (85, "B"),
    "goals_against": (87, "B"),
    "penalties_taken": (88, "B"),
    "penalties_scored": (89, "B"),
    "penalties_conceded": (90, "B"),
    "penalties_saved": (91, "B"),
    "goals_from_corners": (93, "B"),
    "goals_from_indirect_free_kicks": (98, "B"),
    "goals_from_direct_free_kicks": (99, "B"),
    "yellow_cards": (100, "B"),
    "red_cards": (102, "B"),
    "matches_won": (103, "B"),
    "matches_lost": (104, "B"),
    "goals_from_corners_against": (105, "B"),
    "goals_from_indirect_free_kicks_against": (106, "B"),
    "goals_from_direct_free_kicks_against": (107, "B"),
    "passes_attempted_against": (108, "<H"),
    "passes_completed_against": (110, "<H"),
    "non_penalty_expected_goals": (112, "<f"),
    "progressive_passes": (116, "<H"),
    "high_intensity_sprints": (120, "<H"),
    "opposition_passes_per_defensive_action_sum": (124, "<f"),
    "final_third_passes": (128, "<H"),
    "final_third_passes_against": (132, "<H"),
    "touches_in_opposition_box": (148, "<H"),
    "set_piece_expected_assists": (150, "<f"),
    "set_piece_expected_assists_against": (154, "<f"),
}

PLAYER_FIELDS: Mapping[str, tuple[int, str, int]] = {
    "expected_goals": (0, "<f", 1),
    "expected_assists": (4, "<f", 1),
    "expected_goals_on_target_faced": (8, "<f", 1),
    "expected_goals_faced_for_saves": (12, "<f", 1),
    "set_piece_expected_assists": (16, "<f", 1),
    "open_play_expected_assists": (20, "<f", 1),
    "non_penalty_expected_goals": (24, "<f", 1),
    "minutes": (28, "<I", 1),
    "passes_attempted": (32, "<H", 1),
    "passes_completed": (34, "<H", 1),
    "tackles_attempted": (36, "<H", 1),
    "tackles_completed": (38, "<H", 1),
    "dribbles": (40, "<H", 1),
    "shots": (42, "<H", 1),
    "shots_on_target": (44, "<H", 1),
    "fouls_made": (46, "<H", 1),
    "fouls_against": (48, "<H", 1),
    "distance_km": (50, "<H", 10),
    "offsides": (52, "<H", 1),
    "crosses_attempted": (54, "<H", 1),
    "crosses_completed": (56, "<H", 1),
    "key_passes": (58, "<H", 1),
    "key_tackles": (60, "<H", 1),
    "key_headers": (62, "<H", 1),
    "interceptions": (64, "<H", 1),
    "mistakes_leading_to_goal": (66, "<H", 1),
    "saves_held": (68, "<H", 1),
    "saves_parried": (70, "<H", 1),
    "saves_tipped": (72, "<H", 1),
    "aerial_challenges_attempted": (74, "<H", 1),
    "headers_won": (76, "<H", 1),
    "shots_blocked": (78, "<H", 1),
    "clear_cut_chances_created": (80, "<H", 1),
    "blocks": (82, "<H", 1),
    "free_kick_goals": (84, "<H", 1),
    "possession_won": (86, "<H", 1),
    "possession_lost": (88, "<H", 1),
    "clearances": (90, "<H", 1),
    "shots_on_target_faced": (92, "<H", 1),
    "period_rating_sum": (94, "<H", 1),
    "period_rated_appearances": (98, "B", 1),
    "period_goals": (99, "B", 1),
    "period_goals_allowed": (100, "B", 1),
    "period_assists": (101, "B", 1),
    "period_clean_sheets": (102, "B", 1),
    "substitute_appearances": (107, "B", 1),
    "penalties_taken": (108, "B", 1),
    "penalties_scored": (109, "B", 1),
    "penalties_faced": (110, "B", 1),
    "penalties_saved": (111, "B", 1),
    "assists": (112, "B", 1),
    "team_goals_for": (113, "B", 1),
    "team_goals_against": (114, "B", 1),
    "matches_won": (115, "B", 1),
    "matches_lost": (116, "B", 1),
    "yellow_cards": (117, "B", 1),
    "red_cards": (118, "B", 1),
    "player_of_the_match": (119, "B", 1),
    "last_round_index": (120, "B", 1),
    "clean_sheets": (121, "B", 1),
    "goals": (122, "B", 1),
    "highest_rating": (123, "B", 10),
    "lowest_rating": (124, "B", 10),
    "progressive_passes": (125, "<H", 1),
    "high_intensity_sprints": (127, "<H", 1),
    "pressures_attempted": (129, "<H", 1),
    "pressures_completed": (131, "<H", 1),
    "open_play_key_passes": (133, "<H", 1),
    "open_play_crosses_attempted": (135, "<H", 1),
    "open_play_crosses_completed": (137, "<H", 1),
    "corners_taken": (139, "<H", 1),
    "touches_in_opposition_box": (141, "<H", 1),
    "goalkeeper_appearances": (143, "B", 1),
    "rating_sum": (152, "<H", 1),
    "appearances": (154, "B", 1),
    "rated_appearances": (155, "B", 1),
    "goals_allowed": (157, "B", 1),
}


def team_record_bytes(
    *,
    team_id: int,
    head_values: Mapping[str, int | float] | None = None,
    tail_values: Mapping[str, int | float] | None = None,
    forms: Sequence[Sequence[int]] = ((), (), ()),
    streak_lengths: Sequence[int] = (0,) * STREAKS,
    streak_markers: Sequence[int] = (STREAK_MARKER,) * STREAKS,
) -> bytes:
    """One fictional team record. Values not passed are zero."""
    head = bytearray(TEAM_HEAD_BYTES)
    values = {"team_id": team_id, **(head_values or {})}
    for name, value in values.items():
        offset, code = TEAM_HEAD_FIELDS[name]
        struct.pack_into(code, head, offset, value)
    record = bytearray(bytes((TEAM_FLAG,)) + head)
    for entries in forms:
        record += struct.pack("<I", len(entries))
        record += bytes(entries)
    for marker, length in zip(streak_markers, streak_lengths, strict=True):
        record += bytes((marker,)) + struct.pack("<I", length) + bytes(8)
    tail = bytearray(TEAM_TAIL_BYTES)
    for name, value in (tail_values or {}).items():
        offset, code = TEAM_TAIL_FIELDS[name]
        struct.pack_into(code, tail, offset, value)
    record += tail
    return bytes(record)


def team_table_bytes(records: Sequence[bytes], *, marker: bytes = TEAM_MARKER) -> bytes:
    return marker + struct.pack("<I", len(records)) + b"".join(records)


def player_record_bytes(
    *,
    player_key: int,
    team_id: int,
    values: Mapping[str, int | float | None] | None = None,
) -> bytes:
    record = bytearray(PLAYER_RECORD_BYTES)
    struct.pack_into("<I", record, 144, player_key)
    struct.pack_into("<I", record, 148, team_id)
    for name, value in (values or {}).items():
        offset, code, scale = PLAYER_FIELDS[name]
        if value is None:
            if name in ("highest_rating", "lowest_rating"):
                struct.pack_into(code, record, offset, 255)
            continue
        if "f" in code:
            struct.pack_into(code, record, offset, float(value) * scale)
        else:
            struct.pack_into(code, record, offset, round(float(value) * scale))
    return bytes(record)


def player_table_bytes(
    records: Sequence[bytes], *, byte_markers: tuple[int, int] = (2, 2)
) -> bytes:
    prefix = bytearray(14)
    struct.pack_into("<I", prefix, 0, len(records))
    prefix[4] = byte_markers[0]
    prefix[9] = byte_markers[1]
    return bytes(prefix) + b"".join(records)


def competition_frame(
    *,
    prefix: bytes = b"",
    team_tables: Sequence[bytes],
    player_tables: Mapping[int, bytes] | None = None,
    gap: int = PLAYER_GAP_BYTES,
    fill: bytes = b"\x00",
) -> bytes:
    """A frame with team tables and optional player tables placed after chosen table indexes."""
    player_tables = player_tables or {}
    payload = bytearray(prefix)
    for index, table in enumerate(team_tables):
        payload += table
        if index in player_tables:
            payload += fill * gap
            payload += player_tables[index]
    return section_body(".dat", FRAME_SCHEMA, bytes(payload))
