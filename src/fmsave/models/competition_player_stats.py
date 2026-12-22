"""Competition player statistics: one row per player and competition."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from fmsave._status import register_field_statuses


def _per_90(count: float | None, minutes: int) -> float | None:
    return None if count is None or not minutes else count * 90 / minutes


def _rating_sum_over(sum_value: float | None, count: int, scale: int = 1) -> float | None:
    return None if sum_value is None or not count else sum_value / (count * scale)


@dataclass(frozen=True, slots=True)
class CompetitionPlayerStats:
    """One player's statistics in one competition.

    Rows use a competition id linked from the team table's teams and the fixture calendar; the
    id is None when no competition matches closely enough. Period figures restart during the
    season on some competitions and are not season totals.

    Attributes:
        player_key: Stored player key, the player's pindex plus one.
        player_uid: Uid of the player the key names.
        player_name: Denormalised name of player_uid.
        competition_id: Linked competition id, or None when the team table did not link
            (unconfirmed).
        team_id: Team id stored on the record.
        club_uid: Uid of the club fielding team_id, or None when no club lists it.
        club_name: Denormalised name of club_uid.
        club_short_name: Denormalised short name of club_uid.
        team_slot: The team's slot in its club's team list, or None when unresolved
            (unconfirmed).
        expected_goals: Expected goals (xG).
        expected_assists: Expected assists (xA).
        expected_goals_on_target_faced: Expected goals on target faced, goalkeeper figure;
            outfield rows store 0.
        expected_goals_faced_for_saves: Expected goals faced for saves, goalkeeper figure;
            outfield rows store 0.
        set_piece_expected_assists: Expected assists from set pieces.
        open_play_expected_assists: Expected assists from open play.
        non_penalty_expected_goals: Expected goals other than penalties (npxG).
        minutes: Minutes played.
        passes_attempted: Passes attempted.
        passes_completed: Passes completed.
        tackles_attempted: Tackles attempted, including for goalkeepers.
        tackles_completed: Tackles completed, including for goalkeepers.
        dribbles: Dribbles.
        shots: Shots.
        shots_on_target: Shots on target.
        fouls_made: Fouls made.
        fouls_against: Fouls suffered.
        distance_km: Distance covered, in kilometres.
        offsides: Offsides.
        crosses_attempted: Crosses attempted.
        crosses_completed: Crosses completed.
        key_passes: Key passes.
        key_tackles: Key tackles.
        key_headers: Key headers.
        interceptions: Interceptions.
        mistakes_leading_to_goal: Mistakes leading to a goal.
        saves_held: Saves held by a goalkeeper; outfield rows store 0.
        saves_parried: Saves parried by a goalkeeper; outfield rows store 0.
        saves_tipped: Saves tipped by a goalkeeper; outfield rows store 0.
        aerial_challenges_attempted: Aerial challenges attempted.
        headers_won: Headers won.
        shots_blocked: Shots blocked.
        clear_cut_chances_created: Clear-cut chances created.
        blocks: Blocks.
        free_kick_goals: Free-kick goals.
        possession_won: Possession won.
        possession_lost: Possession lost.
        clearances: Clearances.
        shots_on_target_faced: Shots on target faced; outfield rows store 0.
        period_rating_sum: Rating sum for the current period (unconfirmed).
        period_rated_appearances: Rated appearances in the current period (unconfirmed).
        period_goals: Goals in the current period (unconfirmed).
        period_goals_allowed: Goals allowed in the current period (unconfirmed).
        period_assists: Assists in the current period (unconfirmed).
        period_clean_sheets: Clean sheets in the current period (unconfirmed).
        substitute_appearances: Appearances from the bench.
        penalties_taken: Penalties taken.
        penalties_scored: Penalties scored.
        penalties_faced: Penalties faced; outfield rows store 0.
        penalties_saved: Penalties saved; outfield rows store 0.
        assists: Assists.
        team_goals_for: Team goals scored while the player was on the pitch.
        team_goals_against: Team goals conceded while the player was on the pitch.
        matches_won: Team matches won while the player was on the pitch.
        matches_lost: Team matches lost while the player was on the pitch.
        yellow_cards: Yellow cards.
        red_cards: Red cards.
        player_of_the_match: Player of the match awards.
        last_round_index: Last round index, counting from zero (unconfirmed).
        clean_sheets: Clean sheets.
        goals: Goals.
        highest_rating: Highest match rating, or None when the stored value is 255.
        lowest_rating: Lowest match rating, or None when the stored value is 255.
        progressive_passes: Progressive passes.
        high_intensity_sprints: High-intensity sprints.
        pressures_attempted: Pressures attempted.
        pressures_completed: Pressures completed.
        open_play_key_passes: Key passes in open play.
        open_play_crosses_attempted: Crosses attempted in open play.
        open_play_crosses_completed: Crosses completed in open play.
        corners_taken: Corners taken (unconfirmed).
        touches_in_opposition_box: Touches in the opposition box (unconfirmed).
        goalkeeper_appearances: Goalkeeper appearances; outfield rows store 0.
        rating_sum: Sum of match ratings, stored ten times the rating.
        appearances: Appearances.
        rated_appearances: Appearances that received a rating.
        goals_allowed: Goals allowed as goalkeeper; outfield rows store 0.
    """

    player_key: int
    player_uid: int
    player_name: str | None
    competition_id: int | None
    team_id: int
    club_uid: int | None
    club_name: str | None
    club_short_name: str | None
    team_slot: int | None
    expected_goals: float
    expected_assists: float
    expected_goals_on_target_faced: float
    expected_goals_faced_for_saves: float
    set_piece_expected_assists: float
    open_play_expected_assists: float
    non_penalty_expected_goals: float
    minutes: int
    passes_attempted: int
    passes_completed: int
    tackles_attempted: int
    tackles_completed: int
    dribbles: int
    shots: int
    shots_on_target: int
    fouls_made: int
    fouls_against: int
    distance_km: float
    offsides: int
    crosses_attempted: int
    crosses_completed: int
    key_passes: int
    key_tackles: int
    key_headers: int
    interceptions: int
    mistakes_leading_to_goal: int
    saves_held: int
    saves_parried: int
    saves_tipped: int
    aerial_challenges_attempted: int
    headers_won: int
    shots_blocked: int
    clear_cut_chances_created: int
    blocks: int
    free_kick_goals: int
    possession_won: int
    possession_lost: int
    clearances: int
    shots_on_target_faced: int
    period_rating_sum: int
    period_rated_appearances: int
    period_goals: int
    period_goals_allowed: int
    period_assists: int
    period_clean_sheets: int
    substitute_appearances: int
    penalties_taken: int
    penalties_scored: int
    penalties_faced: int
    penalties_saved: int
    assists: int
    team_goals_for: int
    team_goals_against: int
    matches_won: int
    matches_lost: int
    yellow_cards: int
    red_cards: int
    player_of_the_match: int
    last_round_index: int
    clean_sheets: int
    goals: int
    highest_rating: float | None
    lowest_rating: float | None
    progressive_passes: int
    high_intensity_sprints: int
    pressures_attempted: int
    pressures_completed: int
    open_play_key_passes: int
    open_play_crosses_attempted: int
    open_play_crosses_completed: int
    corners_taken: int
    touches_in_opposition_box: int
    goalkeeper_appearances: int
    rating_sum: int
    appearances: int
    rated_appearances: int
    goals_allowed: int

    COMPUTED_FIELDS: ClassVar[tuple[str, ...]] = (
        "average_rating",
        "starts",
        "expected_saves",
        "expected_save_percent",
        "expected_goals_conceded_per_90",
        "expected_goals_prevented",
        "expected_goals_prevented_leaderboard",
    )

    @property
    def average_rating(self) -> float | None:
        """Average match rating, or None without rated appearances."""
        return _rating_sum_over(self.rating_sum, self.rated_appearances, 10)

    @property
    def starts(self) -> int:
        """Appearances from the start."""
        return self.appearances - self.substitute_appearances

    @property
    def expected_saves(self) -> float:
        """Shots on target faced less expected goals faced for saves."""
        return self.shots_on_target_faced - self.expected_goals_faced_for_saves

    @property
    def expected_save_percent(self) -> float | None:
        """Expected saves as a percentage of shots on target faced."""
        if not self.shots_on_target_faced:
            return None
        return 100 * self.expected_saves / self.shots_on_target_faced

    @property
    def expected_goals_conceded_per_90(self) -> float | None:
        """Expected goals conceded per 90 minutes, using expected goals on target faced."""
        return _per_90(self.expected_goals_on_target_faced, self.minutes)

    @property
    def expected_goals_prevented(self) -> float:
        """Expected goals on target faced less goals allowed."""
        return self.expected_goals_on_target_faced - self.goals_allowed

    @property
    def expected_goals_prevented_leaderboard(self) -> float:
        """Expected goals faced for saves less goals allowed, as the game's leaderboard shows."""
        return self.expected_goals_faced_for_saves - self.goals_allowed

    @property
    def goals_prevented(self) -> float:
        """Alias for the game leaderboard's expected goals prevented."""
        return self.expected_goals_prevented_leaderboard

    @property
    def expected_goals_prevented_from_saves(self) -> float:
        """Alias for the game leaderboard's expected goals prevented."""
        return self.expected_goals_prevented_leaderboard

    @property
    def expected_goals_on_target_faced_per_90(self) -> float | None:
        """Alias for expected goals conceded per 90 minutes."""
        return self.expected_goals_conceded_per_90

    @property
    def highest_match_rating(self) -> float | None:
        """Alias for highest_rating."""
        return self.highest_rating

    @property
    def lowest_match_rating(self) -> float | None:
        """Alias for lowest_rating."""
        return self.lowest_rating


