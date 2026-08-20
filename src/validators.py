import re
from typing import Dict


EMAIL_PATTERN = re.compile(
    r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
)

VALID_SOURCES = {"Form", "CSV", "API"}


def validate_ticket_input(
    customer_name: str,
    customer_email: str,
    subject: str,
    description: str,
    source: str = "Form",
) -> Dict[str, str]:
    """Validate and clean customer ticket information."""

    cleaned_data = {
        "customer_name": (customer_name or "").strip(),
        "customer_email": (customer_email or "").strip().lower(),
        "subject": (subject or "").strip(),
        "description": (description or "").strip(),
        "source": (source or "Form").strip().title(),
    }

    if len(cleaned_data["customer_name"]) < 2:
        raise ValueError(
            "Customer name must contain at least 2 characters."
        )

    if not EMAIL_PATTERN.match(cleaned_data["customer_email"]):
        raise ValueError("Enter a valid customer email address.")

    if len(cleaned_data["subject"]) < 5:
        raise ValueError(
            "Ticket subject must contain at least 5 characters."
        )

    if len(cleaned_data["subject"]) > 200:
        raise ValueError(
            "Ticket subject cannot exceed 200 characters."
        )

    if len(cleaned_data["description"]) < 10:
        raise ValueError(
            "Ticket description must contain at least 10 characters."
        )

    if cleaned_data["source"] not in VALID_SOURCES:
        valid_sources = ", ".join(sorted(VALID_SOURCES))

        raise ValueError(
            f"Invalid source. Valid sources are: {valid_sources}."
        )

    return cleaned_data