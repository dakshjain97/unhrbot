import streamlit as st

from app.auth import send_otp, verify_otp
from app.chat_engine import ask
from app.clients import get_hrms_config

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="unHR Bot",
    page_icon="💼",
    layout="centered",
)

# ── Session state defaults ────────────────────────────────────────────────────
def _init_state():
    defaults = {
        "authenticated": False,
        "email": None,
        "client_id": None,
        "client_name": None,
        "otp_sent": False,
        "messages": [],          # {role: user|assistant, content: str} — for display
        "conversation_history": [],  # full message exchange including tool calls — for LLM
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val

_init_state()


# ── Helpers ───────────────────────────────────────────────────────────────────
def _logout():
    for key in ["authenticated", "email", "client_id", "client_name", "otp_sent", "messages", "conversation_history"]:
        del st.session_state[key]
    st.rerun()


# ── Login page ────────────────────────────────────────────────────────────────
def render_login():
    st.title("💼 unHR Bot")
    st.caption("Sign in with your company email to get started.")
    st.divider()

    with st.form("email_form", clear_on_submit=False):
        email = st.text_input(
            "Company email",
            placeholder="you@yourcompany.com",
            value=st.session_state.email or "",
        )
        send_btn = st.form_submit_button("Send OTP", use_container_width=True)

    if send_btn and email:
        with st.spinner("Sending OTP..."):
            result = send_otp(email)
        if result["success"]:
            st.session_state.email = email
            st.session_state.otp_sent = True
            st.success(f"OTP sent to **{email}**. Check your inbox.")
        else:
            st.error(result["error"])

    if st.session_state.otp_sent:
        st.divider()
        with st.form("otp_form", clear_on_submit=True):
            otp_input = st.text_input(
                "Enter OTP",
                placeholder="6-digit code",
                max_chars=6,
            )
            verify_btn = st.form_submit_button("Verify & Login", use_container_width=True, type="primary")

        if verify_btn and otp_input:
            result = verify_otp(st.session_state.email, otp_input)
            if result["success"]:
                st.session_state.authenticated = True
                st.session_state.client_id = result["client_id"]
                st.session_state.client_name = result["client_name"]
                st.rerun()
            else:
                st.error(result["error"])

        if st.button("Resend OTP", use_container_width=True):
            st.session_state.otp_sent = False
            st.rerun()


# ── Chat page ─────────────────────────────────────────────────────────────────
def render_chat():
    # Header
    col1, col2 = st.columns([5, 1])
    with col1:
        st.title("💼 unHR Bot")
        st.caption(f"Logged in as **{st.session_state.email}** · {st.session_state.client_name}")
    with col2:
        st.write("")
        st.write("")
        if st.button("Logout", use_container_width=True):
            _logout()

    st.divider()

    # Render chat history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant" and msg.get("sources"):
                with st.expander("Sources", expanded=False):
                    for src in msg["sources"]:
                        st.caption(f"📄 {src}")

    # Chat input
    query = st.chat_input("Ask an HR question...")
    if query:
        # Show user message immediately
        st.session_state.messages.append({"role": "user", "content": query})
        with st.chat_message("user"):
            st.markdown(query)

        # Get answer
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                result = ask(
                    query=query,
                    client_id=st.session_state.client_id,
                    client_name=st.session_state.client_name,
                    conversation_history=st.session_state.conversation_history,
                    employee_email=st.session_state.email,
                    hrms_config=get_hrms_config(st.session_state.client_id),
                )
            st.markdown(result["answer"])
            if result["sources"]:
                with st.expander("Sources", expanded=False):
                    for src in result["sources"]:
                        st.caption(f"📄 {src}")

        # Store assistant response with sources for display
        st.session_state.messages.append({
            "role": "assistant",
            "content": result["answer"],
            "sources": result["sources"],
        })
        # Store full message exchange (incl. tool calls) for LLM history
        st.session_state.conversation_history = result["history"]


# ── Router ────────────────────────────────────────────────────────────────────
if st.session_state.authenticated:
    render_chat()
else:
    render_login()
