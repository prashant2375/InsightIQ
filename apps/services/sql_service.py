
import logging

import sqlglot
from sqlglot import exp


logger = logging.getLogger(__name__)


def validate_sql(query):
    """
    Parses and validates a generated SQL query using SQLGlot.

    Current rules:
    - Exactly one SQL statement.
    - MySQL dialect.
    - Top-level SELECT query only.
    - No data modification or schema modification statements.
    - No SELECT INTO operations.

    Returns:
        Normalized SQL query as a string.

    Raises:
        ValueError: If the query is invalid or unsafe.
    """

    # Validate input before parsing.
    if not isinstance(query, str) or not query.strip():
        raise ValueError("SQL query cannot be empty.")

    try:
        # Parse using MySQL syntax.
        statements = sqlglot.parse(query, read="mysql")

        # Reject empty input and multiple SQL statements.
        if len(statements) != 1 or statements[0] is None:
            raise ValueError(
                "Only one SQL statement is allowed."
            )

        parsed_query = statements[0]

        # For this MVP, accept a top-level SELECT only.
        # CTEs are supported when the final statement is SELECT.
        if not isinstance(parsed_query, exp.Select):
            raise ValueError(
                "Only SELECT queries are allowed. "
                "UNION and other query forms are not supported yet."
            )

        # Reject modification and schema-changing operations.
        forbidden_expressions = (
            exp.Insert,
            exp.Update,
            exp.Delete,
            exp.Drop,
            exp.Alter,
            exp.Create,
            exp.Command,
        )

        for expression in forbidden_expressions:
            if next(parsed_query.find_all(expression), None):
                raise ValueError(
                    "The query contains a prohibited SQL operation."
                )

        # SELECT INTO can write query results into files or tables.
        if next(parsed_query.find_all(exp.Into), None):
            raise ValueError(
                "SELECT INTO operations are not allowed."
            )

        # Convert the parsed query back into normalized MySQL SQL.
        validated_query = parsed_query.sql(dialect="mysql").strip()

        if not validated_query:
            raise ValueError("SQL validation produced an empty query.")

        # Ensure a consistent terminating semicolon.
        if not validated_query.endswith(";"):
            validated_query += ";"

        logger.info("SQL validation successful.")

        return validated_query

    except sqlglot.errors.ParseError as error:
        logger.warning("SQL parsing failed: %s", error)

        raise ValueError(
            "Invalid SQL syntax. Please regenerate the query."
        ) from error
