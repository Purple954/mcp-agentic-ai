"""Chat page: Natural language interface to the AI agent."""

import asyncio
import streamlit as st
from agent.orchestrator import AgentOrchestrator


def get_or_create_event_loop():
    """Get or create an event loop for async operations."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_closed():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop


@st.cache_resource
def get_agent():
    """Create and connect agent (cached across Streamlit reruns)."""
    agent = AgentOrchestrator()
    loop = get_or_create_event_loop()
    loop.run_until_complete(agent.connect())
    return agent, loop


def query_agent(user_input: str) -> str:
    """Send a query to the agent and return the response."""
    agent, loop = get_agent()
    return loop.run_until_complete(agent.process_query(user_input))


EXAMPLE_QUERIES = [
    "How many claims are currently open?",
    "Show me the top 5 highest risk claims",
    "Analyse claim CLM-0042 for fraud risk",
    "What are the most common incident types?",
    "Find all claims over £10,000",
    "Show the claims history for claimant CLT-0001",
    "Read the damage report for CLM-0010",
    "Compare CLM-0050 against portfolio benchmarks",
    "Which locations have the most claims?",
    "Predict the cost of a collision claim for a 2020 Ford worth £15,000",
]


def render():
    st.title("Chat with Claims Agent")
    st.caption("Ask questions about claims, fraud analysis, and portfolio insights")

    # Example queries
    with st.expander("Example queries", expanded=False):
        for i, q in enumerate(EXAMPLE_QUERIES):
            if st.button(q, key=f"example_{i}", use_container_width=True):
                st.session_state["pending_query"] = q

    # Chat history
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []

    # Display chat history
    for msg in st.session_state.chat_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Handle pending query from example buttons
    pending = st.session_state.pop("pending_query", None)

    # Chat input
    user_input = st.chat_input("Ask about claims, fraud analysis, costs...")

    # Use pending query if no direct input
    query = user_input or pending

    if query:
        # Display user message
        st.session_state.chat_messages.append({"role": "user", "content": query})
        with st.chat_message("user"):
            st.markdown(query)

        # Get agent response
        with st.chat_message("assistant"):
            with st.spinner("Analysing claims data..."):
                try:
                    response = query_agent(query)
                except Exception as e:
                    response = f"Error: {str(e)}\n\nMake sure your ANTHROPIC_API_KEY is set in the .env file."

            st.markdown(response)

        st.session_state.chat_messages.append({"role": "assistant", "content": response})

    # Clear chat button
    if st.session_state.chat_messages:
        if st.sidebar.button("Clear Chat"):
            st.session_state.chat_messages = []
            st.rerun()
