
import streamlit as st

from db import (
    get_database_engine,
    test_connection,
    get_database_schema
)

# Must call before setting any streamlit page commands
st.set_page_config(
    page_title="InsightIQ",
    page_icon="📊",
    layout="wide"
)

#Is a Streamlit decorator.It tells Streamlit to cache the resource returned by this function.
# Streamlit can reuse the previously created engine instead of recreating it on every rerun.
@st.cache_resource
def initialize_database():

    engine = get_database_engine()

    return engine


st.title("InsightIQ")
st.subheader("AI-Powered Business Intelligence Copilot")

st.write(
    "Explore business data, generate insights "
    "and interact with your database using natural language."
)

st.divider()

st.header("Database Status")

try:

    engine = initialize_database()

    if test_connection(engine):

        st.success("MySQL database connected successfully!")

        schema = get_database_schema(engine)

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

except Exception as error:

    st.error("Database connection failed.")

    st.exception(error)
