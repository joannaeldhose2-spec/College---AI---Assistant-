import streamlit as st
import chromadb
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from app.database.queries import (
    create_tables,
    create_chat,
    get_chats,
    get_chat_messages,
    add_chat,
    clear_chat,
    get_documents,
    delete_chat,
    delete_empty_chats
)

from app.services.rag import (
    retrieve_chunks,
    generate_answer
)

from scripts.ingest import (
    add_pdf_to_database,
    delete_pdf_from_database
)


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="College AI Assistant",
    page_icon="🎓",
    layout="wide"
)


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

create_tables()


# ==========================================
# CUSTOM CSS
# ==========================================

st.html("""
<style>
    .block-container {
        max-width: 1100px;
        padding-top: 2rem;
        padding-bottom: 7rem;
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


# ==========================================
# CHROMADB CONNECTION
# ==========================================

database = chromadb.PersistentClient(path="database")

collection = database.get_or_create_collection(
    name="college_documents"
)


# ==========================================
# SESSION STATE
# ==========================================

if "active_chat_id" not in st.session_state:
    existing_chats = get_chats()

    if existing_chats:
        st.session_state.active_chat_id = existing_chats[0][0]
    else:
        st.session_state.active_chat_id = create_chat()

if "pending_question" not in st.session_state:
    st.session_state.pending_question = None

if "confirm_delete_file_id" not in st.session_state:
    st.session_state.confirm_delete_file_id = None

if "document_notice" not in st.session_state:
    st.session_state.document_notice = None

if "delete_chat_confirmation" not in st.session_state:
    st.session_state.delete_chat_confirmation = None


# ==========================================
# DOCUMENT NOTIFICATIONS
# ==========================================

if st.session_state.document_notice:
    st.toast(
        st.session_state.document_notice,
        icon="📄"
    )
    st.session_state.document_notice = None


# ==========================================
# SIDEBAR - CHAT HISTORY
# ==========================================

with st.sidebar:
    st.title("🎓 College AI")
    st.caption("Your personal study assistant")
    st.divider()
    st.subheader("💬 Chat History")
    st.caption("Your previous conversations")

    chats = get_chats()

    if chats:
        for chat in chats:
            chat_id = chat[0]
            title = chat[1]

            col1, col2 = st.columns([5, 1])

            # Select conversation
            with col1:
                if chat_id == st.session_state.active_chat_id:
                    button_label = "🟣 " + title
                else:
                    button_label = "💬 " + title

                if st.button(
                    button_label,
                    key=f"chat_{chat_id}",
                    use_container_width=True
                ):
                    st.session_state.active_chat_id = chat_id
                    st.session_state.pending_question = None
                    st.session_state.delete_chat_confirmation = None
                    st.rerun()

            # Delete conversation
            with col2:
                if st.button(
                    "🗑️",
                    key=f"delete_chat_{chat_id}",
                    help="Delete this conversation"
                ):
                    st.session_state.delete_chat_confirmation = chat_id
                    st.rerun()

            # Delete confirmation
            if st.session_state.delete_chat_confirmation == chat_id:
                st.warning(f"Delete '{title}' permanently?")

                confirm_col, cancel_col = st.columns(2)

                with confirm_col:
                    if st.button(
                        "Delete",
                        key=f"confirm_chat_{chat_id}",
                        type="primary",
                        use_container_width=True
                    ):
                        delete_chat(chat_id)

                        if st.session_state.active_chat_id == chat_id:
                            remaining_chats = get_chats()

                            if remaining_chats:
                                st.session_state.active_chat_id = remaining_chats[0][0]
                            else:
                                st.session_state.active_chat_id = create_chat()

                        st.session_state.delete_chat_confirmation = None
                        st.session_state.pending_question = None
                        st.rerun()

                with cancel_col:
                    if st.button(
                        "Cancel",
                        key=f"cancel_chat_{chat_id}",
                        use_container_width=True
                    ):
                        st.session_state.delete_chat_confirmation = None
                        st.rerun()
    else:
        st.caption("No previous conversations.")


# ==========================================
# MAIN PAGE HEADER
# ==========================================

st.markdown(
    '<p class="small-label">YOUR PERSONAL STUDY SPACE</p>',
    unsafe_allow_html=True
)

st.title("College AI Assistant")
st.markdown("Your college notes, one conversation away.")


# ==========================================
# TOP ACTIONS
# NEW CHAT - CLEAR CHAT - MORE OPTIONS
# ==========================================

col1, col2, col3, col4 = st.columns([5, 1.3, 1, 0.7])


# New Chat
with col2:
    if st.button(
        "＋ New Chat",
        type="primary",
        use_container_width=True
    ):
        current_messages = get_chat_messages(
            st.session_state.active_chat_id
        )

        if current_messages:
            st.session_state.active_chat_id = create_chat()

        st.session_state.pending_question = None
        st.session_state.delete_chat_confirmation = None
        st.rerun()


# Clear Chat
with col3:
    if st.button(
        "🗑️ Clear",
        use_container_width=True
    ):
        clear_chat(st.session_state.active_chat_id)
        st.session_state.pending_question = None
        st.rerun()


# ==========================================
# THREE-DOT MENU
# ==========================================

with col4:
    with st.popover("⋯"):
        st.subheader("⚙️ More Options")
        st.divider()

        # Document Library
        st.subheader("📚 Document Library")

        documents = get_documents()

        st.metric(
            "Total Documents",
            len(documents)
        )

        st.caption("Manage your uploaded PDF files.")

        if documents:
            for document in documents:
                file_name = document[1]
                file_id = document[2]

                st.markdown(f"📄 **{file_name}**")

                if st.button(
                    "🗑️ Delete",
                    key=f"delete_{file_id}",
                    use_container_width=True
                ):
                    st.session_state.confirm_delete_file_id = file_id
                    st.rerun()

                # Delete confirmation
                if st.session_state.confirm_delete_file_id == file_id:
                    st.warning(
                        f"Are you sure you want to delete {file_name}? "
                        "Its chunks will also be deleted."
                    )

                    confirm_col, cancel_col = st.columns(2)

                    with confirm_col:
                        if st.button(
                            "Confirm",
                            key=f"confirm_{file_id}",
                            type="primary",
                            use_container_width=True
                        ):
                            try:
                                with st.spinner("Deleting document..."):
                                    deleted_chunks = delete_pdf_from_database(file_id)

                                st.session_state.document_notice = (
                                    f"{file_name} deleted successfully. "
                                    f"{deleted_chunks} chunks removed."
                                )

                                st.session_state.confirm_delete_file_id = None
                                st.rerun()

                            except Exception as error:
                                st.error(f"Could not delete document: {error}")

                    with cancel_col:
                        if st.button(
                            "Cancel",
                            key=f"cancel_{file_id}",
                            use_container_width=True
                        ):
                            st.session_state.confirm_delete_file_id = None
                            st.rerun()

                st.divider()
        else:
            st.info("No documents uploaded yet.")

        # Advanced Details
        with st.expander("⚙️ Advanced Details", expanded=False):
            st.metric(
                "Total Chunks",
                collection.count()
            )
            st.caption("Total text chunks stored in ChromaDB.")

        st.divider()

        # Remove Empty Chats
        st.subheader("💬 Chat Management")

        if st.button(
            "🧹 Remove Empty Chats",
            use_container_width=True
        ):
            removed_ids = delete_empty_chats()

            if st.session_state.active_chat_id in removed_ids:
                remaining_chats = get_chats()

                if remaining_chats:
                    st.session_state.active_chat_id = remaining_chats[0][0]
                else:
                    st.session_state.active_chat_id = create_chat()

            st.session_state.pending_question = None
            st.session_state.delete_chat_confirmation = None
            st.rerun()


st.divider()


# ==========================================
# LOAD CURRENT CHAT MESSAGES
# ==========================================

active_chat_id = st.session_state.active_chat_id
chat_messages = get_chat_messages(active_chat_id)


# ==========================================
# WELCOME SCREEN
# ==========================================

if not chat_messages:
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
    st.caption("Choose a suggestion or type your own question below.")

    col1, col2, col3 = st.columns(3)

    # Suggestion 1
    with col1:
        with st.container(border=True):
            st.markdown("📖 **Understand a concept**")
            st.caption("Get a clear explanation from your notes.")

            if st.button(
                "Explain a concept",
                key="suggest_1",
                use_container_width=True
            ):
                st.session_state.pending_question = (
                    "Explain an important concept from my uploaded documents."
                )
                st.rerun()

    # Suggestion 2
    with col2:
        with st.container(border=True):
            st.markdown("📝 **Summarise topics**")
            st.caption("Get a quick summary of your study material.")

            if st.button(
                "Summarise my notes",
                key="suggest_2",
                use_container_width=True
            ):
                st.session_state.pending_question = (
                    "Summarise the main topics in my uploaded documents."
                )
                st.rerun()

    # Suggestion 3
    with col3:
        with st.container(border=True):
            st.markdown("🔍 **Find information**")
            st.caption("Search for definitions and key points.")

            if st.button(
                "Find a definition",
                key="suggest_3",
                use_container_width=True
            ):
                st.session_state.pending_question = (
                    "Give me an important definition from my uploaded notes."
                )
                st.rerun()


# ==========================================
# DISPLAY CHAT HISTORY
# ==========================================

for message in chat_messages:
    role = message[0]
    content = message[1]

    if role == "user":
        with st.chat_message("user", avatar="🧑‍🎓"):
            st.markdown(content)

    elif role == "assistant":
        with st.chat_message("assistant", avatar="🎓"):
            st.markdown(content)


# ==========================================
# CHAT INPUT WITH PDF ATTACHMENT
# ==========================================

chat_submission = st.chat_input(
    "Ask anything about your college documents...",
    accept_file="multiple",
    file_type=["pdf"]
)


# ==========================================
# GET QUESTION AND ATTACHED FILES
# ==========================================

question = None
uploaded_files = []

if chat_submission is not None:
    question = chat_submission.text
    uploaded_files = chat_submission.files


# ==========================================
# HANDLE SUGGESTED QUESTIONS
# ==========================================

if st.session_state.pending_question:
    question = st.session_state.pending_question
    st.session_state.pending_question = None


# ==========================================
# PROCESS UPLOADED DOCUMENTS
# ==========================================

if uploaded_files:
    for uploaded_file in uploaded_files:
        try:
            with st.spinner(f"Processing {uploaded_file.name}..."):
                chunks_added = add_pdf_to_database(
                    uploaded_file.name,
                    uploaded_file.getvalue()
                )

            st.toast(
                f"{uploaded_file.name} uploaded successfully! "
                f"{chunks_added} chunks stored.",
                icon="📄"
            )

        except Exception as error:
            st.error(
                f"Could not process {uploaded_file.name}: {error}"
            )

    # Refresh after uploading without a question
    if not question:
        st.rerun()


# ==========================================
# PROCESS QUESTION
# ==========================================

if question:
    # Display user question
    with st.chat_message("user", avatar="🧑‍🎓"):
        st.markdown(question)

    # Generate AI response
    with st.chat_message("assistant", avatar="🎓"):
        try:
            with st.spinner("Searching your documents..."):
                chunks = retrieve_chunks(question)

                if not chunks:
                    answer = (
                        "I couldn't find relevant information "
                        "in your uploaded documents."
                    )
                else:
                    answer = generate_answer(question, chunks)

            st.markdown(answer)

            # Save conversation
            add_chat(
                st.session_state.active_chat_id,
                question,
                answer
            )

        except Exception as error:
            st.error(
                "Something went wrong while generating "
                "your answer. Please check your connection "
                "and API settings."
            )
            logger.exception("Error while generating AI response")


