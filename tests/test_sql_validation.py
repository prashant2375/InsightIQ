
from apps.services.sql_service import validate_sql


def main():
    test_cases = [
        {
            "name": "Valid SELECT",
            "query": "SELECT * FROM products",
            "should_pass": True
        },
        {
            "name": "Valid JOIN",
            "query": """
                SELECT p.product_id, oi.price
                FROM products p
                JOIN order_items oi
                    ON p.product_id = oi.product_id
            """,
            "should_pass": True
        },
        {
            "name": "Valid CTE",
            "query": """
                WITH category_revenue AS (
                    SELECT product_id, SUM(price) AS revenue
                    FROM order_items
                    GROUP BY product_id
                )
                SELECT * FROM category_revenue
            """,
            "should_pass": True
        },
        {
            "name": "DELETE operation",
            "query": "DELETE FROM products",
            "should_pass": False
        },
        {
            "name": "DROP operation",
            "query": "DROP TABLE products",
            "should_pass": False
        },
        {
            "name": "Multiple statements",
            "query": "SELECT * FROM products; DELETE FROM products;",
            "should_pass": False
        },
        {
            "name": "Invalid syntax",
            "query": "SELECT FROM WHERE",
            "should_pass": False
        },
        {
            "name": "UNION query (not supported yet)",
            "query": "SELECT product_id FROM products UNION SELECT product_id FROM order_items",
            "should_pass": False
        },
        {
            "name": "SELECT INTO variable",
            "query": "SELECT customer_id INTO @customer_id FROM customers",
            "should_pass": False
        },
        {
            "name": "SELECT INTO OUTFILE",
            "query": "SELECT customer_id FROM customers INTO OUTFILE '/tmp/customers.csv'",
            "should_pass": False
        }
    ]

    passed = 0

    for test in test_cases:
        try:
            validated_query = validate_sql(test["query"])

            if test["should_pass"]:
                print(f"PASS: {test['name']}")
                print("Normalized SQL:", validated_query)
                passed += 1
            else:
                print(f"FAIL: {test['name']} was incorrectly accepted.")

        except ValueError as error:
            if not test["should_pass"]:
                print(f"PASS: {test['name']} correctly rejected.")
                print("Reason:", error)
                passed += 1
            else:
                print(f"FAIL: {test['name']} was rejected.")
                print("Reason:", error)

        print("-" * 50)

    print(f"\nTests passed: {passed}/{len(test_cases)}")





if __name__ == "__main__":
    main()
