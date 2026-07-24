from pathlib import Path

import requests
import streamlit as st

# MUST be the very first Streamlit call
st.set_page_config(
    page_title="Universal Bureaucracy Agent",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded",
)

API_URL = "http://127.0.0.1:8000"

# ── Session state initialisation ──────────────────────────────────────────────
for key, default in [
    ("session_id", None),
    ("messages", []),
    ("last_procedure", ""),
    ("last_missing", []),
]:
    if key not in st.session_state:
        st.session_state[key] = default


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🏛️ Bureaucracy Agent")
    st.caption("AI-powered government procedure assistant")
    st.divider()

    st.subheader("⚙️ Settings")
    api_url = st.text_input("API URL", value=API_URL)

    st.divider()
    st.subheader("👤 Citizen Profile")
    user_id = st.text_input("User ID", value="demo-user")
    country = st.text_input("Country", placeholder="e.g. India")
    state_input = st.text_input("State / Province", placeholder="e.g. Tamil Nadu")
    age = st.number_input("Age", min_value=0, max_value=120, value=0, step=1)

    st.divider()
    st.subheader("📄 Generated PDFs")
    outputs_dir = Path(__file__).resolve().parents[1] / "outputs"
    pdfs = sorted(outputs_dir.glob("*.pdf"), key=lambda p: p.stat().st_mtime, reverse=True) if outputs_dir.exists() else []
    if pdfs:
        for pdf in pdfs[:8]:
            col1, col2 = st.columns([3, 1])
            col1.caption(pdf.name)
            with col2:
                st.download_button(
                    label="⬇",
                    data=pdf.read_bytes(),
                    file_name=pdf.name,
                    mime="application/pdf",
                    key=f"dl_{pdf.name}",
                )
    else:
        st.caption("No PDFs generated yet.")

    if st.session_state.last_procedure:
        st.divider()
        st.caption(f"🔍 Procedure: **{st.session_state.last_procedure.replace('_', ' ').title()}**")
    if st.session_state.last_missing:
        st.caption("⚠️ Missing: " + ", ".join(st.session_state.last_missing[:4]))


# ── Main tabs ─────────────────────────────────────────────────────────────────
chat_tab, upload_tab, eligibility_tab, history_tab, rag_tab = st.tabs(
    ["💬 Chat", "📁 Documents", "✅ Eligibility", "🕐 History", "📚 Local Knowledge"]
)


# ── Chat tab ──────────────────────────────────────────────────────────────────
with chat_tab:
    st.subheader("Chat with the Bureaucracy Agent")

    chat_container = st.container(height=480)
    with chat_container:
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    prompt = st.chat_input("What government procedure do you need help with?")
    if prompt:
        profile = {
            "country": country or None,
            "state": state_input or None,
            "age": int(age) if age else None,
        }
        st.session_state.messages.append({"role": "user", "content": prompt})

        with st.spinner("Agent is thinking…"):
            try:
                resp = requests.post(
                    f"{api_url}/chat",
                    json={
                        "message": prompt,
                        "session_id": st.session_state.session_id,
                        "user_id": user_id,
                        "profile": profile,
                    },
                    timeout=90,
                )
                resp.raise_for_status()
                payload = resp.json()
                st.session_state.session_id = payload["session_id"]
                st.session_state.last_procedure = payload.get("procedure", "")
                st.session_state.last_missing = payload.get("missing_information", [])
                answer = payload["message"]
            except requests.exceptions.ConnectionError:
                answer = "❌ Cannot connect to the API. Make sure FastAPI is running on " + api_url
            except Exception as exc:
                answer = f"❌ API error: {exc}"

        st.session_state.messages.append({"role": "assistant", "content": answer})
        st.rerun()

    if st.session_state.messages:
        if st.button("🗑️ Clear Chat", key="clear_chat"):
            st.session_state.messages = []
            st.session_state.session_id = None
            st.rerun()


# ── Documents tab ─────────────────────────────────────────────────────────────
with upload_tab:
    col_upload, col_pdf = st.columns(2)

    with col_upload:
        st.subheader("📤 Upload & Extract Text")
        uploaded_file = st.file_uploader(
            "Upload a PDF, image, or text file",
            type=["pdf", "png", "jpg", "jpeg", "bmp", "webp", "tiff", "txt", "md"],
        )
        if uploaded_file and st.button("Extract Text", key="extract_btn"):
            with st.spinner("Extracting text…"):
                try:
                    files = {"file": (uploaded_file.name, uploaded_file.getvalue())}
                    resp = requests.post(f"{api_url}/upload", files=files, timeout=120)
                    resp.raise_for_status()
                    payload = resp.json()
                    if payload.get("error"):
                        st.warning(f"⚠️ {payload['error']}")
                    if payload.get("extracted_text"):
                        st.text_area("Extracted Text", payload["extracted_text"], height=300)
                    st.success(f"✅ Saved as {payload['filename']}")
                except Exception as exc:
                    st.error(f"Upload failed: {exc}")

    with col_pdf:
        st.subheader("📝 Generate Custom PDF")
        pdf_title = st.text_input("PDF Title", value="Application Checklist")
        pdf_notes = st.text_area(
            "Content / Notes",
            value="List your required documents and next steps here.",
            height=150,
        )
        pdf_extra = st.text_input("Additional Info (optional)", value="")
        if st.button("Generate PDF", key="gen_pdf_btn"):
            with st.spinner("Generating PDF…"):
                try:
                    content: dict = {"notes": pdf_notes}
                    if pdf_extra:
                        content["additional_info"] = pdf_extra
                    resp = requests.post(
                        f"{api_url}/generate-pdf",
                        json={"title": pdf_title, "content": content},
                        timeout=60,
                    )
                    resp.raise_for_status()
                    payload = resp.json()
                    st.success(f"✅ Generated: {payload['filename']}")
                    pdf_path = Path(payload["path"])
                    if pdf_path.exists():
                        st.download_button(
                            label="⬇️ Download PDF",
                            data=pdf_path.read_bytes(),
                            file_name=pdf_path.name,
                            mime="application/pdf",
                        )
                except Exception as exc:
                    st.error(f"PDF generation failed: {exc}")


