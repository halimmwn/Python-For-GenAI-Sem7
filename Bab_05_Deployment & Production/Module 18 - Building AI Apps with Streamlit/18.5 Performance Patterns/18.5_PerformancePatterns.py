# Correct use of @st.cache_resource and @st.cache_data
import json
import os
import time

import chromadb
import streamlit as st


# @st.cache_resource is for objects that are not serializable, such as
# API clients, database connections, and loaded models. The resource is
# created once per server process and shared across sessions.
@st.cache_resource
def get_vector_store(persist_dir: str = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chroma_db")):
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
        time.sleep(0.5)
        progress.progress(
            (i + 1) / len(texts),
            text=f"Indexed {i + 1}/{len(texts)}",
        )

    progress.empty()
    status.empty()
    st.success(f"Indexed {len(texts)} documents.")

st.title("18.5 Performance Patterns")

BENCHMARK_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "benchmark_results.json")
if not os.path.exists(BENCHMARK_PATH):
    with open(BENCHMARK_PATH, "w", encoding="utf-8") as file:
        json.dump(
            [
                {"model": "openai/gpt-4o-mini", "latency_ms": 820, "accuracy": 0.86},
                {"model": "openai/gpt-4o", "latency_ms": 1450, "accuracy": 0.91},
                {"model": "anthropic/claude-haiku-4.5", "latency_ms": 900, "accuracy": 0.89},
            ],
            file,
        )

st.subheader("@st.cache_resource")
start = time.perf_counter()
collection = get_vector_store()
st.write(f"Koleksi: `{collection.name}` | jumlah item: {collection.count()}")
st.caption(f"Waktu ambil koleksi: {(time.perf_counter() - start) * 1000:.2f} ms")

st.subheader("@st.cache_data")
start = time.perf_counter()
results = load_benchmark_results(BENCHMARK_PATH)
st.dataframe(results, width="stretch")
st.caption(f"Waktu baca benchmark: {(time.perf_counter() - start) * 1000:.2f} ms")

st.subheader("Progress indicator")
sample_texts = [
    "Python adalah bahasa pemrograman populer untuk AI.",
    "ChromaDB adalah vector database untuk menyimpan embedding.",
    "Streamlit mempermudah pembuatan aplikasi data.",
    "OpenRouter menyediakan akses ke banyak model LLM.",
    "Caching mempercepat rerun aplikasi Streamlit.",
]
sample_names = [f"doc_{i + 1}.txt" for i in range(len(sample_texts))]
if st.button("Index dokumen"):
    index_with_progress(sample_texts, sample_names)

if st.button("Bersihkan cache"):
    st.cache_data.clear()
    st.cache_resource.clear()
    st.info("Cache dibersihkan. Rerun berikutnya akan memuat ulang resource dan data.")
