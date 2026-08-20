import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError


# Read variables from the private .env file
load_dotenv()


def create_database_engine():
    """Create a secure SQLAlchemy connection engine for MySQL."""

    required_variables = [
        "DB_HOST",
        "DB_PORT",
        "DB_NAME",
        "DB_USER",
        "DB_PASSWORD",
    ]

    missing_variables = [
        variable
        for variable in required_variables
        if not os.getenv(variable)
    ]

    if missing_variables:
        missing = ", ".join(missing_variables)
        raise ValueError(f"Missing environment variables: {missing}")

    database_url = URL.create(
        drivername="mysql+pymysql",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME"),
    )

    return create_engine(
        database_url,
        pool_pre_ping=True,
        pool_recycle=3600,
        echo=False,
    )


engine = create_database_engine()


def test_connection():
    """Test MySQL and retrieve basic project information."""

    try:
        with engine.connect() as connection:
            database_name = connection.execute(
                text("SELECT DATABASE()")
            ).scalar()

            ticket_count = connection.execute(
                text("SELECT COUNT(*) FROM tickets")
            ).scalar()

            customer_count = connection.execute(
                text("SELECT COUNT(*) FROM customers")
            ).scalar()

        return {
            "success": True,
            "database": database_name,
            "ticket_count": ticket_count,
            "customer_count": customer_count,
        }

    except SQLAlchemyError as error:
        return {
            "success": False,
            "error": str(error),
        }


if __name__ == "__main__":
    result = test_connection()

    if result["success"]:
        print("Database connection successful!")
        print(f"Connected database: {result['database']}")
        print(f"Total tickets: {result['ticket_count']}")
        print(f"Total customers: {result['customer_count']}")
    else:
        print("Database connection failed.")
        print(result["error"])