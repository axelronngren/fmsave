"""Competition reputation and confederation rank, one row per competition."""

from __future__ import annotations

from dataclasses import dataclass

from fmsave._status import register_field_statuses


@dataclass(frozen=True, slots=True)
class CompetitionReputation:
    """One competition's stored reputation and confederation rank.

    All fields are unconfirmed.

    Attributes:
        competition_id: Id of the competition, as `Competition.id` (unconfirmed).
        database_id: The competition's id in the game's installed database, as
            `Competition.database_id` (unconfirmed).
        nation_id: Save-local id of the nation the competition belongs to, or None when the
            stored value is empty (unconfirmed).
        reputation: Competition reputation from 0 to 200. A stored 0 is kept and probably
            means "not set" (unconfirmed).
        confederation_rank: Rank within the confederation, or None when the stored rank is
            empty (unconfirmed).
    """

    competition_id: int
    database_id: int
    nation_id: int | None
    reputation: int
    confederation_rank: int | None


register_field_statuses(
    CompetitionReputation,
    unconfirmed=(
        "competition_id",
        "database_id",
        "nation_id",
        "reputation",
        "confederation_rank",
    ),
)
