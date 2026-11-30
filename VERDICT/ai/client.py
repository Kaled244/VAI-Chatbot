"""AI client: loads the API key and sends the conversation to the model."""

import os
from dotenv import load_dotenv
from openai import OpenAI, APIError, APIConnectionError, RateLimitError, AuthenticationError

load_dotenv()

# The model specified in your professor's Aiki Labs dashboard
DEFAULT_MODEL = "gpt-6-luna"

# We don't have fallback models for the class API, so we just use the one.
_client = None

class AIError(Exception):
    """Raised when the AI cannot answer. The message is safe to show to the user."""


def has_api_key():
    """True when AIKI_API_KEY is set in the environment or the .env file."""
    return bool(os.getenv("AIKI_API_KEY"))


def get_client():
    """Create the OpenAI client (pointed to Aiki Labs) once and reuse it."""
    global _client
    if _client is None:
        _client = OpenAI(
            api_key=os.getenv("AIKI_API_KEY"),
            base_url=os.getenv("AIKI_BASE_URL", "https://aiki-labs.up.railway.app/api/v1")
        )
    return _client


def build_messages(messages, system_instruction):
    """Convert our chat history into the format OpenAI expects."""
    openai_messages = []
    
    # Add the system prompt first
    if system_instruction:
        openai_messages.append({"role": "system", "content": system_instruction})

    for msg in messages:
        role = "assistant" if msg["role"] == "assistant" else "user"
        text = msg["content"]
        if msg.get("context"):
            text = f"{msg['context']}\n\n---\n\n{text}"
        
        openai_messages.append({"role": role, "content": text})
        
    return openai_messages


def friendly_error(error):
    """Turn a raw API error into a message the user can act on."""
    text = str(error)

    if isinstance(error, AuthenticationError):
        return "The API key was rejected. Check AIKI_API_KEY in the .env file."
    if isinstance(error, RateLimitError) or "429" in text:
        return "The daily or per-minute limit of the API key has been reached. Wait a minute and try again."
    if isinstance(error, APIConnectionError):
        return "Could not connect to the AI server. Check your internet connection."
    if "400" in text:
        return "The AI could not process that request. Try rephrasing or shortening it."
    if "500" in text or "503" in text:
        return "The AI servers are overwhelmed right now. Try again shortly."
        
    return "Something went wrong while contacting the AI. Check your connection and try again."


def stream_reply(messages, system_instruction, model=DEFAULT_MODEL):
    """Send the conversation to the AI and yield the reply piece by piece."""
    openai_messages = build_messages(messages, system_instruction)

    try:
        # We must REMOVE stream=True because the course API doesn't support it
        response = get_client().chat.completions.create(
            model=model,
            messages=openai_messages,
            max_tokens=800, 
            stream=False 
        )
        
        # Extract the full text response
        full_text = response.choices[0].message.content
        
        if not full_text:
            raise AIError("The AI returned an empty answer.")

        # "Fake" the stream by yielding word by word so the UI still animates nicely
        words = full_text.split(" ")
        for i, word in enumerate(words):
            # Add a space back to the end of the word, except for the last word
            if i < len(words) - 1:
                yield word + " "
            else:
                yield word

    except Exception as error:
        print(f"[AI error] {error}")  # full detail goes to the terminal
        raise AIError(friendly_error(error)) from error