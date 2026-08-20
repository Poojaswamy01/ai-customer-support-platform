from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import text

from src.database import engine


st.set_page_config(
    page_title="Manager Dashboard",
    page_icon="📊",
    layout="wide",
)


ACTIVE_STATUSES = [
    "Open",
    "Assigned",
    "In Progress",
    "Reopened",
]

COMPLETED_STATUSES = [
    "Resolved",
    "Closed",
]


@st.cache_data(ttl=30)
def load_dashboard_data() -> pd.DataFrame:
    """Load support-ticket analytics data from MySQL."""

    query = text(
        """
        SELECT
            t.ticket_id,
            t.ticket_number,
            c.full_name AS customer_name,
            c.customer_type,
            cat.category_name,
            COALESCE(
                u.full_name,
                'Unassigned'
            ) AS assigned_agent,
            t.subject,
            t.description,
            t.source,
            t.status,
            t.priority,
            t.sentiment,
            t.urgency_score,
            t.classification_confidence,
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
            END AS resolution_minutes

        FROM tickets AS t

        JOIN customers AS c
            ON t.customer_id = c.customer_id

        LEFT JOIN categories AS cat
            ON t.category_id = cat.category_id

        LEFT JOIN users AS u
            ON t.assigned_user_id = u.user_id

        ORDER BY t.created_at DESC
        """
    )

    with engine.connect() as connection:
        data = pd.read_sql(query, connection)

    date_columns = [
        "created_at",
        "assigned_at",
        "first_response_at",
        "resolution_due_at",
        "resolved_at",
        "closed_at",
    ]

    for column in date_columns:
        data[column] = pd.to_datetime(
            data[column],
            errors="coerce",
        )

    return data


def format_duration(minutes) -> str:
    """Convert minutes into a readable hours-and-minutes value."""

    if pd.isna(minutes):
        return "N/A"

    minutes = int(round(float(minutes)))
    hours = minutes // 60
    remaining_minutes = minutes % 60

    if hours == 0:
        return f"{remaining_minutes} min"

    if remaining_minutes == 0:
        return f"{hours} hr"

    return f"{hours} hr {remaining_minutes} min"


st.title("📊 Customer Support Manager Dashboard")

st.write(
    "Monitor ticket volume, SLA performance, customer sentiment, "
    "recurring issues and agent workload."
)


try:
    tickets = load_dashboard_data()

except Exception as error:
    st.error("Unable to load dashboard data from MySQL.")
    st.code(str(error))
    st.stop()


if tickets.empty:
    st.info("No ticket data is available.")
    st.stop()


# ---------------------------------------------------------
# Dashboard filters
# ---------------------------------------------------------

st.sidebar.header("Dashboard filters")

minimum_date = tickets["created_at"].min().date()
maximum_date = tickets["created_at"].max().date()

selected_dates = st.sidebar.date_input(
    "Created date range",
    value=(minimum_date, maximum_date),
    min_value=minimum_date,
    max_value=maximum_date,
)

selected_priorities = st.sidebar.multiselect(
    "Priority",
    options=[
        "Critical",
        "High",
        "Medium",
        "Low",
    ],
    default=[
        "Critical",
        "High",
        "Medium",
        "Low",
    ],
)

status_options = [
    "Open",
    "Assigned",
    "In Progress",
    "Resolved",
    "Closed",
    "Reopened",
]

selected_statuses = st.sidebar.multiselect(
    "Status",
    options=status_options,
    default=status_options,
)

category_options = sorted(
    tickets["category_name"]
    .dropna()
    .unique()
    .tolist()
)

selected_categories = st.sidebar.multiselect(
    "Category",
    options=category_options,
    default=category_options,
)


filtered = tickets.copy()

if isinstance(selected_dates, (tuple, list)):
    if len(selected_dates) == 2:
        start_date = selected_dates[0]
        end_date = selected_dates[1]

        filtered = filtered[
            (
                filtered["created_at"].dt.date
                >= start_date
            )
            & (
                filtered["created_at"].dt.date
                <= end_date
            )
        ]

if selected_priorities:
    filtered = filtered[
        filtered["priority"].isin(selected_priorities)
    ]
else:
    filtered = filtered.iloc[0:0]

if selected_statuses:
    filtered = filtered[
        filtered["status"].isin(selected_statuses)
    ]
else:
    filtered = filtered.iloc[0:0]

if selected_categories:
    filtered = filtered[
        filtered["category_name"].isin(
            selected_categories
        )
    ]
else:
    filtered = filtered.iloc[0:0]


if st.sidebar.button(
    "Refresh dashboard",
    use_container_width=True,
):
    load_dashboard_data.clear()
    st.rerun()


