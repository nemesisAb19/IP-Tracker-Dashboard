"""
Manual rule engine for live visitor log records.

This layer is where project-specific logic decides how an IP should be labeled.
Keeping these rules separate makes them easy to tune without touching extraction
or enrichment code.
"""

from app.services.visitor_log_types import EnrichedIPActivity, ReviewedIPActivity


def _determine_entity_type(bot_hits: int, hit_frequency: int) -> str:
    """
    Convert accumulated behavior into a Human/Bot classification.

    Current rule design:
    - any explicit bot evidence in the raw log pushes the IP into Bot
    - unusually high repetition can also imply automation
    - otherwise we classify the IP as Human
    """

    if bot_hits > 0 or hit_frequency >= 12:
        return "Bot"
    return "Human"


def _determine_status_label(bot_hits: int, hit_frequency: int) -> str:
    """
    Assign a human-readable risk label based on manual heuristics.

    Current rule design:
    - heavy bot evidence or very high volume => Recommended Block
    - lighter bot evidence or moderate repetition => Suspicious
    - everything else => Normal
    """

    if bot_hits >= 3 or hit_frequency >= 12:
        return "Recommended Block"
    if bot_hits > 0 or hit_frequency >= 5:
        return "Suspicious"
    return "Normal"


def apply_manual_rules(records: list[EnrichedIPActivity]) -> list[ReviewedIPActivity]:
    """
    Run the manual rule engine over enriched IP activity records.

    This is where raw counts become analyst-friendly labels. The frontend does
    not need to understand these heuristics; it only renders the outcome.
    """

    reviewed_records: list[ReviewedIPActivity] = []

    for record in records:
        # Compute the actor type first so the status logic and final response can
        # stay consistent with one shared interpretation of the IP's behavior.
        entity_type = _determine_entity_type(
            bot_hits=record.bot_hits,
            hit_frequency=record.hit_frequency,
        )

        # Compute the status label from the same underlying counters. Keeping
        # this logic in the backend ensures React never has to duplicate rules.
        status_label = _determine_status_label(
            bot_hits=record.bot_hits,
            hit_frequency=record.hit_frequency,
        )

        reviewed_records.append(
            ReviewedIPActivity(
                ip_address=record.ip_address,
                hit_frequency=record.hit_frequency,
                latest_access_utc=record.latest_access_utc,
                latest_access_ist=record.latest_access_ist,
                geolocation=record.geolocation,
                entity_type=entity_type,
                status_label=status_label,
                latest_access_url=record.latest_access_url,
            )
        )

    return reviewed_records
