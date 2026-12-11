
from apps.database.db import (
    get_database_engine,
    execute_read_query
)


def main():
    engine = get_database_engine()

    try:
        # Test a simple SELECT query.
        result = execute_read_query(
            engine,
            "SELECT product_id, product_category_name FROM products LIMIT 5"
        )

        print("Simple SELECT:", result)

        # Test aggregation.
        result = execute_read_query(
            engine,
            """
            SELECT product_category_name, COUNT(*) AS product_count
            FROM products
            GROUP BY product_category_name
            ORDER BY product_count DESC
            LIMIT 5
            """
        )

        print("GROUP BY:", result)

        # Test JOIN.
        result = execute_read_query(
            engine,
            """
            SELECT p.product_id, oi.price
            FROM products p
            JOIN order_items oi
                ON p.product_id = oi.product_id
            LIMIT 5
            """
        )

        print("JOIN:", result)

        # Test invalid execution parameters.
        try:
            execute_read_query(
                engine,
                "SELECT * FROM products",
                max_rows=0
            )
        except ValueError as error:
            print("Invalid max_rows correctly rejected:", error)


        try:
            # Verify that the configured row limit is enforced.
            result = execute_read_query(
                engine,
                "SELECT product_id FROM products",
                max_rows=3
            )

            assert result["row_count"] == 3
            assert result["truncated"] is True

            print("Row limit test passed:", result)
        except Exception as error:
            print("Row limit test failed:", error)


    finally:
        # Release the database connection pool.
        engine.dispose()




if __name__ == "__main__":
    main()
