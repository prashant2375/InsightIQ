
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

                    generated_sql = generated_response["sql"]

                    # Step 2: Execute the generated SQL using MySQL.
                    with st.spinner("Executing SQL against MySQL..."):

                        query_result = execute_read_query(
                            engine=database_engine,
                            query=generated_sql,
                            max_rows=1000,
                            timeout_ms=15000
                        )

                    # Step 3: Save results only after successful execution.
                    st.session_state.generated_response = generated_response
                    st.session_state.query_result = query_result
                    st.session_state.last_question = question.strip()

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


        # -----------------------------------------
        # Display Previously Generated Results
        # -----------------------------------------

        if (
            st.session_state.generated_response is not None
            and st.session_state.query_result is not None
        ):

            generated_response = st.session_state.generated_response
            query_result = st.session_state.query_result

            # Step 1: Display the generated SQL.
            st.subheader("Generated SQL")

            st.code(
                generated_response["sql"],
                language="sql"
            )

            # Step 2: Display the explanation and metric definition.
            st.subheader("Query Explanation")
            st.write(generated_response["explanation"])

            st.caption(
                f"Metric definition: "
                f"{generated_response['metric_definition']}"
            )



            # Step 3: Display the query results.
            st.subheader("Query Results")

            records = query_result["records"]

            if records:

                st.dataframe(
                    records,
                    use_container_width=True
                )

                st.success(
                    f"Retrieved {query_result['row_count']} rows."
                )

            else:

                st.info("The query returned no records.")

            # Warn if the result limit was reached.
            if query_result["truncated"]:

                st.warning(
                    "Results were limited to 1,000 rows. "
                    "The displayed data may be incomplete."
                )

            # Display Gemini's suggested chart type.
            st.caption(
                f"Gemini's suggested chart type: "
                f"{generated_response['chart_type']}"
            )



            # Step 4: Prepare saved query results for visualization.
            if records:

                chart_data = pd.DataFrame(records)
                chart_data.columns = chart_data.columns.str.strip()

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

                    chart_data = chart_data.rename(
                        columns={category_column: "category"}
                    )

                    chart_data[revenue_column] = pd.to_numeric(
                        chart_data[revenue_column],
                        errors="coerce"
                    )

                    # Remove rows that cannot be visualized.
                    chart_data = chart_data.dropna(
                        subset=["category", revenue_column]
                    )

                    # Select visualization without calling Gemini or MySQL.
                    selected_chart = st.selectbox(
                        "Choose visualization",
                        options=["Bar chart", "Pie chart"],
                        key="chart_type_selector"
                    )

                    if selected_chart == "Bar chart":

                        st.subheader("Revenue by Product Category")

                        chart_data = chart_data.sort_values(
                            by=revenue_column,
                            ascending=True
                        )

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

                        fig.update_xaxes(
                            rangemode="tozero",
                            tickformat=".2f"
                        )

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

                    elif selected_chart == "Pie chart":

                        st.subheader("Revenue Share by Product Category")

                        fig = px.pie(
                            chart_data,
                            names="category",
                            values=revenue_column,
                            hole=0.35
                        )

                        fig.update_traces(
                            textinfo="percent+label",
                            hovertemplate=(
                                "%{label}<br>"
                                "Revenue: %{value:,.2f}<br>"
                                "Share: %{percent}"
                                "<extra></extra>"
                            )
                        )

                        fig.update_layout(
                            height=550,
                            margin=dict(l=20, r=20, t=50, b=40)
                        )

                        st.plotly_chart(
                            fig,
                            use_container_width=True
                        )

                    else:

                        st.info("No valid data available for visualization.")

                else:

                    st.info(
                        "The query did not return a recognized category "
                        "column and total_revenue."
                    )


    else:

        st.error("Unable to connect to the MySQL database.")

except Exception as error:

    st.error(
        "Unable to initialize the database or retrieve its schema."
    )

    # Detailed diagnostics during development.
    st.exception(error)
