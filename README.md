# AI-Powered Customer Support and Ticket Analytics Platform

An AI-enabled customer-support platform that automatically categorizes tickets, detects sentiment and urgency, calculates SLA deadlines, generates suggested responses, and provides operational analytics.

## Business Problem

Support teams manually classify large numbers of tickets, struggle to identify urgent complaints, and lack visibility into recurring customer issues and resolution performance.

## Key Features

- Ticket submission through a Streamlit form
- CSV ticket import and export
- Automatic ticket categorization
- Sentiment and urgency detection
- Priority classification: Low, Medium, High, or Critical
- AI-assisted response suggestions
- MySQL storage for customers, tickets, responses, and audit history
- Agent assignment and ticket-status updates
- Manual category and priority correction
- SLA deadline and breach tracking
- Manager analytics dashboard
- Power BI operational dashboard
- REST API support
- Audit trail for ticket changes

## Technology Stack

- Python
- Streamlit
- Pandas
- MySQL and MySQL Workbench
- Power BI
- FastAPI
- OpenAI API or rule-based NLP fallback
- Pytest
- Git and GitHub

## Project Structure

```text
ai-customer-support-platform/
├── app.py
├── api.py
├── requirements.txt
├── .env.example
├── database/
├── docs/
├── pages/
├── powerbi/
├── src/
└── tests/
## Application Pages

Submit Ticket
Agent Queue
Manager Dashboard
Data Import and Export

##Setup Instructions

1. Clone the repository
git clone https://github.com/Poojaswamy01/ai-customer-support-platform.git
cd ai-customer-support-platform

2. Create and activate the virtual environment
py -3.13 -m venv venv
.\venv\Scripts\Activate.ps1

3. Install dependencies
python -m pip install -r requirements.txt

4. Configure environment variables

Copy .env.example to .env and enter your MySQL connection details. Do not commit the .env file.

5. Run the Streamlit application
python -m streamlit run app.py

Open the displayed local address, normally:

http://localhost:8501

6. Run the tests
python -m pytest -v

##Dashboard KPIs

Total tickets
Active and completed tickets
SLA compliance percentage
Average first-response time
Average resolution time
Tickets by category
Tickets by priority
Sentiment distribution
High-priority unresolved tickets
Agent workload and performance
Most common customer complaints

##Business Analysis Deliverables

The docs directory contains:

Business Requirements Document
Functional Requirements Document
Stakeholder Analysis
As-Is and To-Be Process Flows
Product Scope and Objectives
Functional and Non-Functional Requirements
User Personas
User Stories and Acceptance Criteria
Use Cases
Data Dictionary
API Requirements
Requirements Traceability Matrix
UAT Scenarios and Test Cases
Risk, Dependency, and Assumption Log
Sprint Backlog
Product Demonstration Presentation
Testing evidence

##Current Test Result

All 12 automated tests pass successfully.

##Power BI Dashboard
The Power BI report includes six pages:

Executive Overview
Ticket Analytics
Service Analytics
SLA and Trends
Agent Performance
Ticket Details

The .pbix report is available inside the powerbi directory.

Author
Pooja 
