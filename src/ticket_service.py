from datetime import datetime
from typing import Dict, Optional

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from src.ai_service import analyze_ticket
from src.database import engine
from src.sla_service import calculate_sla_deadlines
from src.validators import validate_ticket_input


def get_or_create_customer(
    connection,
    full_name: str,
    email: str,
    phone: Optional[str] = None,
    customer_type: str = "Individual",
) -> int:
    """Return an existing customer ID or create a new customer."""

    existing_customer_id = connection.execute(
        text(
            """
            SELECT customer_id
            FROM customers
            WHERE email = :email
            """
        ),
        {"email": email},
    ).scalar()

    if existing_customer_id:
        return int(existing_customer_id)

    result = connection.execute(
        text(
            """
            INSERT INTO customers (
                full_name,
                email,
                phone,
                customer_type
            )
            VALUES (
                :full_name,
                :email,
                :phone,
                :customer_type
            )
            """
        ),
        {
            "full_name": full_name,
            "email": email,
            "phone": phone,
            "customer_type": customer_type,
        },
    )

    return int(result.lastrowid)


def get_category_id(connection, category_name: str) -> int:
    """Retrieve the database ID for an AI-predicted category."""

    category_id = connection.execute(
        text(
            """
            SELECT category_id
            FROM categories
            WHERE category_name = :category_name
              AND is_active = TRUE
            """
        ),
        {"category_name": category_name},
    ).scalar()

    if category_id is None:
        raise ValueError(
            f"Category '{category_name}' does not exist in the database."
        )

    return int(category_id)


def get_sla_policy_id(connection, priority: str) -> int:
    """Retrieve the SLA policy ID for the predicted priority."""

    sla_policy_id = connection.execute(
        text(
            """
            SELECT sla_policy_id
            FROM sla_policies
            WHERE priority = :priority
            """
        ),
        {"priority": priority},
    ).scalar()

    if sla_policy_id is None:
        raise ValueError(
            f"SLA policy for priority '{priority}' does not exist."
        )

    return int(sla_policy_id)


def create_ticket(
    customer_name: str,
    customer_email: str,
    subject: str,
    description: str,
    phone: Optional[str] = None,
    customer_type: str = "Individual",
    source: str = "Form",
) -> Dict:
    """
    Validate, analyse and store a new customer-support ticket.

    Returns the saved ticket and its AI analysis.
    """

    validated = validate_ticket_input(
        customer_name=customer_name,
        customer_email=customer_email,
        subject=subject,
        description=description,
        source=source,
    )

    analysis = analyze_ticket(
        subject=validated["subject"],
        description=validated["description"],
    )

    created_at = datetime.now()

    deadlines = calculate_sla_deadlines(
        priority=analysis.priority,
        created_at=created_at,
    )

    try:
        with engine.begin() as connection:
            customer_id = get_or_create_customer(
                connection=connection,
                full_name=validated["customer_name"],
                email=validated["customer_email"],
                phone=phone,
                customer_type=customer_type,
            )

            category_id = get_category_id(
                connection,
                analysis.category,
            )

            sla_policy_id = get_sla_policy_id(
                connection,
                analysis.priority,
            )

            insert_result = connection.execute(
                text(
                    """
                    INSERT INTO tickets (
                        customer_id,
                        category_id,
                        assigned_user_id,
                        sla_policy_id,
                        subject,
                        description,
                        source,
                        status,
                        priority,
                        sentiment,
                        urgency_score,
                        classification_confidence,
                        ai_suggested_response,
                        created_at,
                        resolution_due_at,
                        is_sla_breached
                    )
                    VALUES (
                        :customer_id,
                        :category_id,
                        NULL,
                        :sla_policy_id,
                        :subject,
                        :description,
                        :source,
                        'Open',
                        :priority,
                        :sentiment,
                        :urgency_score,
                        :classification_confidence,
                        :ai_suggested_response,
                        :created_at,
                        :resolution_due_at,
                        FALSE
                    )
                    """
                ),
                {
                    "customer_id": customer_id,
                    "category_id": category_id,
                    "sla_policy_id": sla_policy_id,
                    "subject": validated["subject"],
                    "description": validated["description"],
                    "source": validated["source"],
                    "priority": analysis.priority,
                    "sentiment": analysis.sentiment,
                    "urgency_score": analysis.urgency_score,
                    "classification_confidence": (
                        analysis.classification_confidence
                    ),
                    "ai_suggested_response": (
                        analysis.suggested_response
                    ),
                    "created_at": created_at,
                    "resolution_due_at": (
                        deadlines["resolution_due_at"]
                    ),
                },
            )

            ticket_id = int(insert_result.lastrowid)

            saved_ticket = connection.execute(
                text(
                    """
                    SELECT
                        ticket_id,
                        ticket_number,
                        subject,
                        status,
                        priority,
                        sentiment,
                        urgency_score,
                        classification_confidence,
                        created_at,
                        resolution_due_at
                    FROM tickets
                    WHERE ticket_id = :ticket_id
                    """
                ),
                {"ticket_id": ticket_id},
            ).mappings().one()

        return {
            "success": True,
            "ticket": dict(saved_ticket),
            "category": analysis.category,
            "first_response_due_at": (
                deadlines["first_response_due_at"]
            ),
            "suggested_response": analysis.suggested_response,
        }

    except (SQLAlchemyError, ValueError) as error:
        return {
            "success": False,
            "error": str(error),
        }


def get_ticket_by_number(ticket_number: str) -> Optional[Dict]:
    """Retrieve complete ticket information using its public number."""

    query = text(
        """
        SELECT
            t.ticket_id,
            t.ticket_number,
            c.full_name AS customer_name,
            c.email AS customer_email,
            cat.category_name,
            t.subject,
            t.description,
            t.source,
            t.status,
            t.priority,
            t.sentiment,
            t.urgency_score,
            t.classification_confidence,
            t.ai_suggested_response,
            t.created_at,
            t.resolution_due_at,
            t.is_sla_breached
        FROM tickets AS t
        JOIN customers AS c
          ON t.customer_id = c.customer_id
        LEFT JOIN categories AS cat
          ON t.category_id = cat.category_id
        WHERE t.ticket_number = :ticket_number
        """
    )

    with engine.connect() as connection:
        ticket = connection.execute(
            query,
            {"ticket_number": ticket_number},
        ).mappings().first()

    return dict(ticket) if ticket else None


if __name__ == "__main__":
    result = create_ticket(
        customer_name="Test Customer",
        customer_email="test.customer@example.com",
        subject="Payment deducted twice",
        description=(
            "My payment was deducted twice. "
            "Please reverse the duplicate charge urgently."
        ),
        phone="9876501999",
        source="Form",
    )

    if result["success"]:
        ticket = result["ticket"]

        print("\nTicket created successfully!")
        print("-" * 40)
        print(f"Ticket ID: {ticket['ticket_id']}")
        print(f"Ticket number: {ticket['ticket_number']}")
        print(f"Category: {result['category']}")
        print(f"Priority: {ticket['priority']}")
        print(f"Sentiment: {ticket['sentiment']}")
        print(f"Urgency score: {ticket['urgency_score']}")
        print(
            "Classification confidence: "
            f"{ticket['classification_confidence']}"
        )
        print(
            "Resolution due at: "
            f"{ticket['resolution_due_at']}"
        )
    else:
        print("Ticket creation failed.")
        print(result["error"])