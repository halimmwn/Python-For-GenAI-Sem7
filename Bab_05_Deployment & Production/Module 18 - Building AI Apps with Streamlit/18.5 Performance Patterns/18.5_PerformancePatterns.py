# Correct use of @st.cache_resource and @st.cache_data
import json

import chromadb
import streamlit as st


# @st.cache_resource is for objects that are not serializable, such as
# API clients, database connections, and loaded models. The resource is
# created once per server process and shared across sessions.
@st.cache_resource
def get_vector_store(persist_dir: str = "/tmp/chroma"):
    client = chromadb.PersistentClient(path=persist_dir)
    return client.get_or_create_collection(
        "docs",
        metadata={"hnsw:space": "cosine"},
    )


# @st.cache_data is for serializable data, such as DataFrames and dictionaries.
# Cached per unique set of arguments, per session.
@st.cache_data(ttl=3600)  # Expire after one hour.
def load_benchmark_results(filepath: str) -> list[dict]:
    with open(filepath, encoding="utf-8") as file:
        return json.load(file)


# Progress indicators for long operations.
def index_with_progress(texts: list[str], filenames: list[str]) -> None:
    progress = st.progress(0, text="Indexing documents...")
    status = st.empty()

    for i, (text, name) in enumerate(zip(texts, filenames)):
        status.caption(f"Processing {name}...")
        # ... indexing logic ...
        progress.progress(
            (i + 1) / len(texts),
            text=f"Indexed {i + 1}/{len(texts)}",
        )

    progress.empty()
    status.empty()
    st.success(f"Indexed {len(texts)} documents.")