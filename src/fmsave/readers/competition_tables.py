"""Read the competition team and player tables stored in the unlisted span frames."""

from __future__ import annotations

import functools
import struct
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import cast

from fmsave._container import ContainerIndex, read_chosen_region_frames, region_frame_heads
from fmsave._errors import UnsupportedGameError
from fmsave._layouts import CompetitionTablesLayout, find_layout
from fmsave._reader_stats import CompetitionPlayerTableStats, CompetitionTeamTableStats
from fmsave.models.clubs import Club
from fmsave.models.competition_player_stats import CompetitionPlayerStats
from fmsave.models.competition_team_stats import CompetitionTeamStats
from fmsave.readers._common import SPAN_REGION, build_gap_padded_struct

_TEAM_STREAK_NAMES = (
    "won_streak",
    "lost_streak",
    "without_losing_streak",
    "without_winning_streak",
    "without_conceding_streak",
    "without_scoring_streak",
    "scored_streak",
)
_TEAM_FORM_NAMES = ("form_all", "form_home", "form_away")
_RATING_SENTINEL = 255
_U32 = struct.Struct("<I")
_U32_SIZE = _U32.size
_NO_CLUB: tuple[int | None, str | None, str | None, int | None] = (None, None, None, None)

type _FieldValue = int | float | tuple[int, ...] | None
type _Record = dict[str, _FieldValue]


def _int_value(record: Mapping[str, _FieldValue], name: str) -> int:
    value = record[name]
    if not isinstance(value, int):
        raise TypeError(f"{name} is not an integer")
    return value


def _float_value(record: Mapping[str, _FieldValue], name: str) -> float:
    value = record[name]
    if not isinstance(value, (int, float)):
        raise TypeError(f"{name} is not a number")
    return float(value)


def _optional_float_value(record: Mapping[str, _FieldValue], name: str) -> float | None:
    value = record[name]
    if value is None:
        return None
    return _float_value(record, name)


def _form_value(record: Mapping[str, _FieldValue], name: str) -> tuple[int, ...]:
    value = record[name]
    if not isinstance(value, tuple):
        raise TypeError(f"{name} is not a form list")
    return value


@dataclass(frozen=True, slots=True)
class RawTeamTable:
    """One complete team table found in a frame."""

    marker_offset: int
    records_start: int
    end: int
    records: tuple[_Record, ...]

    @property
    def team_ids(self) -> frozenset[int]:
        return frozenset(_int_value(record, "team_id") for record in self.records)


@dataclass(frozen=True, slots=True)
class RawPlayerTable:
    """One complete player table found after a team table."""

    start: int
    count: int
    records: tuple[_Record, ...]

    @property
    def end(self) -> int:
        return self.start + self.count * 168


@dataclass(frozen=True, slots=True)
class CompetitionFrame:
    """The team tables of one frame, each with the player table found after it."""

    frame_index: int
    team_tables: tuple[RawTeamTable, ...]
    player_tables: tuple[RawPlayerTable | None, ...]


@dataclass(frozen=True, slots=True)
class CompetitionTablesResult:
    """Every parsed competition table and the counts the reader checks report."""

    frames: int
    team_tables: tuple[tuple[int, RawTeamTable, RawPlayerTable | None], ...]
    team_stats: CompetitionTeamTableStats
    player_stats: CompetitionPlayerTableStats


@functools.cache
def _field_plan(
    fields: tuple[tuple[str, int, str, int], ...],
) -> tuple[struct.Struct, int, dict[str, int], dict[str, int]]:
    specs = [(offset, code, name) for name, offset, code, _ in fields]
    struct_object, start_offset, index_by_name = build_gap_padded_struct(specs, start_offset=0)
    units = {name: unit for name, _, _, unit in fields}
    return struct_object, start_offset, index_by_name, units


def _unpack_fields(
    data: bytes,
    start: int,
    fields: tuple[tuple[str, int, str, int], ...],
) -> _Record:
    struct_object, struct_start, index_by_name, units = _field_plan(fields)
    values = struct_object.unpack_from(data, start + struct_start)
    result: _Record = {}
    for name, index in index_by_name.items():
        value = cast(int | float, values[index])
        unit = units[name]
        if name in ("highest_rating", "lowest_rating"):
            result[name] = None if value == _RATING_SENTINEL else value / unit
        elif unit != 1:
            result[name] = value / unit
        else:
            result[name] = value
    return result