# ── Eligibility tab ───────────────────────────────────────────────────────────
with eligibility_tab:
    st.subheader("✅ Check Eligibility")
    st.caption("Run a quick eligibility check before starting your application.")

    PROCEDURES = [
        "passport", "driving_license", "pan", "aadhaar",
        "birth_certificate", "income_certificate", "community_certificate",
        "pension", "property_registration", "government_scheme",
    ]

    elig_col1, elig_col2 = st.columns(2)
    with elig_col1:
        elig_procedure = st.selectbox(
            "Procedure",
            options=PROCEDURES,
            format_func=lambda x: x.replace("_", " ").title(),
        )
        elig_country = st.text_input("Country", value=country or "India", key="elig_country")
        elig_age = st.number_input("Age", min_value=0, max_value=120, value=int(age) if age else 25, key="elig_age")

    with elig_col2:
        st.markdown("**Documents you already have** (one per line)")
        docs_text = st.text_area(
            "Documents",
            placeholder="identity proof\naddress proof\npassport photo",
            height=150,
            key="elig_docs",
        )

    if st.button("Check Eligibility", key="elig_btn", type="primary"):
        docs_list = [d.strip() for d in docs_text.splitlines() if d.strip()]
        with st.spinner("Checking eligibility…"):
            try:
                resp = requests.post(
                    f"{api_url}/eligibility",
                    json={
                        "procedure": elig_procedure,
                        "country": elig_country,
                        "age": int(elig_age),
                        "profile": {},
                        "documents": docs_list,
                    },
                    timeout=30,
                )
                resp.raise_for_status()
                result = resp.json()

                if result["eligible"]:
                    st.success("✅ You appear to be eligible for this procedure.")
                else:
                    st.warning("⚠️ You may not be eligible yet. See details below.")

                if result.get("missing_information"):
                    st.error("Missing information: " + ", ".join(result["missing_information"]))

                if result.get("missing_documents"):
                    st.subheader("📋 Missing Documents")
                    for doc in result["missing_documents"]:
                        st.markdown(f"- {doc}")

                if result.get("notes"):
                    st.subheader("ℹ️ Notes")
                    for note in result["notes"]:
                        st.info(note)

            except Exception as exc:
                st.error(f"Eligibility check failed: {exc}")


# ── History tab ───────────────────────────────────────────────────────────────
with history_tab:
    st.subheader("🕐 Conversation History")
    hist_user = st.text_input("User ID", value=user_id, key="hist_user")
    if st.button("Load History", key="hist_btn"):
        with st.spinner("Loading…"):
            try:
                resp = requests.get(f"{api_url}/history", params={"user_id": hist_user}, timeout=30)
                resp.raise_for_status()
                sessions = resp.json().get("sessions", [])
                if sessions:
                    st.dataframe(sessions, use_container_width=True)
                    st.caption(f"{len(sessions)} session(s) found.")
                else:
                    st.info("No conversation history found for this user.")
            except Exception as exc:
                st.error(f"History failed: {exc}")


# ── RAG tab ───────────────────────────────────────────────────────────────────
with rag_tab:
    st.subheader("📚 Ask Local Documents")
    st.caption(
        "Place PDF or text files in the `data/` folder. "
        "The agent will retrieve answers from those documents."
    )
    rag_question = st.text_input("Your question", placeholder="What documents are needed for a passport?")
    rag_top_k = st.slider("Number of chunks to retrieve", min_value=1, max_value=8, value=4)
    if st.button("Retrieve Answer", key="rag_btn", type="primary") and rag_question:
        with st.spinner("Searching local documents…"):
            try:
                resp = requests.post(
                    f"{api_url}/rag",
                    json={"question": rag_question, "top_k": rag_top_k},
                    timeout=120,
                )
                resp.raise_for_status()
                payload = resp.json()
                st.markdown("### Answer")
                st.write(payload["answer"])
                if payload.get("sources"):
                    st.caption("📎 Sources: " + ", ".join(payload["sources"]))
                if payload.get("error"):
                    st.warning(f"Note: {payload['error']}")
            except Exception as exc:
                st.error(f"RAG query failed: {exc}")
