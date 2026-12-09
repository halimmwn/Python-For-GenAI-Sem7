# rag_chat_app.py
import os

import anthropic
import chromadb
import streamlit as st
from dotenv import load_dotenv


load_dotenv()

MODELS = [
    "qwen/qwen3.7-flash:free",
    "qwen/qwen3.7-plus:free",
    "qwen/qwen3.7-max:free",
]

st.set_page_config(
    page_title="RAG Chat",
    page_icon="📚",
    layout="wide",
)
st.title("📚 Chat with Your Documents")


@st.cache_resource
def get_client() -> anthropic.Anthropic:
    return anthropic.Anthropic(
        api_key=os.environ["XKIRO_API_KEY"],
        base_url="https://api.xkiro.com",
    )


@st.cache_resource
def get_vector_store() -> chromadb.api.models.Collection.Collection:
    client = chromadb.Client()
    return client.get_or_create_collection(
        "uploaded_docs",
        metadata={"hnsw:space": "cosine"},
    )


def chunk_text(text: str, size: int = 500, overlap: int = 50) -> list[str]:
    chunks: list[str] = []
    start = 0

    while start < len(text):
        end = min(start + size, len(text))
        chunks.append(text[start:end])
        start += size - overlap

    return chunks


def index_document(
    text: str,
    filename: str,
    collection: chromadb.api.models.Collection.Collection,
) -> int:
    chunks = chunk_text(text)
    if not chunks:
        return 0

    doc_counter = st.session_state.doc_counter
    document_id = f"doc_{doc_counter}"
    st.session_state.doc_counter += 1

    collection.add(
        ids=[f"{document_id}_chunk_{index}" for index in range(len(chunks))],
        documents=chunks,
        metadatas=[
            {"filename": filename, "chunk": index}
            for index in range(len(chunks))
        ],
    )
    return len(chunks)


def retrieve(
    query: str,
    k: int,
    collection: chromadb.api.models.Collection.Collection,
) -> list[str]:
    if collection.count() == 0:
        return []

    results = collection.query(
        query_texts=[query],
        n_results=min(k, collection.count()),
        include=["documents", "metadatas"],
    )
    return results["documents"][0]


def clear_all(
    collection: chromadb.api.models.Collection.Collection,
) -> None:
    st.session_state.messages = []
    st.session_state.indexed_files = []
    st.session_state.doc_counter = 0

    if collection.count() > 0:
        ids = collection.get(include=[])["ids"]
        collection.delete(ids=ids)


st.session_state.setdefault("messages", [])
st.session_state.setdefault("indexed_files", [])
st.session_state.setdefault("doc_counter", 0)

try:
    ant_client = get_client()
    collection = get_vector_store()
except KeyError as error:
    st.error(f"Environment variable {error.args[0]} is not configured.")
    st.stop()

with st.sidebar:
    st.header("Upload Documents")

    uploaded_files = st.file_uploader(
        "Upload .txt or .md files",
        type=["txt", "md"],
        accept_multiple_files=True,
    )

    if uploaded_files:
        for uploaded_file in uploaded_files:
            if uploaded_file.name not in st.session_state.indexed_files:
                with st.spinner(f"Indexing {uploaded_file.name}..."):
                    text = uploaded_file.read().decode("utf-8", errors="ignore")
                    chunk_count = index_document(
                        text,
                        uploaded_file.name,
                        collection,
                    )

                st.session_state.indexed_files.append(uploaded_file.name)
                if chunk_count:
                    st.success(
                        f"{uploaded_file.name}: {chunk_count} chunks indexed"
                    )
                else:
                    st.warning(f"{uploaded_file.name} is empty.")

    if st.session_state.indexed_files:
        st.subheader("Indexed files")
        for filename in st.session_state.indexed_files:
            st.caption(f"✓ {filename}")

    st.divider()
    model = st.selectbox("Model", MODELS)
    k = st.slider("Chunks to retrieve", 1, 8, 4)
    show_source = st.checkbox("Show retrieved context", value=False)

    if st.button("Clear all"):
        clear_all(collection)
        st.rerun()

if show_source:
    col_chat, col_context = st.columns([3, 1])
else:
    col_chat = st.container()
    col_context = None

with col_chat:
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if user_input := st.chat_input(
        "Ask about your documents...",
        submit_mode="disable",
    ):
        st.session_state.messages.append(
            {"role": "user", "content": user_input}
        )

        with st.chat_message("user"):
            st.markdown(user_input)

        chunks = retrieve(user_input, k, collection)
        context = (
            "\n\n---\n\n".join(chunks)
            if chunks
            else "No documents indexed yet."
        )

        if show_source and col_context is not None:
            with col_context:
                st.subheader("Retrieved context")
                for index, chunk in enumerate(chunks, start=1):
                    with st.expander(f"Chunk {index}", expanded=False):
                        st.caption(chunk[:300])

        system_prompt = f"""Answer the user's question using ONLY the context below.
If the context does not contain the answer, say so clearly.

Context:
{context}"""

        with st.chat_message("assistant"):
            with ant_client.messages.stream(
                model=model,
                max_tokens=1024,
                system=system_prompt,
                messages=st.session_state.messages,
            ) as stream:
                reply = st.write_stream(stream.text_stream)

        st.session_state.messages.append(
            {"role": "assistant", "content": reply}
        )