def find_competition_tables_layout(build: str) -> CompetitionTablesLayout:
    """The competition-tables layout, available only on its tested FM27 build."""
    try:
        match = find_layout(CompetitionTablesLayout, SPAN_REGION, None, build)
    except (LookupError, UnsupportedGameError) as error:
        raise UnsupportedGameError(
            f"competition player and team tables are only supported on FM27 build "
            f"27.2.1+2536568, not {build}"
        ) from error
    if not match.exact:
        raise UnsupportedGameError(
            f"competition player and team tables are only supported on FM27 build "
            f"27.2.1+2536568, not {build}"
        )
    return match.layout


def walk_team_table(
    frame: bytes,
    records_start: int,
    count: int,
    layout: CompetitionTablesLayout,
) -> tuple[tuple[_Record, ...], int] | None:
    """Walk one counted team table, or return None when a record breaks the structure."""
    if not layout.minimum_teams <= count <= layout.maximum_teams:
        return None
    records: list[_Record] = []
    position = records_start
    for _ in range(count):
        if position >= len(frame) or frame[position] != layout.team_flag_value:
            return None
        head_start = position + layout.team_head_offset
        head_end = head_start + layout.team_head_bytes
        if head_end > len(frame):
            return None
        record = _unpack_fields(frame, head_start, layout.team_head_fields)
        position = head_end
        forms: list[tuple[int, ...]] = []
        for _form in range(layout.form_list_count):
            if position + _U32_SIZE > len(frame):
                return None
            entry_count = _U32.unpack_from(frame, position)[0]
            if entry_count > layout.form_maximum_entries:
                return None
            position += _U32_SIZE
            if position + entry_count > len(frame):
                return None
            forms.append(tuple(frame[position : position + entry_count]))
            position += entry_count
        for form_name, form_values in zip(_TEAM_FORM_NAMES, forms, strict=True):
            record[form_name] = form_values
        for streak_index in range(layout.streak_count):
            if position + layout.streak_bytes > len(frame):
                return None
            if frame[position] != layout.streak_marker:
                return None
            streak_length = _U32.unpack_from(frame, position + 1)[0]
            record[_TEAM_STREAK_NAMES[streak_index]] = streak_length
            position += layout.streak_bytes
        if position + layout.team_tail_bytes > len(frame):
            return None
        record.update(_unpack_fields(frame, position, layout.team_tail_fields))
        position += layout.team_tail_bytes
        records.append(record)
    return tuple(records), position


def find_team_tables(frame: bytes, layout: CompetitionTablesLayout) -> tuple[RawTeamTable, ...]:
    """Find every complete team table in one frame, rejecting broken markers."""
    tables: list[RawTeamTable] = []
    marker = layout.team_marker
    search_from = 0
    while True:
        marker_at = frame.find(marker, search_from)
        if marker_at < 0:
            break
        count_at = marker_at + len(marker)
        if count_at + _U32_SIZE <= len(frame):
            count = _U32.unpack_from(frame, count_at)[0]
            if layout.minimum_teams <= count <= layout.maximum_teams:
                walked = walk_team_table(frame, count_at + _U32_SIZE, count, layout)
                if walked is not None:
                    records, end = walked
                    tables.append(
                        RawTeamTable(
                            marker_offset=marker_at,
                            records_start=count_at + _U32_SIZE,
                            end=end,
                            records=records,
                        )
                    )
                    search_from = end
                    continue
        search_from = marker_at + 1
    return tuple(tables)


def _player_candidate(
    frame: bytes,
    start: int,
    count: int,
    team_ids: frozenset[int],
    known_player_keys: frozenset[int],
    layout: CompetitionTablesLayout,
) -> RawPlayerTable | None:
    if not layout.minimum_player_records <= count <= layout.maximum_player_records:
        return None
    if start + count * layout.player_record_bytes > len(frame):
        return None
    keys: set[int] = set()
    records: list[_Record] = []
    for record_index in range(count):
        record_start = start + record_index * layout.player_record_bytes
        key = _U32.unpack_from(frame, record_start + layout.player_key_offset)[0]
        if key not in known_player_keys or key in keys:
            return None
        team_id = _U32.unpack_from(frame, record_start + layout.player_team_offset)[0]
        if team_id not in team_ids:
            return None
        keys.add(key)
        record = _unpack_fields(frame, record_start, layout.player_fields)
        record["player_key"] = key
        record["team_id"] = team_id
        records.append(record)
    return RawPlayerTable(start=start, count=count, records=tuple(records))


