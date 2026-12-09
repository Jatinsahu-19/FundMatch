"""
FundWise AI — Deadline Monitoring Agent
Categorizes funding opportunities by deadline urgency.
Pure date arithmetic — no LLM calls.
"""
import logging
from datetime import date, timedelta

logger = logging.getLogger(__name__)

# Thresholds
EXPIRING_SOON_DAYS = 7
UPCOMING_DAYS = 30


class DeadlineMonitoringAgent:

    def categorize(
        self,
        opportunities: list[dict],
        reference_date: date | None = None,
    ) -> dict:
        """
        Categorize opportunities by deadline urgency.

        Args:
            opportunities:  List of opportunity dicts.
            reference_date: Date to compare against. Defaults to today.

        Returns:
            dict with keys: expired, expiring_soon, upcoming, future, rolling
            Each value is a list of simplified opportunity dicts.
        """
        today = reference_date or date.today()

        expired = []
        expiring_soon = []
        upcoming = []
        future = []
        rolling = []

        for opp in opportunities:
            summary = {
                "opportunity_id": opp.get("_id", ""),
                "title": opp.get("title", ""),
                "organization": opp.get("organization", ""),
                "application_url": opp.get("application_url", ""),
            }

            if opp.get("is_rolling"):
                rolling.append({**summary, "note": "Rolling deadline — apply any time"})
                continue

            deadline_str = opp.get("deadline")
            if not deadline_str:
                rolling.append({**summary, "note": "No deadline specified"})
                continue

            try:
                dl = date.fromisoformat(deadline_str)
                days_remaining = (dl - today).days
                entry = {**summary, "deadline": deadline_str, "days_remaining": days_remaining}

                if days_remaining < 0:
                    expired.append({**entry, "note": f"Expired {abs(days_remaining)} days ago"})
                elif days_remaining <= EXPIRING_SOON_DAYS:
                    expiring_soon.append({**entry, "note": f"Closing in {days_remaining} days — apply soon!"})
                elif days_remaining <= UPCOMING_DAYS:
                    upcoming.append({**entry, "note": f"Deadline in {days_remaining} days"})
                else:
                    future.append({**entry, "note": f"Deadline in {days_remaining} days"})

            except ValueError:
                rolling.append({**summary, "note": "Invalid deadline format"})

        logger.info(
            f"DeadlineAgent: {len(rolling)} rolling, {len(expiring_soon)} expiring soon, "
            f"{len(upcoming)} upcoming, {len(future)} future, {len(expired)} expired."
        )

        return {
            "rolling": rolling,
            "expiring_soon": expiring_soon,
            "upcoming": upcoming,
            "future": future,
            "expired": expired,
            "summary": {
                "rolling": len(rolling),
                "expiring_soon": len(expiring_soon),
                "upcoming": len(upcoming),
                "future": len(future),
                "expired": len(expired),
            },
        }
