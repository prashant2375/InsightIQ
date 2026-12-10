import os
import random
import time
import json

from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import ServerError

import logging

# Configure logging so we can diagnose API failures.
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load API configuration from the project's .env file.
load_dotenv()


def get_gemini_client():

    """
    Creates a Gemini API client using the configured API key.
    Keeping client initialization in one function makes it
    easier to reuse and test throughout the application.
    """

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is missing. "
            "Please configure it in your .env file."
        )

    return genai.Client(api_key=api_key)


def generate_response(
    prompt,
    system_instruction=None,
    response_json_schema=None
):
    """
    Sends a prompt to Gemini.

    If response_json_schema is provided, Gemini is instructed
    by the API to return JSON conforming to that schema.
    """
    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    client = get_gemini_client()
    model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

    max_tries = 3

    for attempt in range(max_tries):
        try:
            # Build configuration once for this API request.
            config = types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.0,
                max_output_tokens=2048
            )

            # Enable structured JSON output only when a schema is supplied.
            if response_json_schema:
                config.response_mime_type = "application/json"
                config.response_json_schema = response_json_schema

            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=config
            )

            if not response.text:
                raise RuntimeError("Gemini returned an empty response.")

            return response.text.strip()

        except ServerError:
            # Retry temporary server-side failures.
            if attempt == max_tries - 1:
                raise

            wait_time = (2 ** attempt) + random.uniform(0, 1)

            logger.warning(
                "Gemini server error. Retrying in %.1f seconds.",
                wait_time
            )

            time.sleep(wait_time)


def generate_sql(question, schema):
    """
    Generates structured SQL output from a business question.

    Returns a Python dictionary containing:
    - sql
    - explanation
    - metric_definition
    - chart_type
    """

    if not question or not question.strip():
        raise ValueError("Business question cannot be empty.")

    if not schema:
        raise ValueError("Database schema is unavailable.")

    # Define the expected structure of Gemini's response.
    response_schema = {
        "type": "object",
        "properties": {
            "sql": {
                "type": "string",
                "description": "A complete MySQL 8.0 SELECT query."
            },
            "explanation": {
                "type": "string",
                "description": "A short explanation of what the query does."
            },
            "metric_definition": {
                "type": "string",
                "description": "Explain how the main business metric is calculated."
            },
            "chart_type": {
                "type": "string",
                "enum": ["bar", "line", "pie", "table", "none"],
                "description": "The most appropriate way to visualize the result."
            }
        },
        "required": [
            "sql",
            "explanation",
            "metric_definition",
            "chart_type"
        ]
    }

    schema_context = json.dumps(schema, indent=2, default=str)

    system_instruction = """
    You are an expert MySQL 8.0 data analyst.

    Convert business questions into accurate SQL queries.

    Rules:
    1. Generate SELECT queries only.
    2. Use only tables and columns present in the supplied schema.
    3. Never invent table names or column names.
    4. Use appropriate JOIN conditions.
    5. Use valid MySQL 8.0 syntax.
    6. Never generate INSERT, UPDATE, DELETE, DROP, ALTER or CREATE.
    7. Do not invent or estimate query results.
    8. Clearly explain the business metric being calculated.
    9. Return a complete query, including a semicolon.
    10. Follow the provided response schema.
    """

    prompt = f"""
    DATABASE SCHEMA:

    {schema_context}

    BUSINESS QUESTION:

    {question}

    Generate the SQL query and its accompanying explanation.
    """

    raw_response = generate_response(
        prompt=prompt,
        system_instruction=system_instruction,
        response_json_schema=response_schema
    )

    # Convert JSON text into a Python dictionary.
    try:
        result = json.loads(raw_response)
    except json.JSONDecodeError as error:
        raise ValueError(
            "Gemini returned invalid JSON."
        ) from error

    # # Check that all expected fields are present.
    # required_fields = {
    #     "sql",
    #     "explanation",
    #     "metric_definition",
    #     "chart_type"
    # }
    #
    # if not isinstance(result, dict):
    #     raise ValueError("Gemini response must be a JSON object.")
    #
    # if not required_fields.issubset(result.keys()):
    #     raise ValueError("Gemini response is missing required fields.")
    #
    # # Basic SQL checks. Full security validation comes next.
    # sql_query = result["sql"]
    #
    # if not isinstance(sql_query, str) or not sql_query.strip():
    #     raise ValueError("Gemini generated an empty SQL query.")
    #
    # if not sql_query.rstrip().endswith(";"):
    #     raise ValueError("Generated SQL appears incomplete.")
    #
    # if not sql_query.lstrip().upper().startswith("SELECT"):
    #     raise ValueError("Only SELECT queries are allowed.")
    #
    # return result


    # Validate the overall response structure.
    if not isinstance(result, dict):
        raise ValueError("Gemini response must be a JSON object.")

    required_fields = {
        "sql",
        "explanation",
        "metric_definition",
        "chart_type"
    }

    if not required_fields.issubset(result):
        missing = required_fields - result.keys()
        raise ValueError(
            f"Gemini response is missing fields: {missing}"
        )

    # Validate that every field has the expected data type.
    for field in required_fields:
        if not isinstance(result[field], str):
            raise ValueError(
                f"Invalid data type for field: {field}"
            )

        if not result[field].strip():
            raise ValueError(
                f"Gemini returned an empty value for: {field}"
            )

    # Restrict chart recommendations to supported chart types.
    allowed_charts = {"bar", "line", "pie", "table", "none"}

    if result["chart_type"] not in allowed_charts:
        raise ValueError("Gemini returned an unsupported chart type.")

    # Basic SQL sanity checks only.
    sql_query = result["sql"].strip()

    if not sql_query.endswith(";"):
        raise ValueError("Generated SQL appears incomplete.")

    if not sql_query.upper().startswith("SELECT"):
        raise ValueError("Only SELECT queries are allowed.")

    # Store the cleaned query back in the response.
    result["sql"] = sql_query

    return result


