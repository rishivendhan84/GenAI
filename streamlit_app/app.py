"""Streamlit prototype — stakeholder demo chatbot UI."""

import sys
import os
import asyncio
import uuid

import streamlit as st

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.chains.router_chain import route_and_execute, classify_intent
from src.memory.session import format_history_for_prompt
from src.utils.sanitize import sanitize_input
from src.utils.tokens import count_tokens

# --- Page Config ---
st.set_page_config(
    page_title="H&C AI Assistant",
    page_icon="💇",
    layout="centered",
    initial_sidebar_state="expanded",
)

# --- Custom CSS ---
st.markdown("""
<style>
    .stApp { background-color: #FFF8F0; }
    .stChatMessage { border-radius: 12px; }
    [data-testid="stSidebar"] { background-color: #1a1a1a; }
    [data-testid="stSidebar"] * { color: #C4A77D !important; }
    .main-header {
        background: linear-gradient(135deg, #000000, #1a1a1a);
        padding: 1.5rem;
        border-radius: 12px;
        margin-bottom: 1rem;
    }
    .main-header h1 { color: #C4A77D; margin: 0; }
    .main-header p { color: #FFF8F0; margin: 0.5rem 0 0 0; }
</style>
""", unsafe_allow_html=True)

# --- Header ---
st.markdown("""
<div class="main-header">
    <h1>💇 Hair & Compounds AI Assistant</h1>
    <p>Your expert guide for premium hair extensions</p>
</div>
""", unsafe_allow_html=True)

# --- Session State ---
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []
if "debug_info" not in st.session_state:
    st.session_state.debug_info = []

# --- Sidebar ---
with st.sidebar:
    st.header("Quick Actions")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔍 Find My Match", use_container_width=True):
            st.session_state.quick_action = "I need help finding the right hair extensions for my client"
        if st.button("📦 Track Order", use_container_width=True):
            st.session_state.quick_action = "I want to check on my order status"
        if st.button("🎨 Color Match", use_container_width=True):
            st.session_state.quick_action = "I need help with color matching"
    with col2:
        if st.button("↩️ Return Policy", use_container_width=True):
            st.session_state.quick_action = "What is your return policy?"
        if st.button("⭐ Pro-Access", use_container_width=True):
            st.session_state.quick_action = "How do I get Pro-Access wholesale pricing?"
        if st.button("✂️ Custom Order", use_container_width=True):
            st.session_state.quick_action = "I'm interested in custom orders"

    st.divider()
    st.header("Debug Panel")
    show_debug = st.checkbox("Show debug info", value=False)

    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.debug_info = []
        st.session_state.session_id = str(uuid.uuid4())
        st.rerun()

    st.caption(f"Session: {st.session_state.session_id[:8]}...")

# --- Display Chat History ---
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# --- Handle Quick Actions ---
quick_action = st.session_state.pop("quick_action", None)

# --- Chat Input ---
user_input = quick_action or st.chat_input("Ask me about H&C hair extensions...")

if user_input:
    # Display user message
    with st.chat_message("user"):
        st.markdown(user_input)
    st.session_state.messages.append({"role": "user", "content": user_input})

    # Sanitize and validate
    sanitized = sanitize_input(user_input)
    token_count = count_tokens(sanitized)

    if token_count > 1000:
        with st.chat_message("assistant"):
            st.warning("Your message is too long. Please keep it shorter.")
    elif not sanitized:
        with st.chat_message("assistant"):
            st.warning("I couldn't process that message. Could you rephrase?")
    else:
        # Get response
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    # Classify intent (for debug panel)
                    history = st.session_state.messages[:-1]  # Exclude current message
                    intent = asyncio.run(classify_intent(sanitized, history))

                    # Get full response
                    response = asyncio.run(route_and_execute(sanitized, history))

                    st.markdown(response)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": response}
                    )

                    # Debug info
                    st.session_state.debug_info.append({
                        "query": sanitized,
                        "intent": intent,
                        "tokens": token_count,
                    })

                except Exception as e:
                    error_msg = (
                        "I'm sorry, I encountered an issue. Please try again "
                        "or contact us at haircompounds.com/pages/contact-hc"
                    )
                    st.error(error_msg)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": error_msg}
                    )

# --- Debug Panel ---
if show_debug and st.session_state.debug_info:
    with st.sidebar:
        st.divider()
        st.subheader("Recent Queries")
        for i, info in enumerate(reversed(st.session_state.debug_info[-5:])):
            with st.expander(f"Query {len(st.session_state.debug_info) - i}"):
                st.text(f"Intent: {info['intent']}")
                st.text(f"Tokens: {info['tokens']}")
                st.text(f"Query: {info['query'][:80]}...")
