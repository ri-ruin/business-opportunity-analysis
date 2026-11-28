import os

from notion_client import Client

# Works both locally (.env) and on Streamlit Cloud (Secrets)
try:
    import streamlit as st
    NOTION_TOKEN = st.secrets.get("NOTION_TOKEN") or os.getenv("NOTION_TOKEN")
    DATABASE_ID = st.secrets.get("NOTION_DATABASE_ID") or os.getenv("NOTION_DATABASE_ID")
except Exception:
    from dotenv import load_dotenv
    load_dotenv()
    NOTION_TOKEN = os.getenv("NOTION_TOKEN")
    DATABASE_ID = os.getenv("NOTION_DATABASE_ID")

def get_notion_client():
    if not NOTION_TOKEN:
        raise ValueError("NOTION_TOKEN is missing from .env")

    return Client(auth=NOTION_TOKEN)


def get_database():
    notion = get_notion_client()

    return notion.databases.retrieve(
        database_id=DATABASE_ID
    )


def get_data_source():
    notion = get_notion_client()
    database = get_database()

    data_sources = database.get("data_sources", [])

    if not data_sources:
        raise ValueError("No data sources found in this database.")

    data_source_id = data_sources[0]["id"]

    return notion.data_sources.retrieve(
        data_source_id=data_source_id
    )


def get_all_opportunities():
    notion = get_notion_client()
    data_source = get_data_source()

    results = []
    start_cursor = None

    while True:
        response = notion.data_sources.query(
            data_source_id=data_source["id"],
            start_cursor=start_cursor
        )

        results.extend(response["results"])

        if not response["has_more"]:
            break

        start_cursor = response["next_cursor"]

    return results

