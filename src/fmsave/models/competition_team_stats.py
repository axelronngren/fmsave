"""Competition team statistics: one row per team in a competition table."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from fmsave._status import register_field_statuses


def _divide(total: float, count: int) -> float | None:
    return None if not count else total / count


@dataclass(frozen=True, slots=True)
class CompetitionTeamStats:
    """One team's row in one competition table.

    The competition id is linked from the team table's teams and the fixture calendar, and is
    None when no competition matches closely enough. Form lists hold up to five recent results,
    newest last, with 3 a win, 2 a score draw, 1 a goalless draw and 0 a loss.

    Attributes:
        competition_id: Linked competition id, or None when the teams did not link
            (unconfirmed).
        team_id: Team id stored in the head.
        club_uid: Uid of the club fielding team_id, or None when no club lists it.
        club_name: Denormalised name of club_uid.
        club_short_name: Denormalised short name of club_uid.
        team_slot: The team's slot in its club's team list, or None when unresolved
            (unconfirmed).
        matches_played: Matches played.
        home_matches_played: Home matches played.
        attendance_sum: Sum of home attendances.
        highest_attendance: Highest home attendance.
        lowest_attendance: Lowest home attendance.
        possession_sum: Sum of match possession percentages.
        attendance_percent_of_capacity_sum: Sum of attendance as a percentage of capacity.
        expected_goals: Expected goals.
        expected_goals_against: Expected goals against.
        expected_points: Expected points, always 0 in the cup (unconfirmed).
        ground_sellouts: Ground sellouts.
        form_all: Recent results for all matches, newest last.
        form_home: Recent results for home matches, newest last.
        form_away: Recent results for away matches, newest last.
        won_streak: Matches won in the current streak.
        lost_streak: Matches lost in the current streak.
        without_losing_streak: Matches without losing in the current streak.
        without_winning_streak: Matches without winning in the current streak.
        without_conceding_streak: Matches without conceding in the current streak.
        without_scoring_streak: Matches without scoring in the current streak.
        scored_streak: Matches scored in the current streak.
        passes_completed: Passes completed.
        passes_attempted: Passes attempted.
        fouls_made: Fouls made.
        fouls_against: Fouls suffered.
        tackles_completed: Tackles completed.
        tackles_attempted: Tackles attempted.
        headers_won: Headers won.
        aerial_challenges_attempted: Aerial challenges attempted.
        crosses_completed: Crosses completed.
        crosses_attempted: Crosses attempted.
        dribbles: Dribbles.
        shots_on_target: Shots on target.
        shots: Shots.
        clear_cut_chances_created: Clear-cut chances created (unconfirmed).
        shots_on_target_against: Shots on target against.
        shots_against: Shots against.
        blocks: Blocks.
        possession_lost: Possession lost.
        possession_won: Possession won.
        clearances: Clearances.
        interceptions: Interceptions.
        corners_taken: Corners taken (unconfirmed).
        corners_against: Corners against (unconfirmed).
        minutes_since_last_goal: Minutes since the last goal.
        points: Points.
        clean_sheets: Clean sheets.
        goals_for: Goals scored.
        goals_against: Goals conceded.
        penalties_taken: Penalties taken.
        penalties_scored: Penalties scored.
        penalties_conceded: Penalties conceded.
        penalties_saved: Penalties saved (unconfirmed).
        goals_from_corners: Goals from corners.
        goals_from_corners_against: Goals from corners against.
        goals_from_indirect_free_kicks: Goals from indirect free kicks.
        goals_from_indirect_free_kicks_against: Goals from indirect free kicks against.
        goals_from_direct_free_kicks: Goals from direct free kicks.
        goals_from_direct_free_kicks_against: Goals from direct free kicks against.
        yellow_cards: Yellow cards.
        red_cards: Red cards.
        matches_won: Matches won.
        matches_lost: Matches lost.
        passes_attempted_against: Passes attempted against.
        passes_completed_against: Passes completed against.
        non_penalty_expected_goals: Non-penalty expected goals (npxG).
        progressive_passes: Progressive passes; always 0 without full match detail.
        high_intensity_sprints: High-intensity sprints.
        opposition_passes_per_defensive_action_sum: Sum of opposition passes per defensive
            action.
        final_third_passes: Passes into the final third.
        final_third_passes_against: Passes into the final third against.
        touches_in_opposition_box: Touches in the opposition box (unconfirmed).
        set_piece_expected_assists: Set-piece expected assists.
        set_piece_expected_assists_against: Set-piece expected assists against.
    """

    competition_id: int | None
    team_id: int
    club_uid: int | None
    club_name: str | None
    club_short_name: str | None
    team_slot: int | None
    matches_played: int
    home_matches_played: int
    attendance_sum: int
    highest_attendance: int
    lowest_attendance: int
    possession_sum: int
    attendance_percent_of_capacity_sum: float
    expected_goals: float
    expected_goals_against: float
    expected_points: float
    ground_sellouts: int
    form_all: tuple[int, ...]
    form_home: tuple[int, ...]
    form_away: tuple[int, ...]
    won_streak: int
    lost_streak: int
    without_losing_streak: int
    without_winning_streak: int
    without_conceding_streak: int
    without_scoring_streak: int
    scored_streak: int
    passes_completed: int
    passes_attempted: int
    fouls_made: int
    fouls_against: int
    tackles_completed: int
    tackles_attempted: int
    headers_won: int
    aerial_challenges_attempted: int
    crosses_completed: int
    crosses_attempted: int
    dribbles: int
    shots_on_target: int
    shots: int
    clear_cut_chances_created: int
    shots_on_target_against: int
    shots_against: int
    blocks: int
    possession_lost: int
    possession_won: int
    clearances: int
    interceptions: int
    corners_taken: int
    corners_against: int
    minutes_since_last_goal: int
    points: int
    clean_sheets: int
    goals_for: int
    goals_against: int
    penalties_taken: int
    penalties_scored: int
    penalties_conceded: int
    penalties_saved: int
    goals_from_corners: int
    goals_from_corners_against: int
    goals_from_indirect_free_kicks: int
    goals_from_indirect_free_kicks_against: int
    goals_from_direct_free_kicks: int
    goals_from_direct_free_kicks_against: int
    yellow_cards: int
    red_cards: int
    matches_won: int
    matches_lost: int
    passes_attempted_against: int
    passes_completed_against: int
    non_penalty_expected_goals: float
    progressive_passes: int
    high_intensity_sprints: int
    opposition_passes_per_defensive_action_sum: float
    final_third_passes: int
    final_third_passes_against: int
    touches_in_opposition_box: int
    set_piece_expected_assists: float
    set_piece_expected_assists_against: float

    COMPUTED_FIELDS: ClassVar[tuple[str, ...]] = (
        "average_attendance",
        "average_possession",
        "average_attendance_percent_of_capacity",
    )

    @property
    def average_attendance(self) -> float | None:
        """Average home attendance, being attendance_sum divided by home_matches_played."""
        return _divide(self.attendance_sum, self.home_matches_played)

    @property
    def average_possession(self) -> float | None:
        """Average possession percentage, being possession_sum divided by matches_played."""
        return _divide(self.possession_sum, self.matches_played)

    @property
    def average_attendance_percent_of_capacity(self) -> float | None:
        """Average attendance percentage of capacity, divided by home_matches_played."""
        return _divide(self.attendance_percent_of_capacity_sum, self.home_matches_played)

    @property
    def form(self) -> tuple[int, ...]:
        """Alias for form_all."""
        return self.form_all

    @property
    def home_form(self) -> tuple[int, ...]:
        """Alias for form_home."""
        return self.form_home

    @property
    def away_form(self) -> tuple[int, ...]:
        """Alias for form_away."""
        return self.form_away

    @property
    def winning_streak(self) -> int:
        """Alias for won_streak."""
        return self.won_streak

    @property
    def losing_streak(self) -> int:
        """Alias for lost_streak."""
        return self.lost_streak

    @property
    def unbeaten_streak(self) -> int:
        """Alias for without_losing_streak."""
        return self.without_losing_streak

    @property
    def winless_streak(self) -> int:
        """Alias for without_winning_streak."""
        return self.without_winning_streak

    @property
    def clean_sheet_streak(self) -> int:
        """Alias for without_conceding_streak."""
        return self.without_conceding_streak

    @property
    def goalless_streak(self) -> int:
        """Alias for without_scoring_streak."""
        return self.without_scoring_streak

    @property
    def scoring_streak(self) -> int:
        """Alias for scored_streak."""
        return self.scored_streak


register_field_statuses(
    CompetitionTeamStats,
    verified=(
        "team_id",
        "club_uid",
        "club_name",
        "club_short_name",
        "matches_played",
        "home_matches_played",
        "attendance_sum",
        "highest_attendance",
        "lowest_attendance",
        "possession_sum",
        "attendance_percent_of_capacity_sum",
        "expected_goals",
        "expected_goals_against",
        "ground_sellouts",
        "form_all",
        "form_home",
        "form_away",
        "won_streak",
        "lost_streak",
        "without_losing_streak",
        "without_winning_streak",
        "without_conceding_streak",
        "without_scoring_streak",
        "scored_streak",
        "passes_completed",
        "passes_attempted",
        "fouls_made",
        "fouls_against",
        "tackles_completed",
        "tackles_attempted",
        "headers_won",
        "aerial_challenges_attempted",
        "crosses_completed",
        "crosses_attempted",
        "dribbles",
        "shots_on_target",
        "shots",
        "shots_on_target_against",
        "shots_against",
        "blocks",
        "possession_lost",
        "possession_won",
        "clearances",
        "interceptions",
        "minutes_since_last_goal",
        "points",
        "clean_sheets",
        "goals_for",
        "goals_against",
        "penalties_taken",
        "penalties_scored",
        "penalties_conceded",
        "goals_from_corners",
        "goals_from_corners_against",
        "goals_from_indirect_free_kicks",
        "goals_from_indirect_free_kicks_against",
        "goals_from_direct_free_kicks",
        "goals_from_direct_free_kicks_against",
        "yellow_cards",
        "red_cards",
        "matches_won",
        "matches_lost",
        "passes_attempted_against",
        "passes_completed_against",
        "non_penalty_expected_goals",
        "progressive_passes",
        "high_intensity_sprints",
        "opposition_passes_per_defensive_action_sum",
        "final_third_passes",
        "final_third_passes_against",
        "set_piece_expected_assists",
        "set_piece_expected_assists_against",
        "average_attendance",
        "average_possession",
        "average_attendance_percent_of_capacity",
    ),
    unconfirmed=(
        "competition_id",
        "team_slot",
        "expected_points",
        "clear_cut_chances_created",
        "corners_taken",
        "corners_against",
        "penalties_saved",
        "touches_in_opposition_box",
    ),
)
