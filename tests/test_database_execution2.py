from sqlalchemy.exc import SQLAlchemyError

from apps.database.db import (
    get_database_engine,
    execute_read_query
)


def main():
    engine = get_database_engine()

    try:
        print("Testing query timeout...")

        try:
            # result = execute_read_query(
            #     engine,
            #     "SELECT SLEEP(2) AS delay",
            #     timeout_ms=100
            # )

            result = execute_read_query(
                engine,
                """
                SELECT COUNT(*) AS total_combinations
                FROM orders AS o
                CROSS JOIN order_items AS oi
                """,
                timeout_ms=100
            )

            print("Query completed:", result)

        except SQLAlchemyError as error:
            print("Query interrupted or failed:", error)

        # Check whether the original session timeout was restored.
        with engine.connect() as connection:
            timeout = connection.exec_driver_sql(
                "SELECT @@SESSION.max_execution_time"
            ).scalar_one()

            print("Current session timeout:", timeout)

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()