import os
import logging
import sys

from dotenv import load_dotenv
from sqlalchemy import create_engine, URL, text, inspect
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

# Creates a logger associated with the current Python module.
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# returns a SQLAlchemy Engine.
def get_database_engine() -> Engine:
    """
    Creates a SQLAlchemy engine using environment variables.

    Required environment variables:
        DB_USER
        DB_PASSWORD
        DB_HOST
        DB_NAME
    """

    # Environment variables are generally returned as strings.
    required_variables = [
        "DB_USER",
        "DB_PASSWORD",
        "DB_HOST",
        "DB_NAME"
    ]

    # Check configuration before attempting a connection.
    # eg:missing_variables = ["DB_PASSWORD"]
    missing_variables = [
        variable for variable in required_variables
        if not os.getenv(variable)
    ]

    # - Missing configuration = application setup problem.
    # - Failed connection = database connectivity problem.
    if missing_variables:
        raise ValueError(
            f"Missing database configuration: {', '.join(missing_variables)}"
        )

    try:
        # read the port
        port = int(os.getenv("DB_PORT", "3306"))

        if not 1 <= port <= 65535:
            raise ValueError("DB_PORT must be between 1 and 65535.")

        # Construct the database URL

        # mysql: Database dialect.
        # pymysql: Python driver used to communicate with MySQL.
        connection_url = URL.create(
            drivername="mysql+pymysql",
            username=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            host=os.getenv("DB_HOST"),
            port=port,
            database=os.getenv("DB_NAME")
        )

        # Create the Engine
        engine = create_engine(
            connection_url,
            pool_pre_ping=True,
            pool_recycle=1800
        )

        # Logs the event and returns the Engine.
        logger.info("Database engine created successfully.")
        return engine

    # ValueError: For example, an invalid port such as "abc" passed to int().
    # TypeError: An operation receives an inappropriate data type.

    except SQLAlchemyError:
        logger.exception("Failed to create database engine.")
        raise
        # raise propagates the original exception to the caller, preserving the error information.

def test_connection(engine: Engine) -> bool:
    """Checks whether the database connection is working."""

    try:
        # Requests a connection from the Engine.
        # The connection is assigned to connection.
        # The with statement manages its lifecycle.
        with engine.connect() as connection:
            # Execute a test query
            result = connection.execute(text("SELECT 1"))
            return result.scalar() == 1


    except SQLAlchemyError:
        # Catch database-related errors during connection testing.
        logger.exception("Database connection test failed.")
        return False

# This function retrieves the database structure.
def get_database_schema(engine: Engine) -> dict[str, list[dict[str, object]]]:
    """Returns table and column metadata for the connected database."""
    try:
        # SQLAlchemy's Inspector is used to examine database metadata.
        inspector = inspect(engine)
        schema = {}

        # Retrieve table names
        for table_name in inspector.get_table_names():

            # Retrieve column metadata from currenttable
            columns = inspector.get_columns(table_name)

            schema[table_name] = [
                {
                    "column": column["name"],
                    "type": str(column["type"]),
                    "nullable": column["nullable"]
                }
                for column in columns
            ]

        logger.info(
            "Database schema retrieved. Tables found: %d",
            len(schema)
        )

        return schema

    except SQLAlchemyError:
        # Propagate inspection failures so callers do not mistake them for an empty schema.
        logger.exception("Failed to retrieve database schema.")
        raise



# 3. Consider including foreign keys later.
#  current schema contains:
# - Table names
# - Column names
# - Data types
# - Nullability
# For an AI SQL Copilot, you'll eventually benefit from retrieving:
# - Primary keys
# - Foreign keys
# - Relationships between tables
# These are important because an LLM needs to understand how tables connect when generating JOIN queries.
# Also, get_table_names() retrieves tables, not views. You can add view inspection later if needed.


def execute_read_query(
    engine: Engine,
    query: str,
    max_rows: int = 1000,
    timeout_ms: int = 5000
) -> dict[str, object]:
    """
    Executes a validated, read-only SQL query.

    Returns:
        A dictionary containing query records and truncation status.

    Raises:
        ValueError: If query or execution parameters are invalid.
        SQLAlchemyError: If database execution or cleanup fails.
    """

    # Validate execution parameters before accessing the database.
    if not isinstance(query, str) or not query.strip():
        raise ValueError("SQL query cannot be empty.")

    if not isinstance(max_rows, int) or isinstance(max_rows, bool) or max_rows < 1:
        raise ValueError("max_rows must be a positive integer.")

    if not isinstance(timeout_ms, int) or isinstance(timeout_ms, bool) or timeout_ms < 1:
        raise ValueError("timeout_ms must be a positive integer.")

    # Validate SQL again at the execution boundary.
    from apps.services.sql_service import validate_sql

    validated_query = validate_sql(query)

    try:
        # Open a database connection managed by SQLAlchemy.
        with engine.connect() as connection:

            # Retrieve the current session timeout.
            previous_timeout = connection.execute(
                text("SELECT @@SESSION.max_execution_time")
            ).scalar_one()

            try:
                # Apply the execution timeout to SELECT queries.
                connection.execute(
                    text("SET SESSION max_execution_time = :timeout"),
                    {"timeout": timeout_ms}
                )

                # Execute the validated SQL query.
                result = connection.execute(text(validated_query))

                # Fetch one additional row to detect truncation.
                rows = result.mappings().fetchmany(max_rows + 1)

                truncated = len(rows) > max_rows

                # Convert SQLAlchemy RowMapping objects into dictionaries.
                records = [
                    dict(row) for row in rows[:max_rows]
                ]

                logger.info(
                    "Read query completed. Rows: %d, truncated: %s",
                    len(records),
                    truncated
                )

                return {
                    "records": records,
                    "truncated": truncated,
                    "row_count": len(records)
                }

            finally:
                # Determine whether a query exception is already active.
                original_error_active = sys.exc_info()[0] is not None

                try:
                    # Restore the original timeout before releasing the connection.
                    connection.execute(
                        text("SET SESSION max_execution_time = :timeout"),
                        {"timeout": previous_timeout}
                    )

                except SQLAlchemyError:
                    logger.exception(
                        "Failed to restore session timeout. "
                        "Invalidating database connection."
                    )

                    # Prevent reuse of a connection with uncertain session state.
                    connection.invalidate()

                    # Preserve the original query error if one already exists.
                    if not original_error_active:
                        raise

    except SQLAlchemyError:
        logger.exception("Read-only SQL execution failed.")
        raise



