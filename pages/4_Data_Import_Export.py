from io import StringIO

import pandas as pd
import streamlit as st
from sqlalchemy import text

from src.database import engine
from src.ticket_service import create_ticket


st.set_page_config(
    page_title="Data Import and Export",
    page_icon="📁",
    layout="wide",
)


REQUIRED_COLUMNS = [
    "customer_name",
    "customer_email",
    "subject",
    "description",
]

OPTIONAL_COLUMNS = [
    "phone",
    "customer_type",
]


@st.cache_data(ttl=30)
def load_export_data() -> pd.DataFrame:
    """Load Power BI-ready ticket data from MySQL."""

    query = text(
        """
        SELECT
            t.ticket_id,
            t.ticket_number,
            c.customer_id,
            c.full_name AS customer_name,
            c.email AS customer_email,
            c.phone,
            c.customer_type,
            cat.category_name,
            COALESCE(
                u.full_name,
                'Unassigned'
            ) AS assigned_agent,
            COALESCE(
                u.team_name,
                'Unassigned'
            ) AS assigned_team,
            t.subject,
            t.description,
            t.source,
            t.status,
            t.priority,
            t.sentiment,
            t.urgency_score,
            t.classification_confidence,
            t.category_manually_corrected,
            t.priority_manually_corrected,
            t.created_at,
            t.assigned_at,
            t.first_response_at,
            t.resolution_due_at,
            t.resolved_at,
            t.closed_at,
            t.is_sla_breached,

            CASE
                WHEN t.first_response_at IS NOT NULL
                THEN TIMESTAMPDIFF(
                    MINUTE,
                    t.created_at,
                    t.first_response_at
                )
                ELSE NULL
            END AS first_response_minutes,

            CASE
                WHEN t.resolved_at IS NOT NULL
                THEN TIMESTAMPDIFF(
                    MINUTE,
                    t.created_at,
                    t.resolved_at
                )
                WHEN t.closed_at IS NOT NULL
                THEN TIMESTAMPDIFF(
                    MINUTE,
                    t.created_at,
                    t.closed_at
                )
                ELSE NULL
            END AS resolution_minutes,

            CASE
                WHEN t.status IN (
                    'Resolved',
                    'Closed'
                )
                THEN 1
                ELSE 0
            END AS is_completed,

            CASE
                WHEN t.priority IN (
                    'Critical',
                    'High'
                )
                AND t.status NOT IN (
                    'Resolved',
                    'Closed'
                )
                THEN 1
                ELSE 0
            END AS is_high_priority_unresolved

        FROM tickets AS t

        JOIN customers AS c
            ON t.customer_id = c.customer_id

        LEFT JOIN categories AS cat
            ON t.category_id = cat.category_id

        LEFT JOIN users AS u
            ON t.assigned_user_id = u.user_id

        ORDER BY t.ticket_id
        """
    )

    with engine.connect() as connection:
        return pd.read_sql(query, connection)


def create_template() -> pd.DataFrame:
    """Return an example CSV import template."""

    return pd.DataFrame(
        [
            {
                "customer_name": "Riya Kapoor",
                "customer_email": "riya.kapoor@example.com",
                "phone": "9876502001",
                "customer_type": "Individual",
                "subject": "Payment deducted twice",
                "description": (
                    "My payment was deducted twice. "
                    "Please reverse the duplicate charge urgently."
                ),
            },
            {
                "customer_name": "ABC Technologies",
                "customer_email": "support@abctech.example",
                "phone": "9876502002",
                "customer_type": "Business",
                "subject": "Application unavailable",
                "description": (
                    "The application is unavailable for our entire team "
                    "and business operations have stopped."
                ),
            },
        ]
    )


st.title("📁 Ticket Data Import and Export")

st.write(
    "Import customer-support tickets from CSV or export complete "
    "analytics data for Power BI."
)


import_tab, export_tab = st.tabs(
    [
        "CSV Ticket Import",
        "Power BI Export",
    ]
)


