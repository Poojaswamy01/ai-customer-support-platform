import streamlit as st

from src.database import test_connection


st.set_page_config(
    page_title="AI Customer Support Platform",
    page_icon="🎫",
    layout="wide",
    initial_sidebar_state="expanded",
)


st.title("🎫 AI-Powered Customer Support Platform")

st.markdown(
    """
    This platform uses AI-assisted analysis to classify support tickets,
    detect sentiment and urgency, calculate SLA deadlines, and generate
    suggested responses.
    """
)

connection_result = test_connection()

if connection_result["success"]:
    st.success("MySQL database connected successfully.")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Database",
        connection_result["database"],
    )

    col2.metric(
        "Total Tickets",
        connection_result["ticket_count"],
    )

    col3.metric(
        "Total Customers",
        connection_result["customer_count"],
    )

else:
    st.error("The application could not connect to MySQL.")
    st.code(connection_result["error"])


st.divider()

st.subheader("Platform capabilities")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown(
        """
        ### 🤖 AI Analysis

        - Automatic categorisation
        - Sentiment detection
        - Priority prediction
        - Urgency scoring
        """
    )

with col2:
    st.markdown(
        """
        ### ⏱️ SLA Management

        - Response deadlines
        - Resolution deadlines
        - SLA breach detection
        - Critical-ticket escalation
        """
    )

with col3:
    st.markdown(
        """
        ### 📊 Support Analytics

        - Ticket trends
        - Category distribution
        - Agent performance
        - Operational KPIs
        """
    )


st.divider()

st.info(
    "Use the sidebar to submit a ticket, review the agent queue, "
    "open the manager dashboard, or import and export data."
)