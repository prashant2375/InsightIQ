
import streamlit as st

# Database connectivity and schema inspection.
from apps.database.db import (
    get_database_engine,
    test_connection,
    get_database_schema
)

# Gemini-powered natural language to SQL.
from apps.services.llm_service import generate_sql


st.set_page_config(
    page_title="InsightIQ",
    page_icon="📊",
    layout="wide"
)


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

        if st.button("Generate SQL", type="primary"):

            if not question or not question.strip():

                st.warning("Please enter a question.")

            else:

                with st.spinner("Gemini is generating SQL..."):

                    try:

                        # Generate SQL using the database schema.
                        generated_sql = generate_sql(
                            question=question,
                            schema=schema
                        )

                        st.subheader("Generated SQL")

                        st.code(
                            generated_sql,
                            language="sql"
                        )

                    except ValueError as error:

                        st.warning(str(error))

                    except Exception as error:

                        st.error(
                            "Unable to generate SQL. "
                            "Please try again."
                        )

                        # Detailed error information for development.
                        st.exception(error)






except Exception as error:

    st.error(
        "Unable to initialize the database or retrieve its schema."
    )

    # Display detailed diagnostics during development.
    st.exception(error)
