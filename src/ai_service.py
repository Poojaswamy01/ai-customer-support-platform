from dataclasses import asdict, dataclass
from typing import Dict, List, Tuple

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer


@dataclass
class TicketAnalysis:
    """Stores the complete AI analysis of a support ticket."""

    category: str
    sentiment: str
    priority: str
    urgency_score: float
    classification_confidence: float
    suggested_response: str

    def to_dict(self) -> Dict:
        return asdict(self)


CATEGORY_KEYWORDS: Dict[str, List[str]] = {
    "Billing and Payment": [
        "payment",
        "billing",
        "bill",
        "charged",
        "charge",
        "deducted",
        "transaction",
        "invoice",
        "credit card",
        "debit card",
        "upi",
    ],
    "Account and Login": [
        "login",
        "log in",
        "password",
        "account",
        "sign in",
        "otp",
        "verification",
        "locked",
        "unauthorized access",
        "unknown login",
    ],
    "Technical Issue": [
        "error",
        "bug",
        "crash",
        "crashes",
        "not working",
        "unavailable",
        "outage",
        "server",
        "application",
        "app",
        "system",
        "export",
    ],
    "Order and Delivery": [
        "order",
        "delivery",
        "delivered",
        "shipment",
        "shipping",
        "tracking",
        "courier",
        "package",
        "damaged",
        "late",
    ],
    "Refund and Cancellation": [
        "refund",
        "cancel",
        "cancellation",
        "return",
        "reversal",
        "money back",
        "subscription cancellation",
    ],
    "Product Information": [
        "product",
        "feature",
        "features",
        "plan",
        "pricing",
        "price",
        "availability",
        "demo",
        "information",
        "how to use",
        "dashboard",
        "analytics",
    ],
    "Feedback and Complaint": [
        "feedback",
        "complaint",
        "service",
        "experience",
        "happy",
        "excellent",
        "poor",
        "disappointed",
        "satisfied",
        "helpful agent",
    ],
}


CRITICAL_KEYWORDS = [
    "fraud",
    "hacked",
    "account compromised",
    "unauthorized access",
    "unknown login",
    "security breach",
    "data breach",
    "entire team",
    "all employees",
    "service outage",
    "business operations have stopped",
    "system down",
    "immediately",
]


HIGH_KEYWORDS = [
    "urgent",
    "deducted twice",
    "charged twice",
    "duplicate charge",
    "payment failed",
    "severe",
    "repeated failure",
    "seven days late",
    "not received",
    "cannot access",
    "can't access",
    "crashes",
]


LOW_KEYWORDS = [
    "information",
    "enquiry",
    "inquiry",
    "would like to know",
    "feature",
    "features",
    "pricing",
    "feedback",
    "thank you",
    "excellent",
    "very happy",
]


NEGATIVE_PHRASES = [
    "deducted twice",
    "charged twice",
    "duplicate charge",
    "payment failed",
    "unable to",
    "cannot access",
    "can't access",
    "not working",
    "not received",
    "did not receive",
    "crash",
    "crashes",
    "error",
    "failed",
    "failure",
    "unavailable",
    "outage",
    "delayed",
    "late",
    "damaged",
    "refund delay",
    "unauthorized",
    "unknown login",
    "hacked",
    "fraud",
    "compromised",
    "disappointed",
    "poor service",
]


POSITIVE_PHRASES = [
    "thank you",
    "excellent service",
    "very happy",
    "great support",
    "satisfied",
    "resolved quickly",
    "helpful agent",
    "good experience",
]


INFORMATION_PHRASES = [
    "would like to know",
    "please provide information",
    "want to know",
    "is included",
    "are included",
    "pricing information",
    "product information",
    "feature information",
]


RESPONSE_TEMPLATES = {
    "Billing and Payment": (
        "We apologize for the billing inconvenience. Our billing team will "
        "verify the transaction details and provide an update shortly."
    ),
    "Account and Login": (
        "We are sorry that you are unable to access your account. Our account "
        "support team will verify the issue and help restore secure access."
    ),
    "Technical Issue": (
        "We apologize for the technical difficulty. Our technical team will "
        "review the issue and investigate the relevant system logs."
    ),
    "Order and Delivery": (
        "We apologize for the delivery inconvenience. Our support team will "
        "check the order with the delivery partner and share an update."
    ),
    "Refund and Cancellation": (
        "We have received your refund or cancellation request. Our billing "
        "team will review the request and confirm the next steps."
    ),
    "Product Information": (
        "Thank you for your interest. Our team will provide the requested "
        "product, feature, or pricing information."
    ),
    "Feedback and Complaint": (
        "Thank you for sharing your feedback. We value your experience and "
        "will review your comments with the relevant team."
    ),
    "Other": (
        "Thank you for contacting support. We have received your request and "
        "will route it to the appropriate team."
    ),
}


sentiment_analyzer = SentimentIntensityAnalyzer()


