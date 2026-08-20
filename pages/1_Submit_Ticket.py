import streamlit as st

from src.ticket_service import create_ticket


st.set_page_config(
    page_title="Submit Ticket",
    page_icon="📝",
    layout="wide",
)


st.title("📝 Submit a Support Ticket")

st.write(
    "Enter the customer and issue information. The platform will "
    "automatically classify the ticket, detect sentiment and urgency, "
    "calculate SLA deadlines, and save the result in MySQL."
)


with st.form(
    "ticket_submission_form",
    clear_on_submit=False,
):
    st.subheader("Customer information")

    customer_col1, customer_col2 = st.columns(2)

    with customer_col1:
        customer_name = st.text_input(
            "Customer name *",
            placeholder="Enter full name",
        )

        customer_email = st.text_input(
            "Email address *",
            placeholder="customer@example.com",
        )

    with customer_col2:
        phone = st.text_input(
            "Phone number",
            placeholder="Optional",
        )

        customer_type = st.selectbox(
            "Customer type",
            options=[
                "Individual",
                "Business",
                "Premium",
            ],
        )

    st.subheader("Issue information")

    subject = st.text_input(
        "Ticket subject *",
        placeholder="Briefly describe the issue",
        max_chars=200,
    )

    description = st.text_area(
        "Detailed description *",
        placeholder=(
            "Explain what happened, when it started, "
            "and how it affects you."
        ),
        height=180,
    )

    submitted = st.form_submit_button(
        "Analyse and Submit Ticket",
        type="primary",
        use_container_width=True,
    )


if submitted:
    try:
        with st.spinner(
            "Analysing the ticket and saving it to MySQL..."
        ):
            result = create_ticket(
                customer_name=customer_name,
                customer_email=customer_email,
                subject=subject,
                description=description,
                phone=phone or None,
                customer_type=customer_type,
                source="Form",
            )

        if result["success"]:
            ticket = result["ticket"]

            st.success(
                "Ticket created successfully: "
                f"{ticket['ticket_number']}"
            )

            st.subheader("AI analysis results")

            # Display category separately so that the full name is visible.
            st.write(
                f"**Category:** {result['category']}"
            )

            metric_col1, metric_col2, metric_col3 = st.columns(3)

            with metric_col1:
                st.metric(
                    "Priority",
                    ticket["priority"],
                )

            with metric_col2:
                st.metric(
                    "Sentiment",
                    ticket["sentiment"],
                )

            with metric_col3:
                st.metric(
                    "Urgency Score",
                    f"{float(ticket['urgency_score']):.1f}/100",
                )

            # Highlight tickets that require faster action.
            if ticket["priority"] == "Critical":
                st.error(
                    "Critical ticket: immediate escalation required."
                )

            elif ticket["priority"] == "High":
                st.warning(
                    "High-priority ticket: prompt agent action required."
                )

            elif ticket["priority"] == "Medium":
                st.info(
                    "Medium-priority ticket: handle within the "
                    "standard support SLA."
                )

            else:
                st.info(
                    "Low-priority ticket: process through the "
                    "normal support queue."
                )

            confidence = float(
                ticket["classification_confidence"]
            )

            st.write(
                f"**Classification confidence:** {confidence:.1f}%"
            )

            first_response_due = result[
                "first_response_due_at"
            ]

            resolution_due = ticket[
                "resolution_due_at"
            ]

            if hasattr(first_response_due, "strftime"):
                first_response_display = (
                    first_response_due.strftime(
                        "%d %b %Y, %I:%M %p"
                    )
                )
            else:
                first_response_display = str(first_response_due)

            if hasattr(resolution_due, "strftime"):
                resolution_display = resolution_due.strftime(
                    "%d %b %Y, %I:%M %p"
                )
            else:
                resolution_display = str(resolution_due)

            deadline_col1, deadline_col2 = st.columns(2)

            with deadline_col1:
                st.write("**First response due**")
                st.write(first_response_display)

            with deadline_col2:
                st.write("**Resolution due**")
                st.write(resolution_display)

            st.subheader("Suggested response")

            st.info(result["suggested_response"])

            with st.expander("View ticket details"):
                st.write(
                    f"**Ticket ID:** {ticket['ticket_id']}"
                )
                st.write(
                    f"**Ticket number:** "
                    f"{ticket['ticket_number']}"
                )
                st.write(
                    f"**Status:** {ticket['status']}"
                )
                st.write(
                    f"**Source:** Form"
                )
                st.write(
                    f"**Customer type:** {customer_type}"
                )

        else:
            st.error("Ticket creation failed.")
            st.code(result["error"])

    except ValueError as error:
        st.error(str(error))

    except Exception as error:
        st.error(
            "An unexpected error occurred while submitting "
            "the ticket."
        )
        st.code(str(error))