if filtered.empty:
    st.warning("No tickets match the selected filters.")
    st.stop()


# ---------------------------------------------------------
# KPI calculations
# ---------------------------------------------------------

total_tickets = len(filtered)

active_tickets = filtered[
    filtered["status"].isin(ACTIVE_STATUSES)
].shape[0]

completed_tickets = filtered[
    filtered["status"].isin(COMPLETED_STATUSES)
].shape[0]

sla_compliant = filtered[
    filtered["is_sla_breached"] == 0
].shape[0]

sla_compliance_percentage = (
    sla_compliant / total_tickets * 100
    if total_tickets
    else 0
)

average_resolution_minutes = filtered[
    "resolution_minutes"
].dropna().mean()

average_first_response_minutes = filtered[
    "first_response_minutes"
].dropna().mean()

high_priority_unresolved = filtered[
    (
        filtered["priority"].isin(
            ["Critical", "High"]
        )
    )
    & (
        filtered["status"].isin(ACTIVE_STATUSES)
    )
].shape[0]


st.subheader("Operational KPIs")

kpi_row1_col1, kpi_row1_col2, kpi_row1_col3, kpi_row1_col4 = (
    st.columns(4)
)

kpi_row1_col1.metric(
    "Total Tickets",
    total_tickets,
)

kpi_row1_col2.metric(
    "Active Tickets",
    active_tickets,
)

kpi_row1_col3.metric(
    "Completed Tickets",
    completed_tickets,
)

kpi_row1_col4.metric(
    "SLA Compliance",
    f"{sla_compliance_percentage:.1f}%",
)


kpi_row2_col1, kpi_row2_col2, kpi_row2_col3 = st.columns(3)

kpi_row2_col1.metric(
    "Average Resolution Time",
    format_duration(average_resolution_minutes),
)

kpi_row2_col2.metric(
    "Average First Response",
    format_duration(average_first_response_minutes),
)

kpi_row2_col3.metric(
    "High-Priority Unresolved",
    high_priority_unresolved,
)


if high_priority_unresolved > 0:
    st.error(
        f"{high_priority_unresolved} Critical or High ticket(s) "
        "remain unresolved."
    )


st.divider()


# ---------------------------------------------------------
# Category and priority charts
# ---------------------------------------------------------

chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    st.subheader("Tickets by category")

    category_counts = (
        filtered["category_name"]
        .fillna("Unclassified")
        .value_counts()
        .reset_index()
    )

    category_counts.columns = [
        "Category",
        "Tickets",
    ]

    category_chart = px.bar(
        category_counts,
        x="Tickets",
        y="Category",
        orientation="h",
        color="Tickets",
        color_continuous_scale="Blues",
    )

    category_chart.update_layout(
        coloraxis_showscale=False,
        yaxis={
            "categoryorder": "total ascending",
        },
    )

    st.plotly_chart(
        category_chart,
        use_container_width=True,
    )


with chart_col2:
    st.subheader("Tickets by priority")

    priority_order = [
        "Critical",
        "High",
        "Medium",
        "Low",
    ]

    priority_counts = (
        filtered["priority"]
        .value_counts()
        .reindex(
            priority_order,
            fill_value=0,
        )
        .reset_index()
    )

    priority_counts.columns = [
        "Priority",
        "Tickets",
    ]

    priority_chart = px.bar(
        priority_counts,
        x="Priority",
        y="Tickets",
        color="Priority",
        color_discrete_map={
            "Critical": "#D62728",
            "High": "#FF7F0E",
            "Medium": "#F2C94C",
            "Low": "#2CA02C",
        },
    )

    st.plotly_chart(
        priority_chart,
        use_container_width=True,
    )


# ---------------------------------------------------------
# Sentiment and status charts
# ---------------------------------------------------------

chart_col3, chart_col4 = st.columns(2)

with chart_col3:
    st.subheader("Sentiment distribution")

    sentiment_counts = (
        filtered["sentiment"]
        .value_counts()
        .reset_index()
    )

    sentiment_counts.columns = [
        "Sentiment",
        "Tickets",
    ]

    sentiment_chart = px.pie(
        sentiment_counts,
        names="Sentiment",
        values="Tickets",
        hole=0.45,
        color="Sentiment",
        color_discrete_map={
            "Positive": "#2CA02C",
            "Neutral": "#4C78A8",
            "Negative": "#D62728",
        },
    )

    st.plotly_chart(
        sentiment_chart,
        use_container_width=True,
    )


with chart_col4:
    st.subheader("Ticket status")

    status_counts = (
        filtered["status"]
        .value_counts()
        .reset_index()
    )

    status_counts.columns = [
        "Status",
        "Tickets",
    ]

    status_chart = px.bar(
        status_counts,
        x="Status",
        y="Tickets",
        color="Status",
    )

    st.plotly_chart(
        status_chart,
        use_container_width=True,
    )