register_field_statuses(
    CompetitionPlayerStats,
    verified=(
        "player_key",
        "player_uid",
        "player_name",
        "team_id",
        "club_uid",
        "club_name",
        "club_short_name",
        "expected_goals",
        "expected_assists",
        "expected_goals_on_target_faced",
        "expected_goals_faced_for_saves",
        "set_piece_expected_assists",
        "open_play_expected_assists",
        "non_penalty_expected_goals",
        "minutes",
        "passes_attempted",
        "passes_completed",
        "tackles_attempted",
        "tackles_completed",
        "dribbles",
        "shots",
        "shots_on_target",
        "fouls_made",
        "fouls_against",
        "distance_km",
        "offsides",
        "crosses_attempted",
        "crosses_completed",
        "key_passes",
        "key_tackles",
        "key_headers",
        "interceptions",
        "mistakes_leading_to_goal",
        "saves_held",
        "saves_parried",
        "saves_tipped",
        "aerial_challenges_attempted",
        "headers_won",
        "shots_blocked",
        "clear_cut_chances_created",
        "blocks",
        "free_kick_goals",
        "possession_won",
        "possession_lost",
        "clearances",
        "shots_on_target_faced",
        "substitute_appearances",
        "penalties_taken",
        "penalties_scored",
        "penalties_faced",
        "penalties_saved",
        "assists",
        "team_goals_for",
        "team_goals_against",
        "matches_won",
        "matches_lost",
        "yellow_cards",
        "red_cards",
        "player_of_the_match",
        "clean_sheets",
        "goals",
        "highest_rating",
        "lowest_rating",
        "progressive_passes",
        "high_intensity_sprints",
        "pressures_attempted",
        "pressures_completed",
        "open_play_key_passes",
        "open_play_crosses_attempted",
        "open_play_crosses_completed",
        "goalkeeper_appearances",
        "rating_sum",
        "appearances",
        "rated_appearances",
        "goals_allowed",
        "average_rating",
        "starts",
        "expected_saves",
        "expected_save_percent",
        "expected_goals_conceded_per_90",
        "expected_goals_prevented",
        "expected_goals_prevented_leaderboard",
    ),
    unconfirmed=(
        "competition_id",
        "team_slot",
        "period_rating_sum",
        "period_rated_appearances",
        "period_goals",
        "period_goals_allowed",
        "period_assists",
        "period_clean_sheets",
        "last_round_index",
        "corners_taken",
        "touches_in_opposition_box",
    ),
)
