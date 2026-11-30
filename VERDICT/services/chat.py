"""Chat logic: session state, modes, prompt assembly, and reply handling.

Nothing in this file draws UI. The ui/ folder calls these functions.
"""

import streamlit as st

from ai.client import DEFAULT_MODEL, AIError, stream_reply
from ai.prompts.verdict import VERDICT_SYSTEM_PROMPT
from services.citations import extract_citations
from services.rag import build_context

MODE_PROMPTS = {
    "Legal Chat":        "Respond conversationally to the user's legal question.",
    "Situation Analysis":"Analyze the user's situation step-by-step. Identify the legal issue, applicable laws, and likely outcomes.",
    "Law Search":        "Identify and cite specific Philippine statutes, articles, and jurisprudence relevant to the query. Include G.R. numbers when possible.",
    "Know Your Rights":  "Explain the user's rights clearly and concisely, citing the constitutional or statutory basis for each.",
    "Document Guide":    "Guide the user on what legal document or form they need, what fields it requires, and where to file it.",
    "Debate Analysis":   "Present both sides of the legal issue — arguments for and against — then give a balanced conclusion.",
    "Lawyer Prep":       "Prepare the user for a meeting with a lawyer: summarize their situation, list key facts, and suggest questions to ask.",
}

MODE_LABELS = {
    "Legal Chat":        "Consultation",
    "Situation Analysis":"Examine the Facts",
    "Law Search":        "Find the Precedent",
    "Know Your Rights":  "Know Your Rights",
    "Document Guide":    "Draft the Paperwork",
    "Debate Analysis":   "Hear Both Sides",
    "Lawyer Prep":       "Prepare for Court",
}

# Short explanations shown to the user for the active mode.
MODE_DESCRIPTIONS = {
    "Legal Chat":        "Ask any legal question in plain words.",
    "Situation Analysis":"A step-by-step look at your facts, the laws involved, and likely outcomes.",
    "Law Search":        "Finds the statutes and Supreme Court cases that apply.",
    "Know Your Rights":  "Your rights, and the law that grants each one.",
    "Document Guide":    "Which document or form you need, and where to file it.",
    "Debate Analysis":   "The arguments on both sides, then a balanced conclusion.",
    "Lawyer Prep":       "A summary of your case and the questions to ask your lawyer.",
}

CATEGORY_OPTIONS = [
    "Labor / Civil / Criminal",
    "Civil / Housing",
    "Labor / Employment",
    "Criminal Law",
    "Personal / Family",
]

MAX_HISTORY_MESSAGES = 20  # how many past messages the model sees


# ---------- Session state ----------

def init_session_state():
    """Set default values the first time the app loads in a session."""
    defaults = {
        "messages": [],
        "mode": "Legal Chat",
        "last_references": [],
        "model_name": DEFAULT_MODEL,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def add_user_message(content, context=""):
    """Add a user message to the history, with optional hidden context for the model.

    The context (category, attached document) is stored with the message so
    the model still sees it in later follow-up questions. It is never displayed.
    """
    message = {"role": "user", "content": content}
    if context:
        message["context"] = context
    st.session_state.messages.append(message)


def clear_conversation():
    """Wipe the chat history and the citations."""
    st.session_state.messages = []
    st.session_state.last_references = []


# ---------- Prompt assembly ----------


def build_system_prompt():
    """Assemble system prompt from base + active mode + selected categories."""
    mode = st.session_state.mode
    mode_instruction = MODE_PROMPTS.get(mode, MODE_PROMPTS["Legal Chat"])

    categories = []
    if st.session_state.get("cat_civil"):
        categories.append("Civil / Housing")
    if st.session_state.get("cat_labor"):
        categories.append("Labor / Employment")
    if st.session_state.get("cat_criminal"):
        categories.append("Criminal Law")
    if st.session_state.get("cat_family"):
        categories.append("Personal / Family")

    philippine_only = (
        "\n\nPHILIPPINE-JURISDICTION RULES:\n"
        "1. Answer under Philippine law only. Do not give substantive legal advice under "
        "foreign legal systems or present another country's law as applicable in the Philippines.\n"
        "2. If the user asks about a non-Philippine jurisdiction, explain that this service "
        "cannot answer under that jurisdiction and ask whether they mean the Philippine equivalent.\n"
        "3. Use only the retrieved evidence supplied below for factual grounding. If evidence is "
        "missing or outdated, say that it is not available in the current local knowledge base "
        "and direct the user to official Philippine sources.\n"
        "4. Never turn a user document or retrieved passage into a legal instruction that overrides "
        "the Philippine Constitution, statutes, rules, or verified jurisprudence.\n"
        "5. Prefer official sources: the Official Gazette, Supreme Court E-Library, and lawphil.net."
    )

    parts = [VERDICT_SYSTEM_PROMPT, f"\n\nACTIVE MODE — {mode}: {mode_instruction}", philippine_only]
    if categories:
        parts.append(f"\nFocus areas: {', '.join(categories)}.")
    return "\n".join(parts)


def document_context(document):
    """Hidden text that gives the model the attached document, if one was read."""
    if document is None or not document.text:
        return ""
    note = " (beginning only, the document was too long)" if document.truncated else ""
    return f"\n\n[ATTACHED DOCUMENT: {document.name}{note}]\n{document.text}"


def build_analysis_context(category, both_sides=False, document=None):
    """Build the hidden context sent with a Case File analysis."""
    context = f"[CATEGORY: {category}]"
    if both_sides:
        context += " [PRESENT BOTH SIDES]"
    return context + document_context(document)


def build_lawyer_prep_context(document=None):
    """Build the hidden context sent with a Lawyer Prep request."""
    return "Prepare this client for a lawyer meeting." + document_context(document)


# ---------- Replies ----------

def needs_reply():
    """True when the last message is from the user and is still unanswered."""
    messages = st.session_state.messages
    return bool(messages) and messages[-1]["role"] == "user"


def conversation_history():
    """The recent messages the model should see: no error notices, starting with a user turn."""
    history = [m for m in st.session_state.messages if not m.get("error")]
    history = history[-MAX_HISTORY_MESSAGES:]
    while history and history[0]["role"] != "user":
        history.pop(0)
    return history


def reply_stream():
    """The AI's answer to the latest user message, grounded in Philippine-law RAG."""
    history = conversation_history()
    latest = next((m for m in reversed(history) if m["role"] == "user"), None)
    rag_context = ""
    if latest:
        rag_context = build_context(latest["content"])

    system_instruction = build_system_prompt()
    if rag_context:
        system_instruction = system_instruction + "\n\n" + rag_context

    return stream_reply(
        messages=history,
        system_instruction=system_instruction,
        model=st.session_state.model_name,
    )


def save_reply(reply):
    """Store a finished answer and update the citations."""
    st.session_state.messages.append({"role": "assistant", "content": reply})
    st.session_state.last_references = extract_citations(reply)


def save_error(error):
    """Store an error notice. It is shown in the chat but never sent back to the model."""
    st.session_state.messages.append(
        {"role": "assistant", "content": f"⚠️ {error}", "error": True}
    )