with import_tab:
    st.subheader("CSV ticket import")

    st.write(
        "Download the template, add ticket records and upload the "
        "completed CSV file."
    )

    template = create_template()

    st.download_button(
        label="Download CSV Template",
        data=template.to_csv(index=False).encode("utf-8"),
        file_name="ticket_import_template.csv",
        mime="text/csv",
        use_container_width=True,
    )

    with st.expander("CSV column requirements"):
        st.write("**Required columns**")

        for column in REQUIRED_COLUMNS:
            st.write(f"- `{column}`")

        st.write("**Optional columns**")

        for column in OPTIONAL_COLUMNS:
            st.write(f"- `{column}`")

        st.info(
            "Valid customer types are Individual, Business and Premium."
        )

    uploaded_file = st.file_uploader(
        "Upload completed ticket CSV",
        type=["csv"],
    )

    if uploaded_file is not None:
        try:
            uploaded_data = pd.read_csv(uploaded_file)

        except Exception as error:
            st.error("The CSV file could not be read.")
            st.code(str(error))
            st.stop()

        st.write(
            f"Uploaded rows: **{len(uploaded_data)}**"
        )

        st.dataframe(
            uploaded_data,
            use_container_width=True,
            hide_index=True,
        )

        missing_columns = [
            column
            for column in REQUIRED_COLUMNS
            if column not in uploaded_data.columns
        ]

        if missing_columns:
            st.error(
                "Missing required columns: "
                + ", ".join(missing_columns)
            )

        elif uploaded_data.empty:
            st.warning("The uploaded CSV contains no records.")

        else:
            if st.button(
                "Validate and Import Tickets",
                type="primary",
                use_container_width=True,
            ):
                successful_imports = []
                failed_imports = []

                progress_bar = st.progress(0)

                total_rows = len(uploaded_data)

                for position, (_, row) in enumerate(
                    uploaded_data.iterrows(),
                    start=1,
                ):
                    customer_type = row.get(
                        "customer_type",
                        "Individual",
                    )

                    if pd.isna(customer_type):
                        customer_type = "Individual"

                    phone = row.get("phone")

                    if pd.isna(phone):
                        phone = None
                    else:
                        phone = str(phone).strip()

                    try:
                        result = create_ticket(
                            customer_name=str(
                                row.get(
                                    "customer_name",
                                    "",
                                )
                            ),
                            customer_email=str(
                                row.get(
                                    "customer_email",
                                    "",
                                )
                            ),
                            subject=str(
                                row.get(
                                    "subject",
                                    "",
                                )
                            ),
                            description=str(
                                row.get(
                                    "description",
                                    "",
                                )
                            ),
                            phone=phone,
                            customer_type=str(
                                customer_type
                            ).strip().title(),
                            source="CSV",
                        )

                        if result["success"]:
                            ticket = result["ticket"]

                            successful_imports.append(
                                {
                                    "row_number": position + 1,
                                    "ticket_number": (
                                        ticket["ticket_number"]
                                    ),
                                    "category": result["category"],
                                    "priority": ticket["priority"],
                                    "sentiment": ticket["sentiment"],
                                }
                            )

                        else:
                            failed_imports.append(
                                {
                                    "row_number": position + 1,
                                    "error": result["error"],
                                }
                            )

                    except Exception as error:
                        failed_imports.append(
                            {
                                "row_number": position + 1,
                                "error": str(error),
                            }
                        )

                    progress_bar.progress(
                        position / total_rows
                    )

                load_export_data.clear()

                st.success(
                    f"{len(successful_imports)} ticket(s) "
                    "imported successfully."
                )

                if successful_imports:
                    st.subheader("Successful imports")

                    st.dataframe(
                        pd.DataFrame(successful_imports),
                        use_container_width=True,
                        hide_index=True,
                    )

                if failed_imports:
                    st.error(
                        f"{len(failed_imports)} row(s) failed."
                    )

                    failed_data = pd.DataFrame(
                        failed_imports
                    )

                    st.dataframe(
                        failed_data,
                        use_container_width=True,
                        hide_index=True,
                    )

                    st.download_button(
                        label="Download Import Error Report",
                        data=failed_data.to_csv(
                            index=False
                        ).encode("utf-8"),
                        file_name="ticket_import_errors.csv",
                        mime="text/csv",
                    )


with export_tab:
    st.subheader("Power BI analytics export")

    try:
        export_data = load_export_data()

    except Exception as error:
        st.error(
            "Analytics data could not be loaded from MySQL."
        )
        st.code(str(error))
        st.stop()

    st.write(
        f"Available export records: **{len(export_data)}**"
    )

    preview_columns = [
        "ticket_number",
        "customer_name",
        "category_name",
        "assigned_agent",
        "status",
        "priority",
        "sentiment",
        "created_at",
        "is_sla_breached",
    ]

    st.dataframe(
        export_data[preview_columns],
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        label="Download Power BI Ticket Data",
        data=export_data.to_csv(
            index=False
        ).encode("utf-8"),
        file_name="powerbi_ticket_analytics.csv",
        mime="text/csv",
        type="primary",
        use_container_width=True,
    )

    st.info(
        "Import powerbi_ticket_analytics.csv into Power BI Desktop "
        "using Home → Get Data → Text/CSV."
    )

    with st.expander("Exported KPI fields"):
        st.write(
            """
            - `first_response_minutes`
            - `resolution_minutes`
            - `is_sla_breached`
            - `is_completed`
            - `is_high_priority_unresolved`
            - Category, priority, sentiment and status
            - Agent and team information
            - Customer type and ticket source
            """
        )