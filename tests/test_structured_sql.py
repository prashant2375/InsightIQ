
from apps.database.db import (
    get_database_engine,
    get_database_schema
)

from apps.services.llm_service import generate_sql
from apps.services.sql_service import validate_sql

def main():
    try:
        engine = get_database_engine()
        schema = get_database_schema(engine)

        result = generate_sql(
            question="Show the top 10 product categories by revenue.",
            schema=schema
        )

        # Validate Gemini's generated SQL before allowing execution.
        validated_sql = validate_sql(result["sql"])

        print("\nSQL validation successful:")
        print(validated_sql)

        print("\nGenerated SQL:\n")
        print(result["sql"])

        print("\nExplanation:\n")
        print(result["explanation"])

        print("\nMetric definition:\n")
        print(result["metric_definition"])

        print("\nChart recommendation:\n")
        print(result["chart_type"])

        print("\nResponse type:", type(result))

    except Exception as error:
        print("Test failed:", error)


if __name__ == "__main__":
    main()
