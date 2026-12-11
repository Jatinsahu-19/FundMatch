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
            Each value is a list of full opportunity dicts with added deadline info.
        """
        today = reference_date or date.today()

        expired = []
        expiring_soon = []
        upcoming = []
        future = []
        rolling = []

        for opp in opportunities:
            # Create a copy with added deadline info
            base = dict(opp)
            
            if opp.get("is_rolling"):
                base["days_remaining"] = None
                base["deadline_status"] = "rolling"
                base["deadline_note"] = "Rolling deadline — apply any time"
                rolling.append(base)
                continue

            deadline_str = opp.get("deadline")
            if not deadline_str:
                base["days_remaining"] = None
                base["deadline_status"] = "rolling"
                base["deadline_note"] = "No deadline specified"
                rolling.append(base)
                continue

            try:
                dl = date.fromisoformat(deadline_str)
                days_remaining = (dl - today).days
                base["days_remaining"] = days_remaining
                base["deadline"] = deadline_str

                if days_remaining < 0:
                    base["deadline_status"] = "expired"
                    base["deadline_note"] = f"Expired {abs(days_remaining)} days ago"
                    expired.append(base)
                elif days_remaining <= EXPIRING_SOON_DAYS:
                    base["deadline_status"] = "expiring_soon"
                    base["deadline_note"] = f"Closing in {days_remaining} days — apply soon!"
                    expiring_soon.append(base)
                elif days_remaining <= UPCOMING_DAYS:
                    base["deadline_status"] = "upcoming"
                    base["deadline_note"] = f"Deadline in {days_remaining} days"
                    upcoming.append(base)
                else:
                    base["deadline_status"] = "future"
                    base["deadline_note"] = f"Deadline in {days_remaining} days"
                    future.append(base)

            except ValueError:
                base["days_remaining"] = None
                base["deadline_status"] = "rolling"
                base["deadline_note"] = "Invalid deadline format"
                rolling.append(base)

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