def find_player_table(
    frame: bytes,
    team_table: RawTeamTable,
    search_end: int,
    known_player_keys: frozenset[int],
    layout: CompetitionTablesLayout,
) -> RawPlayerTable | None:
    """Find the first valid player table after a team table and before search_end."""
    search_start = team_table.end + layout.player_gap_bytes
    if search_start >= search_end or search_start >= len(frame):
        return None
    team_ids = team_table.team_ids
    pattern_start = max(0, search_start - max(layout.player_count_byte_back_offsets))
    p = frame.find(bytes((layout.player_count_byte_value,)), pattern_start, search_end)
    byte_offsets = layout.player_count_byte_back_offsets
    while p >= 0:
        matches = all(
            p + offset < len(frame) and frame[p + offset] == layout.player_count_byte_value
            for offset in (0, byte_offsets[0] - byte_offsets[1])
        )
        if matches:
            start = p + max(byte_offsets)
            if search_start <= start < search_end:
                count_at = start - layout.player_count_back_offset
                if count_at >= 0 and count_at + _U32_SIZE <= len(frame):
                    count = _U32.unpack_from(frame, count_at)[0]
                    if layout.minimum_player_records <= count <= layout.maximum_player_records:
                        candidate = _player_candidate(
                            frame,
                            start,
                            count,
                            team_ids,
                            known_player_keys,
                            layout,
                        )
                        if candidate is not None:
                            return candidate
        p = frame.find(bytes((layout.player_count_byte_value,)), p + 1, search_end)
    return None


def parse_frame(
    frame: bytes,
    frame_index: int,
    known_player_keys: frozenset[int],
    layout: CompetitionTablesLayout,
) -> CompetitionFrame:
    """Find all team tables and their player tables in one frame."""
    team_tables = find_team_tables(frame, layout)
    player_tables: list[RawPlayerTable | None] = []
    for index, team_table in enumerate(team_tables):
        next_marker = (
            team_tables[index + 1].marker_offset if index + 1 < len(team_tables) else len(frame)
        )
        player_tables.append(
            find_player_table(frame, team_table, next_marker, known_player_keys, layout)
        )
    return CompetitionFrame(frame_index, team_tables, tuple(player_tables))


def link_competition(
    team_ids: Iterable[int],
    teams_by_competition: Mapping[int, frozenset[int] | set[int]],
    minimum_overlap: float,
) -> int | None:
    """The competition whose fixture teams overlap a team table enough, or None."""
    team_set = frozenset(team_ids)
    if not team_set:
        return None
    best_id: int | None = None
    best_score = -1.0
    for competition_id in sorted(teams_by_competition):
        fixture_teams = teams_by_competition[competition_id]
        union = len(team_set | fixture_teams)
        if not union:
            continue
        score = len(team_set & fixture_teams) / union
        if score > best_score:
            best_score = score
            best_id = competition_id
    return best_id if best_id is not None and best_score >= minimum_overlap else None


def read_competition_frames(
    container_index: ContainerIndex,
    layout: CompetitionTablesLayout,
) -> tuple[tuple[int, bytes], ...]:
    """Read every span frame carrying the competition-tables header."""
    head_bytes = len(layout.frame_head)
    spans = [
        span
        for span, head in region_frame_heads(container_index, SPAN_REGION, head_bytes)
        if head == layout.frame_head
    ]
    return tuple(enumerate(read_chosen_region_frames(container_index, SPAN_REGION, spans)))


def read_raw_competition_tables(
    frames: Iterable[tuple[int, bytes]],
    frame_count: int,
    known_player_keys: frozenset[int],
    layout: CompetitionTablesLayout,
) -> CompetitionTablesResult:
    """Parse all frames and count tables and records."""
    team_tables: list[tuple[int, RawTeamTable, RawPlayerTable | None]] = []
    player_tables_count = 0
    for frame_index, body in frames:
        parsed = parse_frame(body, frame_index, known_player_keys, layout)
        for team_table, player_table in zip(parsed.team_tables, parsed.player_tables, strict=True):
            team_tables.append((frame_index, team_table, player_table))
            player_tables_count += player_table is not None
    team_records = sum(len(team_table.records) for _, team_table, _ in team_tables)
    player_records = sum(
        len(player_table.records) for _, _, player_table in team_tables if player_table is not None
    )
    team_stats = CompetitionTeamTableStats(
        frames=frame_count,
        tables=len(team_tables),
        records=team_records,
        tables_with_player_table=player_tables_count,
    )
    player_stats = CompetitionPlayerTableStats(
        frames=frame_count,
        tables=player_tables_count,
        records=player_records,
    )
    return CompetitionTablesResult(
        frames=frame_count,
        team_tables=tuple(team_tables),
        team_stats=team_stats,
        player_stats=player_stats,
    )


