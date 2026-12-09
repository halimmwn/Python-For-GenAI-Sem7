import os

import anthropic
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="AI Chat",
    page_icon="🤖",
    layout="centered",
)
st.title("AI Chat")


@st.cache_resource
def get_client() -> anthropic.Anthropic:
    return anthropic.Anthropic(
        api_key=os.environ.get("XKIRO_API_KEY"),
        base_url="https://api.xkiro.com",
    )


client = get_client()

if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.header("Settings")
    model = st.selectbox(
        "Model",
        [
            "qwen/qwen3.7-flash:free",
            "qwen/qwen3.7-plus:free",
            "qwen/qwen3.7-max:free",
        ],
    )
    max_tokens = st.number_input(
        "Max tokens",
        min_value=64,
        max_value=4096,
        value=1024,
        step=64,
    )
    system_prompt = st.text_area(
        "System prompt",
        value="You are a helpful and concise AI assistant.",
        height=100,
    )
    if st.button("Clear conversation"):
        st.session_state.messages = []
        st.rerun()

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if user_input := st.chat_input("Type a message..."):
    st.session_state.messages.append(
        {"role": "user", "content": user_input}
    )
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with client.messages.stream(
            model=model,
            max_tokens=max_tokens,
            system=system_prompt,
            messages=st.session_state.messages,
        ) as stream:
            response_text = st.write_stream(stream.text_stream)

    st.session_state.messages.append(
        {"role": "assistant", "content": response_text}
    )
