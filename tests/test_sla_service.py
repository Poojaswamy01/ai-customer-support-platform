from datetime import datetime, timedelta

import pytest

from src.sla_service import (
    calculate_sla_deadlines,
    evaluate_sla,
    get_sla_policy,
)


def test_critical_sla_deadlines():
    created_at = datetime(2026, 8, 12, 10, 0, 0)

    deadlines = calculate_sla_deadlines(
        priority="Critical",
        created_at=created_at,
    )

    assert deadlines["first_response_due_at"] == datetime(
        2026, 8, 12, 10, 15, 0
    )

    assert deadlines["resolution_due_at"] == datetime(
        2026, 8, 12, 14, 0, 0
    )


def test_high_priority_ticket_within_sla():
    created_at = datetime(2026, 8, 12, 10, 0, 0)

    result = evaluate_sla(
        priority="High",
        created_at=created_at,
        first_response_at=created_at + timedelta(
            minutes=45
        ),
        resolved_at=created_at + timedelta(
            hours=7
        ),
    )

    assert result.first_response_breached is False
    assert result.resolution_breached is False
    assert result.is_sla_breached is False


def test_high_priority_first_response_breach():
    created_at = datetime(2026, 8, 12, 10, 0, 0)

    result = evaluate_sla(
        priority="High",
        created_at=created_at,
        first_response_at=created_at + timedelta(
            minutes=90
        ),
        resolved_at=created_at + timedelta(
            hours=7
        ),
    )

    assert result.first_response_breached is True
    assert result.resolution_breached is False
    assert result.is_sla_breached is True


def test_medium_priority_resolution_breach():
    created_at = datetime(2026, 8, 12, 10, 0, 0)

    result = evaluate_sla(
        priority="Medium",
        created_at=created_at,
        first_response_at=created_at + timedelta(
            hours=2
        ),
        resolved_at=created_at + timedelta(
            hours=30
        ),
    )

    assert result.first_response_breached is False
    assert result.resolution_breached is True
    assert result.is_sla_breached is True


def test_unresolved_ticket_is_overdue():
    created_at = datetime(2026, 8, 10, 10, 0, 0)
    current_time = datetime(2026, 8, 13, 11, 0, 0)

    result = evaluate_sla(
        priority="Low",
        created_at=created_at,
        current_time=current_time,
    )

    assert result.first_response_breached is True
    assert result.resolution_breached is True
    assert result.is_sla_breached is True


def test_invalid_priority():
    with pytest.raises(ValueError):
        get_sla_policy("Emergency")