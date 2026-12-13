
import streamlit as st
import pandas as pd
import plotly.express as px

# Database connectivity and schema inspection.
from apps.database.db import (
    get_database_engine,
    test_connection,
    get_database_schema,
    execute_read_query
)

# Gemini-powered natural language to SQL.
from apps.services.llm_service import generate_sql


st.set_page_config(
    page_title="InsightIQ",
    page_icon="📊",
    layout="wide"
)

# Initialize session state for preserving query data.
if "generated_response" not in st.session_state:
    st.session_state.generated_response = None

if "query_result" not in st.session_state:
    st.session_state.query_result = None

if "last_question" not in st.session_state:
    st.session_state.last_question = ""


#Is a Streamlit decorator.It tells Streamlit to cache the resource returned by this function.
# Streamlit can reuse the previously created engine instead of recreating it on every rerun.
@st.cache_resource
def initialize_database():

    database_engine = get_database_engine()

    return database_engine


st.title("InsightIQ")
st.subheader("AI-Powered Business Intelligence Copilot")

st.write(
    "Explore business data, generate insights "
    "and interact with your database using natural language."
)

st.divider()

st.header("Database Status")

try:

    database_engine = initialize_database()

    if test_connection(database_engine):

        st.success("MySQL database connected successfully!")

        schema = get_database_schema(database_engine)

        st.subheader("Available Database Tables")

        for table_name, columns in schema.items():

            with st.expander(table_name):

                st.dataframe(
                    columns,
                    use_container_width=True
                )

        st.info(
            f"Successfully detected {len(schema)} database tables."
        )

        # -----------------------------------------
        # Natural Language to SQL Interface
        # -----------------------------------------

        st.divider()

        st.header("Ask Your Business Data")

        # Collect a business question from the user.
        question = st.text_area(
            "Ask a question about your Olist database",
            placeholder=(
                "Example: Show the top 10 product "
                "categories by revenue."
            )
        )

        if st.button("Generate", type="primary"):

            if not question or not question.strip():

                st.warning("Please enter a question.")

            else:

                try:

                    # Step 1: Generate SQL and its explanation using Gemini.
                    with st.spinner("Gemini is generating response..."):

                        generated_response = generate_sql(
                            question=question,
                            schema=schema
                        )

                    # Extract the structured response from Gemini.
                    generated_sql = generated_response["sql"]
                    explanation = generated_response["explanation"]
                    metric_definition = generated_response["metric_definition"]
                    chart_type = generated_response["chart_type"]

                    # Step 2: Display the generated SQL.
                    st.subheader("Generated SQL")

                    st.code(
                        generated_sql,
                        language="sql"
                    )

                    # Display the explanation and metric definition.
                    st.subheader("Query Explanation")
                    st.write(explanation)

                    st.caption(
                        f"Metric definition: {metric_definition}"
                    )

                    # Step 3: Execute the SQL using the database service.
                    with st.spinner("Executing SQL against MySQL..."):

                        query_result = execute_read_query(
                            engine=database_engine,
                            query=generated_sql,
                            max_rows=1000,
                            timeout_ms=15000
                        )

                    # Save results only after SQL execution succeeds.
                    st.session_state.generated_response = generated_response
                    st.session_state.query_result = query_result
                    st.session_state.last_question = question.strip()

                    # Step 4: Display the query results.
                    st.subheader("Query Results")

                    records = query_result["records"]

                    if records:

                        st.dataframe(
                            records,
                            use_container_width=True
                        )

                        chart_data = pd.DataFrame(records)

                        # Debug: inspect the columns returned by MySQL.
                        st.write("Available result columns:", chart_data.columns.tolist())

                        st.success(
                            f"Retrieved {query_result['row_count']} rows."
                        )

                    else:

                        st.info("The query returned no records.")

                    # Step 5: Generate a revenue comparison chart.
                    if records and isinstance(chart_type, str) and chart_type.strip().lower() == "bar":

                        chart_data = pd.DataFrame(records)
                        chart_data.columns = chart_data.columns.str.strip()

                        # Accept common category aliases generated by Gemini.
                        category_aliases = [
                            "category_name",
                            "product_category",
                            "category"
                        ]

                        category_column = next(
                            (
                                column for column in category_aliases
                                if column in chart_data.columns
                            ),
                            None
                        )

                        revenue_column = "total_revenue"

                        if category_column and revenue_column in chart_data.columns:

                            st.subheader("Revenue by Product Category")

                            # Rename columns to a consistent internal format.
                            chart_data = chart_data.rename(
                                columns={category_column: "category"}
                            )

                            # Convert SQL Decimal values into numeric floats for chart calculations.
                            chart_data[revenue_column] = pd.to_numeric(
                                chart_data[revenue_column],
                                errors="coerce"
                            )

                            # Sort categories by revenue.
                            chart_data = chart_data.sort_values(
                                by=revenue_column,
                                ascending=True
                            )

                            # Convert revenue to millions for readability.
                            chart_data["revenue_millions"] = (
                                    chart_data[revenue_column] / 1_000_000
                            )

                            fig = px.bar(
                                chart_data,
                                x="revenue_millions",
                                y="category",
                                orientation="h",
                                text="revenue_millions",
                                labels={
                                    "revenue_millions": "Revenue (Millions)",
                                    "category": "Product Category"
                                }
                            )

                            # Start the revenue axis at zero.
                            fig.update_xaxes(
                                rangemode="tozero",
                                tickformat=".2f"
                            )

                            # Display revenue values at the end of each bar.
                            fig.update_traces(
                                texttemplate="%{x:.2f}M",
                                textposition="outside"
                            )

                            fig.update_layout(
                                height=500,
                                xaxis_range=[
                                    0,
                                    chart_data["revenue_millions"].max() * 1.20
                                ],
                                showlegend=False,
                                margin=dict(l=20, r=80, t=50, b=40)
                            )

                            st.plotly_chart(
                                fig,
                                use_container_width=True
                            )

                        else:

                            st.info(
                                "The query did not return a recognized category "
                                "column and total_revenue."
                            )




                    # Warn the user if the result limit was reached.
                    if query_result["truncated"]:

                        st.warning(
                            "Results were limited to 1,000 rows. "
                            "The displayed data may be incomplete."
                        )

                    # Display the chart recommendation for the next milestone.
                    st.caption(
                        f"Gemini's suggested chart type: {chart_type}"
                    )

                except ValueError as error:

                    # Handles invalid input and SQL validation errors.
                    st.warning(str(error))

                except Exception as error:

                    # General development-time error diagnostics.
                    st.error(
                        "Something went wrong while generating "
                        "or executing the query."
                    )

                    st.exception(error)

    else:

        st.error("Unable to connect to the MySQL database.")

except Exception as error:

    st.error(
        "Unable to initialize the database or retrieve its schema."
    )

    # Detailed diagnostics during development.
    st.exception(error)
