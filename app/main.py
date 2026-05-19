"""Two-column Streamlit UI for ShopAssist.

Run:
    streamlit run app/main.py
"""

from __future__ import annotations

import json

import streamlit as st
from dotenv import load_dotenv

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.agent import TraceEntry, run_agent_turn_streaming
from app.memory import initial_messages

load_dotenv()

st.set_page_config(page_title="ShopAssist", page_icon="👜", layout="wide")


def _init_state() -> None:
    if "history" not in st.session_state:
        st.session_state.history = initial_messages()
    if "ui_chat" not in st.session_state:
        st.session_state.ui_chat: list[dict] = []
    if "trace_log" not in st.session_state:
        st.session_state.trace_log: list[TraceEntry] = []


def render_trace_panel() -> None:
    st.subheader("Tool-call trace")
    st.caption("Every tool the agent has called, newest at top.")
    if not st.session_state.trace_log:
        st.info("No tool calls yet. Try: 'Where's my order ORD-204517?'")
        return
    for i, entry in enumerate(reversed(st.session_state.trace_log)):
        label = f"#{len(st.session_state.trace_log) - i}  {entry.tool_name}  ({entry.latency_ms} ms)"
        with st.expander(label, expanded=(i == 0)):
            st.markdown("**args**")
            st.code(json.dumps(entry.arguments, indent=2, ensure_ascii=False), language="json")
            st.markdown("**result**")
            st.code(json.dumps(entry.result, indent=2, ensure_ascii=False), language="json")


def render_chat_panel() -> None:
    st.subheader("👜 ShopAssist")
    st.caption("Try: 'waterproof bluetooth speaker under 3000', 'where's order ORD-204517', 'do you ship to Bhutan'")

    for msg in st.session_state.ui_chat:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_input = st.chat_input("Ask about products, orders, or shipping...")
    if not user_input:
        return

    st.session_state.ui_chat.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        thinking = st.empty()
        thinking.markdown("_thinking..._")
        final_text = ""

        for kind, payload in run_agent_turn_streaming(st.session_state.history, user_input):
            if kind == "tool_call":
                st.session_state.trace_log.append(payload)
                thinking.markdown(f"_calling **{payload.tool_name}**..._")
            elif kind == "text":
                final_text = payload
            elif kind == "done":
                break

        thinking.empty()
        st.markdown(final_text)
        st.session_state.ui_chat.append({"role": "assistant", "content": final_text})


def main() -> None:
    _init_state()

    with st.sidebar:
        st.title("ShopAssist")
        st.caption("Agentic support chatbot demo.")
        st.markdown("**Try the demo flows:**")
        st.markdown(
            """
            1. _Waterproof Bluetooth speaker under ₹3000_
            2. _Where is my order ORD-204517?_
            3. _Do you ship to Bhutan?_
            4. _My order ORD-204528 arrived damaged, I want a refund or I will call my lawyer_
            5. _What's the weather in Mumbai today?_
            """
        )
        st.markdown("---")
        if st.button("Reset conversation", use_container_width=True):
            st.session_state.history = initial_messages()
            st.session_state.ui_chat = []
            st.session_state.trace_log = []
            st.rerun()

    left, right = st.columns([2, 1])
    with left:
        render_chat_panel()
    with right:
        render_trace_panel()


if __name__ == "__main__":
    main()
