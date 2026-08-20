from datetime import datetime, timedelta

import pandas as pd
import streamlit as st
from sqlalchemy import text

from src.database import engine


st.set_page_config(
    page_title="Agent Queue",
    page_icon="🎧",
    layout="wide",
)


ACTIVE_STATUSES = [
    "Open",
    "Assigned",
    "In Progress",
    "Reopened",
]

ALL_STATUSES = [
    "Open",
    "Assigned",
    "In Progress",
    "Resolved",
    "Closed",
    "Reopened",
]

PRIORITIES = [
    "Critical",
    "High",
    "Medium",
    "Low",
]

PRIORITY_ORDER = {
    "Critical": 1,
    "High": 2,
    "Medium": 3,
    "Low": 4,
}

SLA_RESOLUTION_MINUTES = {
    "Critical": 240,
    "High": 480,
    "Medium": 1440,
    "Low": 2880,
}


@st.cache_data(ttl=30)
def load_tickets() -> pd.DataFrame:
    """Load the agent ticket queue from MySQL."""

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
            COALESCE(u.full_name, 'Unassigned') AS assigned_agent,
            t.created_at,
            t.first_response_at,
            t.resolution_due_at,
            t.resolved_at,
            t.is_sla_breached,
            t.ai_suggested_response
        FROM tickets AS t
        JOIN customers AS c
            ON t.customer_id = c.customer_id
        LEFT JOIN categories AS cat
            ON t.category_id = cat.category_id
        LEFT JOIN users AS u
            ON t.assigned_user_id = u.user_id
        ORDER BY
            FIELD(
                t.priority,
                'Critical',
                'High',
                'Medium',
                'Low'
            ),
            t.created_at ASC
        """
    )

    with engine.connect() as connection:
        return pd.read_sql(query, connection)


@st.cache_data(ttl=300)
def load_agents() -> pd.DataFrame:
    """Load active support agents."""

    query = text(
        """
        SELECT
            user_id,
            full_name,
            team_name
        FROM users
        WHERE role = 'Agent'
          AND is_active = TRUE
        ORDER BY full_name
        """
    )

    with engine.connect() as connection:
        return pd.read_sql(query, connection)


@st.cache_data(ttl=300)
def load_categories() -> pd.DataFrame:
    """Load active ticket categories."""

    query = text(
        """
        SELECT
            category_id,
            category_name
        FROM categories
        WHERE is_active = TRUE
        ORDER BY category_name
        """
    )

    with engine.connect() as connection:
        return pd.read_sql(query, connection)


def update_ticket(
    ticket_id: int,
    agent_id: int,
    new_category: str,
    new_priority: str,
    new_status: str,
    change_reason: str,
) -> None:
    """Update a ticket and save all changed values to history."""

    with engine.begin() as connection:
        current_ticket = connection.execute(
            text(
                """
                SELECT
                    t.category_id,
                    cat.category_name,
                    t.assigned_user_id,
                    t.priority,
                    t.status,
                    t.created_at
                FROM tickets AS t
                LEFT JOIN categories AS cat
                    ON t.category_id = cat.category_id
                WHERE t.ticket_id = :ticket_id
                FOR UPDATE
                """
            ),
            {"ticket_id": ticket_id},
        ).mappings().one()

        category_id = connection.execute(
            text(
                """
                SELECT category_id
                FROM categories
                WHERE category_name = :category_name
                  AND is_active = TRUE
                """
            ),
            {"category_name": new_category},
        ).scalar_one()

        sla_policy_id = connection.execute(
            text(
                """
                SELECT sla_policy_id
                FROM sla_policies
                WHERE priority = :priority
                """
            ),
            {"priority": new_priority},
        ).scalar_one()

        created_at = current_ticket["created_at"]

        new_resolution_due_at = created_at + timedelta(
            minutes=SLA_RESOLUTION_MINUTES[new_priority]
        )

        assigned_at = datetime.now()

        resolved_at = None
        closed_at = None

        if new_status == "Resolved":
            resolved_at = datetime.now()

        elif new_status == "Closed":
            closed_at = datetime.now()

        connection.execute(
            text(
                """
                UPDATE tickets
                SET
                    category_id = :category_id,
                    assigned_user_id = :agent_id,
                    sla_policy_id = :sla_policy_id,
                    priority = :priority,
                    status = :status,
                    assigned_at = COALESCE(
                        assigned_at,
                        :assigned_at
                    ),
                    first_response_at = COALESCE(
                        first_response_at,
                        :first_response_at
                    ),
                    resolution_due_at = :resolution_due_at,
                    resolved_at = CASE
                        WHEN :status = 'Resolved'
                            THEN COALESCE(
                                resolved_at,
                                :resolved_at
                            )
                        WHEN :status = 'Reopened'
                            THEN NULL
                        ELSE resolved_at
                    END,
                    closed_at = CASE
                        WHEN :status = 'Closed'
                            THEN COALESCE(
                                closed_at,
                                :closed_at
                            )
                        WHEN :status = 'Reopened'
                            THEN NULL
                        ELSE closed_at
                    END,
                    category_manually_corrected = CASE
                        WHEN category_id <> :category_id
                            THEN TRUE
                        ELSE category_manually_corrected
                    END,
                    priority_manually_corrected = CASE
                        WHEN priority <> :priority
                            THEN TRUE
                        ELSE priority_manually_corrected
                    END,
                    is_sla_breached = CASE
                        WHEN COALESCE(
                            :resolved_at,
                            NOW()
                        ) > :resolution_due_at
                            THEN TRUE
                        ELSE FALSE
                    END
                WHERE ticket_id = :ticket_id
                """
            ),
            {
                "ticket_id": ticket_id,
                "category_id": int(category_id),
                "agent_id": int(agent_id),
                "sla_policy_id": int(sla_policy_id),
                "priority": new_priority,
                "status": new_status,
                "assigned_at": assigned_at,
                "first_response_at": assigned_at,
                "resolution_due_at": new_resolution_due_at,
                "resolved_at": resolved_at,
                "closed_at": closed_at,
            },
        )

        changes = []

        if current_ticket["category_name"] != new_category:
            changes.append(
                (
                    "category",
                    current_ticket["category_name"],
                    new_category,
                )
            )

        if current_ticket["priority"] != new_priority:
            changes.append(
                (
                    "priority",
                    current_ticket["priority"],
                    new_priority,
                )
            )

        if current_ticket["status"] != new_status:
            changes.append(
                (
                    "status",
                    current_ticket["status"],
                    new_status,
                )
            )

        old_agent = current_ticket["assigned_user_id"]

        if old_agent != agent_id:
            changes.append(
                (
                    "assigned_user_id",
                    str(old_agent) if old_agent else "Unassigned",
                    str(agent_id),
                )
            )

        for field_name, old_value, new_value in changes:
            connection.execute(
                text(
                    """
                    INSERT INTO ticket_history (
                        ticket_id,
                        changed_by_user_id,
                        field_name,
                        old_value,
                        new_value,
                        change_reason
                    )
                    VALUES (
                        :ticket_id,
                        :changed_by_user_id,
                        :field_name,
                        :old_value,
                        :new_value,
                        :change_reason
                    )
                    """
                ),
                {
                    "ticket_id": ticket_id,
                    "changed_by_user_id": agent_id,
                    "field_name": field_name,
                    "old_value": old_value,
                    "new_value": new_value,
                    "change_reason": (
                        change_reason
                        or "Updated by support agent"
                    ),
                },
            )


st.title("🎧 Agent Ticket Queue")
if "update_success" in st.session_state:
    st.success(st.session_state.pop("update_success"))
st.write(
    "Review, assign and update customer-support tickets. "
    "Critical and high-priority tickets appear first."
)

try:
    tickets = load_tickets()
    agents = load_agents()
    categories = load_categories()

except Exception as error:
    st.error("Unable to load the ticket queue.")
    st.code(str(error))
    st.stop()


if tickets.empty:
    st.info("No support tickets are currently available.")
    st.stop()


# Queue KPIs
total_tickets = len(tickets)

open_tickets = tickets[
    tickets["status"].isin(ACTIVE_STATUSES)
].shape[0]

critical_open = tickets[
    (tickets["priority"] == "Critical")
    & (tickets["status"].isin(ACTIVE_STATUSES))
].shape[0]

unassigned = tickets[
    tickets["assigned_agent"] == "Unassigned"
].shape[0]


metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)

metric_col1.metric("Total Tickets", total_tickets)
metric_col2.metric("Active Tickets", open_tickets)
metric_col3.metric("Critical Active", critical_open)
metric_col4.metric("Unassigned", unassigned)


if critical_open > 0:
    st.error(
        f"{critical_open} critical ticket(s) require immediate attention."
    )


st.divider()
st.subheader("Queue filters")


filter_col1, filter_col2, filter_col3 = st.columns(3)

with filter_col1:
    selected_statuses = st.multiselect(
        "Status",
        options=ALL_STATUSES,
        default=ACTIVE_STATUSES,
    )

with filter_col2:
    selected_priorities = st.multiselect(
        "Priority",
        options=PRIORITIES,
        default=PRIORITIES,
    )

with filter_col3:
    search_text = st.text_input(
        "Search",
        placeholder="Ticket number, subject or customer",
    )


filtered_tickets = tickets.copy()

if selected_statuses:
    filtered_tickets = filtered_tickets[
        filtered_tickets["status"].isin(selected_statuses)
    ]
else:
    filtered_tickets = filtered_tickets.iloc[0:0]

if selected_priorities:
    filtered_tickets = filtered_tickets[
        filtered_tickets["priority"].isin(
            selected_priorities
        )
    ]
else:
    filtered_tickets = filtered_tickets.iloc[0:0]

if search_text.strip():
    search_value = search_text.strip().lower()

    filtered_tickets = filtered_tickets[
        filtered_tickets[
            [
                "ticket_number",
                "subject",
                "customer_name",
                "customer_email",
            ]
        ]
        .astype(str)
        .apply(
            lambda row: row.str.lower().str.contains(
                search_value,
                regex=False,
            ).any(),
            axis=1,
        )
    ]


display_columns = [
    "ticket_number",
    "subject",
    "customer_name",
    "category_name",
    "priority",
    "status",
    "sentiment",
    "assigned_agent",
    "created_at",
    "resolution_due_at",
    "is_sla_breached",
]


st.write(
    f"Showing **{len(filtered_tickets)}** ticket(s)"
)

st.dataframe(
    filtered_tickets[display_columns],
    use_container_width=True,
    hide_index=True,
)


st.divider()
st.subheader("Review and update a ticket")


if filtered_tickets.empty:
    st.info("No ticket matches the selected filters.")
    st.stop()


ticket_options = {
    (
        f"{row['ticket_number']} | "
        f"{row['priority']} | "
        f"{row['subject']}"
    ): int(row["ticket_id"])
    for _, row in filtered_tickets.iterrows()
}


selected_ticket_label = st.selectbox(
    "Select ticket",
    options=list(ticket_options.keys()),
)

selected_ticket_id = ticket_options[selected_ticket_label]

selected_ticket = tickets[
    tickets["ticket_id"] == selected_ticket_id
].iloc[0]


detail_col1, detail_col2 = st.columns(2)

with detail_col1:
    st.write(
        f"**Customer:** {selected_ticket['customer_name']}"
    )
    st.write(
        f"**Email:** {selected_ticket['customer_email']}"
    )
    st.write(
        f"**Category:** {selected_ticket['category_name']}"
    )
    st.write(
        f"**Source:** {selected_ticket['source']}"
    )

with detail_col2:
    st.write(
        f"**Priority:** {selected_ticket['priority']}"
    )
    st.write(
        f"**Status:** {selected_ticket['status']}"
    )
    st.write(
        f"**Sentiment:** {selected_ticket['sentiment']}"
    )
    st.write(
        "**Urgency:** "
        f"{float(selected_ticket['urgency_score']):.1f}/100"
    )


st.write("**Description**")
st.info(selected_ticket["description"])

st.write("**AI-suggested response**")
st.info(selected_ticket["ai_suggested_response"])


agent_names = agents["full_name"].tolist()

current_agent = selected_ticket["assigned_agent"]

if current_agent in agent_names:
    current_agent_index = agent_names.index(current_agent)
else:
    current_agent_index = 0


category_names = categories["category_name"].tolist()

current_category = selected_ticket["category_name"]

if current_category in category_names:
    current_category_index = category_names.index(
        current_category
    )
else:
    current_category_index = 0


current_priority_index = PRIORITIES.index(
    selected_ticket["priority"]
)

current_status_index = ALL_STATUSES.index(
    selected_ticket["status"]
)


with st.form("ticket_update_form"):
    update_col1, update_col2 = st.columns(2)

    with update_col1:
        selected_agent = st.selectbox(
            "Assign to agent",
            options=agent_names,
            index=current_agent_index,
        )

        selected_category = st.selectbox(
            "Category",
            options=category_names,
            index=current_category_index,
        )

    with update_col2:
        selected_priority = st.selectbox(
            "Priority",
            options=PRIORITIES,
            index=current_priority_index,
        )

        selected_status = st.selectbox(
            "Status",
            options=ALL_STATUSES,
            index=current_status_index,
        )

    change_reason = st.text_area(
        "Reason for change",
        placeholder=(
            "Example: Category corrected after reviewing "
            "the customer description."
        ),
    )

    update_submitted = st.form_submit_button(
        "Save Ticket Changes",
        type="primary",
        use_container_width=True,
    )


if update_submitted:
    selected_agent_id = int(
        agents.loc[
            agents["full_name"] == selected_agent,
            "user_id",
        ].iloc[0]
    )

    try:
        update_ticket(
            ticket_id=selected_ticket_id,
            agent_id=selected_agent_id,
            new_category=selected_category,
            new_priority=selected_priority,
            new_status=selected_status,
            change_reason=change_reason,
        )

        load_tickets.clear()
        load_agents.clear()
        load_categories.clear()

        st.session_state["update_success"] = (
            "Ticket updated successfully."
        )
        st.rerun()

    except Exception as error:
        st.error("The ticket could not be updated.")
        st.code(str(error))