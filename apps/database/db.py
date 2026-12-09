
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, URL, text, inspect

load_dotenv()


def get_database_engine():

    connection_url = URL.create(
        drivername="mysql+pymysql",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", 3306)),
        database=os.getenv("DB_NAME")
    )

    engine = create_engine(
        connection_url,
        pool_pre_ping=True
    )

    return engine


def test_connection(engine):

    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))

        return result.scalar() == 1


def get_database_schema(engine):

    inspector = inspect(engine)

    schema = {}

    for table_name in inspector.get_table_names():

        columns = inspector.get_columns(table_name)

        schema[table_name] = [
            {
                "column": column["name"],
                "type": str(column["type"]),
                "nullable": column["nullable"]
            }
            for column in columns
        ]

    return schema
