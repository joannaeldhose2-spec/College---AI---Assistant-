
import streamlit as st
import chromadb
from app.database.queries import add_chat, get_chat_history
from app.services.rag import retrieve_chunks, generate_answer
from scripts.ingest import add_pdf_to_database
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# PAGE CONFIGURATION
st.set_page_config(
    page_title="College AI Assistant",
    page_icon="🎓",
    layout="wide"
)


# CUSTOM CSS
st.html("""
<style>
    .block-container {
        max-width: 1100px;
        padding-top: 2rem;
        padding-bottom: 5rem;
    }

    [data-testid="stSidebar"] {
        border-right: 1px solid #E2DEF0;
    }

    [data-testid="stChatMessage"] {
        border: 1px solid #E2DEF0;
        border-radius: 16px;
        padding: 14px 18px;
        margin-bottom: 12px;
        background: #FFFFFF;
    }

    [data-testid="stChatInput"] {
        border-radius: 16px;
    }

    .stButton > button {
        border-radius: 12px;
        min-height: 42px;
        font-weight: 600;
    }

    [data-testid="stFileUploader"] {
        border-radius: 14px;
    }

    .hero-card {
        background: linear-gradient(135deg, #7965E8, #A18DEB);
        padding: 30px;
        border-radius: 20px;
        color: white;
        margin-bottom: 24px;
    }

    .hero-card h2 {
        color: white;
        margin-bottom: 8px;
    }

    .hero-card p {
        color: #F3F0FF;
        margin-bottom: 0;
    }

    .small-label {
        color: #7965E8;
        font-weight: 700;
        font-size: 13px;
        letter-spacing: 1px;
    }
</style>
""")


# SESSION STATE
if "messages" not in st.session_state:
    st.session_state.messages = []

    chat_history = get_chat_history()

    for chat in reversed(chat_history):
        st.session_state.messages.append({
            "role": "user",
            "content": chat["question"]
        })

        st.session_state.messages.append({
            "role": "assistant",
            "content": chat["answer"]
        })

if "pending_question" not in st.session_state:
    st.session_state.pending_question = None


# CHROMADB CONNECTION
database = chromadb.PersistentClient(path="database")

collection = database.get_or_create_collection(
    name="college_documents"
)


# SIDEBAR
with st.sidebar:

    st.title("🎓 College AI")
    st.caption("Your personal study assistant")

    st.divider()

    st.subheader("📚 Document Library")

    # PDF upload form
    with st.form("upload_form", clear_on_submit=True):

        uploaded_files = st.file_uploader(
            "Upload college PDFs",
            type=["pdf"],
            accept_multiple_files=True
        )

        submit_upload = st.form_submit_button(
            "＋ Add documents",
            use_container_width=True
        )

    # Process uploaded documents
    if submit_upload:

        if not uploaded_files:

            st.warning("Please select a PDF first.")

        else:

            for uploaded_file in uploaded_files:

                try:

                    with st.spinner(
                        f"Processing {uploaded_file.name}..."
                    ):

                        chunks_added = add_pdf_to_database(
                            uploaded_file.name,
                            uploaded_file.getvalue()
                        )

                    st.success(
                        f"{uploaded_file.name}: "
                        f"{chunks_added} chunks stored."
                    )

                except Exception as error:

                    st.error(
                        f"Could not process {uploaded_file.name}: "
                        f"{error}"
                    )

    # Refresh database information
    stored_data = collection.get(
        include=["metadatas"]
    )

    metadatas = stored_data.get("metadatas") or []

    document_names = sorted({
        metadata.get("source", "Unknown document")
        for metadata in metadatas
        if metadata
    })

    st.divider()

    st.subheader("📊 Your Library")

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Documents",
            len(document_names)
        )

    with col2:
        st.metric(
            "Chunks",
            collection.count()
        )

    st.caption("Uploaded documents")

    if document_names:

        for name in document_names:
            st.markdown(f"📄 {name}")

    else:

        st.info("No documents uploaded yet.")

    st.divider()

    # New chat
    if st.button(
        "＋ New Chat",
        use_container_width=True
    ):

        st.session_state.messages = []
        st.session_state.pending_question = None
        st.rerun()

    st.caption("Powered by Python, RAG and Groq")


# MAIN PAGE
st.markdown(
    '<p class="small-label">YOUR PERSONAL STUDY SPACE</p>',
    unsafe_allow_html=True
)

st.title("College AI Assistant")

st.markdown(
    "Your college notes, one conversation away."
)


# WELCOME SCREEN
if not st.session_state.messages:

    st.html("""
    <div class="hero-card">
        <h2>👋 Welcome to your study space!</h2>
        <p>
            Ask questions, understand difficult concepts
            and explore your college documents with AI.
        </p>
    </div>
    """)

    st.subheader("What would you like to do today?")

    st.caption(
        "Choose a suggestion or type your own question below."
    )

    col1, col2, col3 = st.columns(3)

    with col1:

        with st.container(border=True):

            st.markdown("📖 **Understand a concept**")

            st.caption(
                "Get a clear explanation from your notes."
            )

            if st.button(
                "Explain a concept",
                key="suggest_1",
                use_container_width=True
            ):

                st.session_state.pending_question = (
                    "Explain an important concept from my uploaded documents."
                )

                st.rerun()

    with col2:

        with st.container(border=True):

            st.markdown("📝 **Summarise topics**")

            st.caption(
                "Get a quick summary of your study material."
            )

            if st.button(
                "Summarise my notes",
                key="suggest_2",
                use_container_width=True
            ):

                st.session_state.pending_question = (
                    "Summarise the main topics in my uploaded documents."
                )

                st.rerun()

    with col3:

        with st.container(border=True):

            st.markdown("🔍 **Find information**")

            st.caption(
                "Search for definitions and key points."
            )

            if st.button(
                "Find a definition",
                key="suggest_3",
                use_container_width=True
            ):

                st.session_state.pending_question = (
                    "Give me an important definition from my uploaded notes."
                )

                st.rerun()


# DISPLAY CHAT MESSAGES

for message in st.session_state.messages:

    if message["role"] == "user":

        with st.chat_message("user", avatar="🧑‍🎓"):
            st.markdown(message["content"])

    elif message["role"] == "assistant":

        with st.chat_message("assistant", avatar="🎓"):
            st.markdown(message["content"])


# CHAT INPUT
question = st.chat_input(
    "Ask anything about your college documents..."
)


# HANDLE SUGGESTED QUESTIONS
if st.session_state.pending_question:

    question = st.session_state.pending_question

    st.session_state.pending_question = None


# PROCESS QUESTION
if question:

    # Save user message in session state
    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user", avatar="🧑‍🎓"):

        st.markdown(question)

    # Generate AI response
    with st.chat_message("assistant", avatar="🎓"):

        try:

            with st.spinner(
                "Searching your documents..."
            ):

                chunks = retrieve_chunks(question)

                if not chunks:

                    answer = (
                        "I couldn't find relevant information "
                        "in your uploaded documents."
                    )

                else:

                    answer = generate_answer(
                        question,
                        chunks
                    )

            st.markdown(answer)

            # Save question and answer in SQLite
            add_chat(question, answer)

            # Save assistant response in session state
            st.session_state.messages.append({
                "role": "assistant",
                "content": answer
            })

        except Exception as error:

            st.error(
                "Something went wrong while generating "
                "your answer. Please check your connection "
                "and API settings."
            )

            logger.exception("Error while generating AI response")