def _club_fields(
    team_id: int,
    team_to_club: Mapping[int, tuple[int, int]],
    club_by_uid: Mapping[int, Club],
) -> tuple[int | None, str | None, str | None, int | None]:
    located = team_to_club.get(team_id)
    if located is None:
        return _NO_CLUB
    club_uid, team_slot = located
    club = club_by_uid.get(club_uid)
    if club is None:
        return club_uid, None, None, team_slot
    return club_uid, club.name, club.short_name, team_slot


def build_competition_rows(
    result: CompetitionTablesResult,
    layout: CompetitionTablesLayout,
    teams_by_competition: Mapping[int, frozenset[int] | set[int]],
    players_by_key: Mapping[int, tuple[int, str | None]],
    team_to_club: Mapping[int, tuple[int, int]],
    club_by_uid: Mapping[int, Club],
) -> tuple[tuple[CompetitionTeamStats, ...], tuple[CompetitionPlayerStats, ...]]:
    """Build public team and player rows, linking each table to its competition."""
    team_rows: list[CompetitionTeamStats] = []
    player_rows: list[CompetitionPlayerStats] = []
    for _frame_index, team_table, player_table in result.team_tables:
        competition_id = link_competition(
            team_table.team_ids,
            teams_by_competition,
            layout.competition_overlap_minimum,
        )
        for record in team_table.records:
            team_id = _int_value(record, "team_id")
            club_fields = _club_fields(team_id, team_to_club, club_by_uid)
            team_rows.append(
                CompetitionTeamStats(
                    competition_id=competition_id,
                    team_id=team_id,
                    club_uid=club_fields[0],
                    club_name=club_fields[1],
                    club_short_name=club_fields[2],
                    team_slot=club_fields[3],
                    matches_played=_int_value(record, "matches_played"),
                    home_matches_played=_int_value(record, "home_matches_played"),
                    attendance_sum=_int_value(record, "attendance_sum"),
                    highest_attendance=_int_value(record, "highest_attendance"),
                    lowest_attendance=_int_value(record, "lowest_attendance"),
                    possession_sum=_int_value(record, "possession_sum"),
                    attendance_percent_of_capacity_sum=_float_value(
                        record, "attendance_percent_of_capacity_sum"
                    ),
                    expected_goals=_float_value(record, "expected_goals"),
                    expected_goals_against=_float_value(record, "expected_goals_against"),
                    expected_points=_float_value(record, "expected_points"),
                    ground_sellouts=_int_value(record, "ground_sellouts"),
                    form_all=_form_value(record, "form_all"),
                    form_home=_form_value(record, "form_home"),
                    form_away=_form_value(record, "form_away"),
                    won_streak=_int_value(record, "won_streak"),
                    lost_streak=_int_value(record, "lost_streak"),
                    without_losing_streak=_int_value(record, "without_losing_streak"),
                    without_winning_streak=_int_value(record, "without_winning_streak"),
                    without_conceding_streak=_int_value(record, "without_conceding_streak"),
                    without_scoring_streak=_int_value(record, "without_scoring_streak"),
                    scored_streak=_int_value(record, "scored_streak"),
                    passes_completed=_int_value(record, "passes_completed"),
                    passes_attempted=_int_value(record, "passes_attempted"),
                    fouls_made=_int_value(record, "fouls_made"),
                    fouls_against=_int_value(record, "fouls_against"),
                    tackles_completed=_int_value(record, "tackles_completed"),
                    tackles_attempted=_int_value(record, "tackles_attempted"),
                    headers_won=_int_value(record, "headers_won"),
                    aerial_challenges_attempted=_int_value(record, "aerial_challenges_attempted"),
                    crosses_completed=_int_value(record, "crosses_completed"),
                    crosses_attempted=_int_value(record, "crosses_attempted"),
                    dribbles=_int_value(record, "dribbles"),
                    shots_on_target=_int_value(record, "shots_on_target"),
                    shots=_int_value(record, "shots"),
                    clear_cut_chances_created=_int_value(record, "clear_cut_chances_created"),
                    shots_on_target_against=_int_value(record, "shots_on_target_against"),
                    shots_against=_int_value(record, "shots_against"),
                    blocks=_int_value(record, "blocks"),
                    possession_lost=_int_value(record, "possession_lost"),
                    possession_won=_int_value(record, "possession_won"),
                    clearances=_int_value(record, "clearances"),
                    interceptions=_int_value(record, "interceptions"),
                    corners_taken=_int_value(record, "corners_taken"),
                    corners_against=_int_value(record, "corners_against"),
                    minutes_since_last_goal=_int_value(record, "minutes_since_last_goal"),
                    points=_int_value(record, "points"),
                    clean_sheets=_int_value(record, "clean_sheets"),
                    goals_for=_int_value(record, "goals_for"),
                    goals_against=_int_value(record, "goals_against"),
                    penalties_taken=_int_value(record, "penalties_taken"),
                    penalties_scored=_int_value(record, "penalties_scored"),
                    penalties_conceded=_int_value(record, "penalties_conceded"),
                    penalties_saved=_int_value(record, "penalties_saved"),
                    goals_from_corners=_int_value(record, "goals_from_corners"),
                    goals_from_corners_against=_int_value(record, "goals_from_corners_against"),
                    goals_from_indirect_free_kicks=_int_value(
                        record, "goals_from_indirect_free_kicks"
                    ),
                    goals_from_indirect_free_kicks_against=_int_value(
                        record, "goals_from_indirect_free_kicks_against"
                    ),
                    goals_from_direct_free_kicks=_int_value(record, "goals_from_direct_free_kicks"),
                    goals_from_direct_free_kicks_against=_int_value(
                        record, "goals_from_direct_free_kicks_against"
                    ),
                    yellow_cards=_int_value(record, "yellow_cards"),
                    red_cards=_int_value(record, "red_cards"),
                    matches_won=_int_value(record, "matches_won"),
                    matches_lost=_int_value(record, "matches_lost"),
                    passes_attempted_against=_int_value(record, "passes_attempted_against"),
                    passes_completed_against=_int_value(record, "passes_completed_against"),
                    non_penalty_expected_goals=_float_value(record, "non_penalty_expected_goals"),
                    progressive_passes=_int_value(record, "progressive_passes"),
                    high_intensity_sprints=_int_value(record, "high_intensity_sprints"),
                    opposition_passes_per_defensive_action_sum=_float_value(
                        record, "opposition_passes_per_defensive_action_sum"
                    ),
                    final_third_passes=_int_value(record, "final_third_passes"),
                    final_third_passes_against=_int_value(record, "final_third_passes_against"),
                    touches_in_opposition_box=_int_value(record, "touches_in_opposition_box"),
                    set_piece_expected_assists=_float_value(record, "set_piece_expected_assists"),
                    set_piece_expected_assists_against=_float_value(
                        record, "set_piece_expected_assists_against"
                    ),
                )
            )
        if player_table is None:
            continue
        for record in player_table.records:
            key = _int_value(record, "player_key")
            player_uid, player_name = players_by_key.get(key, (0, None))
            team_id = _int_value(record, "team_id")
            club_fields = _club_fields(team_id, team_to_club, club_by_uid)
            player_rows.append(
                CompetitionPlayerStats(
                    player_key=key,
                    player_uid=player_uid,
                    player_name=player_name,
                    competition_id=competition_id,
                    team_id=team_id,
                    club_uid=club_fields[0],
                    club_name=club_fields[1],
                    club_short_name=club_fields[2],
                    team_slot=club_fields[3],
                    expected_goals=_float_value(record, "expected_goals"),
                    expected_assists=_float_value(record, "expected_assists"),
                    expected_goals_on_target_faced=_float_value(
                        record, "expected_goals_on_target_faced"
                    ),
                    expected_goals_faced_for_saves=_float_value(
                        record, "expected_goals_faced_for_saves"
                    ),
                    set_piece_expected_assists=_float_value(record, "set_piece_expected_assists"),
                    open_play_expected_assists=_float_value(record, "open_play_expected_assists"),
                    non_penalty_expected_goals=_float_value(record, "non_penalty_expected_goals"),
                    minutes=_int_value(record, "minutes"),
                    passes_attempted=_int_value(record, "passes_attempted"),
                    passes_completed=_int_value(record, "passes_completed"),
                    tackles_attempted=_int_value(record, "tackles_attempted"),
                    tackles_completed=_int_value(record, "tackles_completed"),
                    dribbles=_int_value(record, "dribbles"),
                    shots=_int_value(record, "shots"),
                    shots_on_target=_int_value(record, "shots_on_target"),
                    fouls_made=_int_value(record, "fouls_made"),
                    fouls_against=_int_value(record, "fouls_against"),
                    distance_km=_float_value(record, "distance_km"),
                    offsides=_int_value(record, "offsides"),
                    crosses_attempted=_int_value(record, "crosses_attempted"),
                    crosses_completed=_int_value(record, "crosses_completed"),
                    key_passes=_int_value(record, "key_passes"),
                    key_tackles=_int_value(record, "key_tackles"),
                    key_headers=_int_value(record, "key_headers"),
                    interceptions=_int_value(record, "interceptions"),
                    mistakes_leading_to_goal=_int_value(record, "mistakes_leading_to_goal"),
                    saves_held=_int_value(record, "saves_held"),
                    saves_parried=_int_value(record, "saves_parried"),
                    saves_tipped=_int_value(record, "saves_tipped"),
                    aerial_challenges_attempted=_int_value(record, "aerial_challenges_attempted"),
                    headers_won=_int_value(record, "headers_won"),
                    shots_blocked=_int_value(record, "shots_blocked"),
                    clear_cut_chances_created=_int_value(record, "clear_cut_chances_created"),
                    blocks=_int_value(record, "blocks"),
                    free_kick_goals=_int_value(record, "free_kick_goals"),
                    possession_won=_int_value(record, "possession_won"),
                    possession_lost=_int_value(record, "possession_lost"),
                    clearances=_int_value(record, "clearances"),
                    shots_on_target_faced=_int_value(record, "shots_on_target_faced"),
                    period_rating_sum=_int_value(record, "period_rating_sum"),
                    period_rated_appearances=_int_value(record, "period_rated_appearances"),
                    period_goals=_int_value(record, "period_goals"),
                    period_goals_allowed=_int_value(record, "period_goals_allowed"),
                    period_assists=_int_value(record, "period_assists"),
                    period_clean_sheets=_int_value(record, "period_clean_sheets"),
                    substitute_appearances=_int_value(record, "substitute_appearances"),
                    penalties_taken=_int_value(record, "penalties_taken"),
                    penalties_scored=_int_value(record, "penalties_scored"),
                    penalties_faced=_int_value(record, "penalties_faced"),
                    penalties_saved=_int_value(record, "penalties_saved"),
                    assists=_int_value(record, "assists"),
                    team_goals_for=_int_value(record, "team_goals_for"),
                    team_goals_against=_int_value(record, "team_goals_against"),
                    matches_won=_int_value(record, "matches_won"),
                    matches_lost=_int_value(record, "matches_lost"),
                    yellow_cards=_int_value(record, "yellow_cards"),
                    red_cards=_int_value(record, "red_cards"),
                    player_of_the_match=_int_value(record, "player_of_the_match"),
                    last_round_index=_int_value(record, "last_round_index"),
                    clean_sheets=_int_value(record, "clean_sheets"),
                    goals=_int_value(record, "goals"),
                    highest_rating=_optional_float_value(record, "highest_rating"),
                    lowest_rating=_optional_float_value(record, "lowest_rating"),
                    progressive_passes=_int_value(record, "progressive_passes"),
                    high_intensity_sprints=_int_value(record, "high_intensity_sprints"),
                    pressures_attempted=_int_value(record, "pressures_attempted"),
                    pressures_completed=_int_value(record, "pressures_completed"),
                    open_play_key_passes=_int_value(record, "open_play_key_passes"),
                    open_play_crosses_attempted=_int_value(record, "open_play_crosses_attempted"),
                    open_play_crosses_completed=_int_value(record, "open_play_crosses_completed"),
                    corners_taken=_int_value(record, "corners_taken"),
                    touches_in_opposition_box=_int_value(record, "touches_in_opposition_box"),
                    goalkeeper_appearances=_int_value(record, "goalkeeper_appearances"),
                    rating_sum=_int_value(record, "rating_sum"),
                    appearances=_int_value(record, "appearances"),
                    rated_appearances=_int_value(record, "rated_appearances"),
                    goals_allowed=_int_value(record, "goals_allowed"),
                )
            )
    return tuple(team_rows), tuple(player_rows)