def normalize_text(subject: str, description: str) -> str:
    """Combine and normalize the ticket subject and description."""

    subject = subject or ""
    description = description or ""

    return f"{subject} {description}".strip().lower()


def classify_category(text: str) -> Tuple[str, float]:
    """Classify a ticket using explainable keyword matching."""

    category_scores: Dict[str, int] = {}

    for category, keywords in CATEGORY_KEYWORDS.items():
        category_scores[category] = sum(
            1 for keyword in keywords if keyword in text
        )

    best_category = max(category_scores, key=category_scores.get)
    best_score = category_scores[best_category]
    total_matches = sum(category_scores.values())

    if best_score == 0:
        return "Other", 60.0

    confidence = 70.0 + (best_score * 5)

    if total_matches > 0:
        dominance_bonus = (best_score / total_matches) * 10
        confidence += dominance_bonus

    confidence = min(round(confidence, 2), 99.0)

    return best_category, confidence


def detect_sentiment(text: str) -> Tuple[str, float]:
    """
    Detect sentiment using VADER and support-domain business rules.

    Complaint phrases override polite wording that could otherwise
    be incorrectly interpreted as positive.
    """

    scores = sentiment_analyzer.polarity_scores(text)
    compound_score = scores["compound"]

    negative_matches = sum(
        1 for phrase in NEGATIVE_PHRASES if phrase in text
    )

    positive_matches = sum(
        1 for phrase in POSITIVE_PHRASES if phrase in text
    )

    information_matches = sum(
        1 for phrase in INFORMATION_PHRASES if phrase in text
    )

    if negative_matches > positive_matches:
        sentiment = "Negative"
        compound_score = min(compound_score, -0.25)

    elif positive_matches > negative_matches:
        sentiment = "Positive"
        compound_score = max(compound_score, 0.25)

    elif information_matches > 0:
        sentiment = "Neutral"
        compound_score = 0.0

    elif compound_score >= 0.2:
        sentiment = "Positive"

    elif compound_score <= -0.2:
        sentiment = "Negative"

    else:
        sentiment = "Neutral"

    return sentiment, round(compound_score, 4)


def detect_priority(
    text: str,
    sentiment: str,
    compound_score: float,
) -> Tuple[str, float]:
    """Calculate urgency and assign the corresponding ticket priority."""

    critical_matches = sum(
        1 for keyword in CRITICAL_KEYWORDS if keyword in text
    )

    high_matches = sum(
        1 for keyword in HIGH_KEYWORDS if keyword in text
    )

    low_matches = sum(
        1 for keyword in LOW_KEYWORDS if keyword in text
    )

    urgency_score = 35.0
    urgency_score += critical_matches * 35
    urgency_score += high_matches * 15
    urgency_score -= low_matches * 8

    if sentiment == "Negative":
        urgency_score += abs(compound_score) * 20

    elif sentiment == "Positive":
        urgency_score -= compound_score * 15

    urgency_score = max(
        0.0,
        min(round(urgency_score, 2), 100.0),
    )

    if critical_matches > 0 or urgency_score >= 90:
        priority = "Critical"

    elif high_matches > 0 or urgency_score >= 70:
        priority = "High"

    elif urgency_score >= 35:
        priority = "Medium"

    else:
        priority = "Low"

    return priority, urgency_score


def generate_suggested_response(
    category: str,
    priority: str,
) -> str:
    """Generate a response suggestion using category templates."""

    response = RESPONSE_TEMPLATES.get(
        category,
        RESPONSE_TEMPLATES["Other"],
    )

    if priority == "Critical":
        return (
            "Your request has been marked as Critical. "
            f"{response} It has been escalated for immediate attention."
        )

    if priority == "High":
        return (
            "Your request has been marked as High priority. "
            f"{response}"
        )

    return response


def analyze_ticket(
    subject: str,
    description: str,
) -> TicketAnalysis:
    """Run the complete ticket-analysis pipeline."""

    text = normalize_text(subject, description)

    if len(text) < 10:
        raise ValueError(
            "The subject and description must contain meaningful information."
        )

    category, confidence = classify_category(text)

    sentiment, compound_score = detect_sentiment(text)

    priority, urgency_score = detect_priority(
        text,
        sentiment,
        compound_score,
    )

    suggested_response = generate_suggested_response(
        category,
        priority,
    )

    return TicketAnalysis(
        category=category,
        sentiment=sentiment,
        priority=priority,
        urgency_score=urgency_score,
        classification_confidence=confidence,
        suggested_response=suggested_response,
    )


if __name__ == "__main__":
    sample_analysis = analyze_ticket(
        subject="Payment deducted twice",
        description=(
            "My payment was deducted twice. "
            "Please reverse the duplicate charge urgently."
        ),
    )

    print("\nTicket Analysis Result")
    print("-" * 40)

    for field, value in sample_analysis.to_dict().items():
        print(f"{field}: {value}")