# ---------------------------------------------------------
# Ticket trend
# ---------------------------------------------------------

st.subheader("Ticket volume over time")

daily_tickets = (
    filtered.assign(
        created_date=filtered["created_at"].dt.date
    )
    .groupby("created_date")
    .size()
    .reset_index(name="Tickets")
)

trend_chart = px.line(
    daily_tickets,
    x="created_date",
    y="Tickets",
    markers=True,
)

trend_chart.update_layout(
    xaxis_title="Date",
    yaxis_title="Tickets received",
)

st.plotly_chart(
    trend_chart,
    use_container_width=True,
)


# ---------------------------------------------------------
# Agent performance
# ---------------------------------------------------------

st.subheader("Agent workload and performance")

assigned_tickets = filtered[
    filtered["assigned_agent"] != "Unassigned"
].copy()

if assigned_tickets.empty:
    st.info("No tickets have been assigned to agents.")

else:
    agent_summary = (
        assigned_tickets.groupby("assigned_agent")
        .agg(
            assigned_tickets=(
                "ticket_id",
                "count",
            ),
            resolved_tickets=(
                "status",
                lambda values: values.isin(
                    COMPLETED_STATUSES
                ).sum(),
            ),
            sla_breaches=(
                "is_sla_breached",
                "sum",
            ),
            average_resolution_minutes=(
                "resolution_minutes",
                "mean",
            ),
        )
        .reset_index()
    )

    agent_summary["resolution_rate_percentage"] = (
        agent_summary["resolved_tickets"]
        / agent_summary["assigned_tickets"]
        * 100
    ).round(1)

    agent_summary[
        "average_resolution_time"
    ] = agent_summary[
        "average_resolution_minutes"
    ].apply(format_duration)

    agent_display = agent_summary[
        [
            "assigned_agent",
            "assigned_tickets",
            "resolved_tickets",
            "resolution_rate_percentage",
            "sla_breaches",
            "average_resolution_time",
        ]
    ].rename(
        columns={
            "assigned_agent": "Agent",
            "assigned_tickets": "Assigned",
            "resolved_tickets": "Completed",
            "resolution_rate_percentage": (
                "Resolution Rate %"
            ),
            "sla_breaches": "SLA Breaches",
            "average_resolution_time": (
                "Average Resolution Time"
            ),
        }
    )

    st.dataframe(
        agent_display,
        use_container_width=True,
        hide_index=True,
    )


# ---------------------------------------------------------
# High-priority unresolved tickets
# ---------------------------------------------------------

st.subheader("High-priority unresolved tickets")

high_priority_table = filtered[
    (
        filtered["priority"].isin(
            ["Critical", "High"]
        )
    )
    & (
        filtered["status"].isin(ACTIVE_STATUSES)
    )
][
    [
        "ticket_number",
        "subject",
        "customer_name",
        "category_name",
        "priority",
        "status",
        "assigned_agent",
        "created_at",
        "resolution_due_at",
        "is_sla_breached",
    ]
].copy()

if high_priority_table.empty:
    st.success(
        "No Critical or High priority tickets are unresolved."
    )

else:
    high_priority_table = high_priority_table.rename(
        columns={
            "ticket_number": "Ticket Number",
            "subject": "Subject",
            "customer_name": "Customer",
            "category_name": "Category",
            "priority": "Priority",
            "status": "Status",
            "assigned_agent": "Agent",
            "created_at": "Created At",
            "resolution_due_at": "Resolution Due",
            "is_sla_breached": "SLA Breached",
        }
    )

    st.dataframe(
        high_priority_table,
        use_container_width=True,
        hide_index=True,
    )


# ---------------------------------------------------------
# Most common complaints
# ---------------------------------------------------------

st.subheader("Most common customer complaints")

complaints = filtered[
    filtered["sentiment"] == "Negative"
][
    [
        "ticket_number",
        "subject",
        "category_name",
        "priority",
        "status",
        "assigned_agent",
    ]
].copy()

if complaints.empty:
    st.info(
        "No negative-sentiment tickets match the filters."
    )

else:
    complaints = complaints.rename(
        columns={
            "ticket_number": "Ticket Number",
            "subject": "Complaint",
            "category_name": "Category",
            "priority": "Priority",
            "status": "Status",
            "assigned_agent": "Agent",
        }
    )

    st.dataframe(
        complaints,
        use_container_width=True,
        hide_index=True,
    )


st.caption(
    "Dashboard data is retrieved from MySQL and can be "
    "refreshed from the sidebar."
)