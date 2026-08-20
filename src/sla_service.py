from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from typing import Dict, Optional


SLA_POLICIES: Dict[str, Dict[str, int]] = {
    "Critical": {
        "first_response_minutes": 15,
        "resolution_minutes": 240,
    },
    "High": {
        "first_response_minutes": 60,
        "resolution_minutes": 480,
    },
    "Medium": {
        "first_response_minutes": 240,
        "resolution_minutes": 1440,
    },
    "Low": {
        "first_response_minutes": 480,
        "resolution_minutes": 2880,
    },
}


@dataclass
class SLAResult:
    priority: str
    first_response_due_at: datetime
    resolution_due_at: datetime
    first_response_breached: bool
    resolution_breached: bool
    is_sla_breached: bool

    def to_dict(self) -> Dict:
        return asdict(self)


def get_sla_policy(priority: str) -> Dict[str, int]:
    """Return the SLA policy corresponding to a priority."""

    normalized_priority = priority.strip().title()

    if normalized_priority not in SLA_POLICIES:
        valid_priorities = ", ".join(SLA_POLICIES.keys())

        raise ValueError(
            f"Invalid priority '{priority}'. "
            f"Valid priorities are: {valid_priorities}."
        )

    return SLA_POLICIES[normalized_priority]


def calculate_sla_deadlines(
    priority: str,
    created_at: Optional[datetime] = None,
) -> Dict[str, datetime]:
    """Calculate first-response and resolution deadlines."""

    created_at = created_at or datetime.now()
    policy = get_sla_policy(priority)

    first_response_due_at = created_at + timedelta(
        minutes=policy["first_response_minutes"]
    )

    resolution_due_at = created_at + timedelta(
        minutes=policy["resolution_minutes"]
    )

    return {
        "first_response_due_at": first_response_due_at,
        "resolution_due_at": resolution_due_at,
    }


def evaluate_sla(
    priority: str,
    created_at: datetime,
    first_response_at: Optional[datetime] = None,
    resolved_at: Optional[datetime] = None,
    current_time: Optional[datetime] = None,
) -> SLAResult:
    """
    Evaluate first-response and resolution SLA compliance.

    For unresolved tickets, the current time is compared with the deadline.
    """

    current_time = current_time or datetime.now()

    deadlines = calculate_sla_deadlines(
        priority=priority,
        created_at=created_at,
    )

    first_response_due_at = deadlines["first_response_due_at"]
    resolution_due_at = deadlines["resolution_due_at"]

    if first_response_at is not None:
        first_response_breached = (
            first_response_at > first_response_due_at
        )
    else:
        first_response_breached = (
            current_time > first_response_due_at
        )

    if resolved_at is not None:
        resolution_breached = resolved_at > resolution_due_at
    else:
        resolution_breached = current_time > resolution_due_at

    is_sla_breached = (
        first_response_breached or resolution_breached
    )

    return SLAResult(
        priority=priority.strip().title(),
        first_response_due_at=first_response_due_at,
        resolution_due_at=resolution_due_at,
        first_response_breached=first_response_breached,
        resolution_breached=resolution_breached,
        is_sla_breached=is_sla_breached,
    )


if __name__ == "__main__":
    sample_created_at = datetime.now()

    sample_result = evaluate_sla(
        priority="Critical",
        created_at=sample_created_at,
        first_response_at=sample_created_at + timedelta(
            minutes=10
        ),
        resolved_at=sample_created_at + timedelta(
            hours=3
        ),
    )

    print("\nSLA Evaluation Result")
    print("-" * 40)

    for field, value in sample_result.to_dict().items():
        print(f"{field}: {value}")