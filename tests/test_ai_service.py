import pytest

from src.ai_service import analyze_ticket


def test_duplicate_payment_ticket():
    result = analyze_ticket(
        "Payment deducted twice",
        (
            "My payment was deducted twice. "
            "Please reverse the duplicate charge urgently."
        ),
    )

    assert result.category == "Billing and Payment"
    assert result.sentiment == "Negative"
    assert result.priority == "High"
    assert result.urgency_score >= 70
    assert result.classification_confidence >= 70


def test_critical_security_ticket():
    result = analyze_ticket(
        "Unauthorized account access",
        (
            "I noticed an unknown login and account changes. "
            "Please block access immediately."
        ),
    )

    assert result.category == "Account and Login"
    assert result.sentiment == "Negative"
    assert result.priority == "Critical"
    assert result.urgency_score >= 90


def test_product_information_ticket():
    result = analyze_ticket(
        "Basic plan features",
        (
            "I would like to know whether analytics dashboards "
            "are included in the basic plan."
        ),
    )

    assert result.category == "Product Information"
    assert result.sentiment == "Neutral"
    assert result.priority == "Low"


def test_positive_feedback_ticket():
    result = analyze_ticket(
        "Excellent assistance",
        (
            "The helpful agent resolved my issue quickly. "
            "I am very happy with the excellent service."
        ),
    )

    assert result.category == "Feedback and Complaint"
    assert result.sentiment == "Positive"
    assert result.priority == "Low"


def test_technical_issue_ticket():
    result = analyze_ticket(
        "Application crashes during export",
        (
            "The application crashes whenever I export a report. "
            "This issue has happened repeatedly."
        ),
    )

    assert result.category == "Technical Issue"
    assert result.sentiment == "Negative"
    assert result.priority in ["High", "Critical"]


def test_short_ticket_is_rejected():
    with pytest.raises(ValueError):
        analyze_ticket("", "help")