
import os
import uuid

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# FastAPI backend URL
API_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000"
)

st.set_page_config(
    page_title="Tool Validation Agent",
    page_icon="🤖",
    layout="centered",
)

st.title("🤖 Tool Validation Agent")

st.caption(
    "LangGraph + FastAPI + Streamlit"
)

st.write(
    "Ask questions about products, inventory, "
    "pricing, and quantities."
)


# Initialize conversation state
if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())

if "messages" not in st.session_state:
    st.session_state.messages = []


# Sidebar
with st.sidebar:

    st.header("Conversation")

    st.caption(
        f"Thread ID: {st.session_state.thread_id}"
    )

    if st.button(
        "➕ New Conversation",
        use_container_width=True,
    ):

        st.session_state.thread_id = str(uuid.uuid4())
        st.session_state.messages = []

        st.rerun()

    st.divider()

    st.subheader("Example questions")

    examples = [
        "Show product P101",
        "Check inventory for P101",
        "Calculate price for 5 units of P101",
        "Update quantity to 3 for P101",
    ]

    for example in examples:
        st.write(f"• {example}")


# Display previous messages
for message in st.session_state.messages:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# Chat input
user_input = st.chat_input(
    "Ask something about a product..."
)


if user_input:

    # Display user message
    st.session_state.messages.append(
        {
            "role": "user",
            "content": user_input,
        }
    )

    with st.chat_message("user"):
        st.markdown(user_input)

    # Call FastAPI
    with st.chat_message("assistant"):

        with st.spinner("Agent is processing..."):

            try:

                payload = {
                    "message": user_input,
                    "thread_id": st.session_state.thread_id,
                }

                response = requests.post(
                    f"{API_URL}/chat",
                    json=payload,
                    timeout=120,
                )

                response.raise_for_status()

                result = response.json()

                answer = result["response"]

                # Keep the thread ID returned by backend.
                st.session_state.thread_id = result[
                    "thread_id"
                ]

                st.markdown(answer)

                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": answer,
                    }
                )

            except requests.exceptions.ConnectionError:

                error_message = (
                    "Cannot connect to FastAPI. "
                    "Please start the backend first."
                )

                st.error(error_message)

                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": error_message,
                    }
                )

            except requests.exceptions.Timeout:

                error_message = (
                    "The agent took too long to respond. "
                    "Please try again."
                )

                st.error(error_message)

                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": error_message,
                    }
                )

            except requests.exceptions.RequestException:

                error_message = (
                    "Something went wrong while communicating "
                    "with the backend."
                )

                st.error(error_message)

                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": error_message,
                    }
                )

            except Exception:

                error_message = (
                    "An unexpected frontend error occurred."
                )

                st.error(error_message)

                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": error_message,
                    }
                )
