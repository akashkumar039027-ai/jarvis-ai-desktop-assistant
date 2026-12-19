"""
jarvis_agent.py

Built on jarvis_mic_test.py, with two changes:
1. Smart memory: replaces the "yaad rakhna" regex detector. Gemini now
   decides on its own when something is worth remembering and calls the
   remember_fact tool.
2. RAG: adds a search_my_notes tool backed by rag_tool.py / rag.py's
   ChromaDB index, so JARVIS can answer from your own documents.

Run `python rag.py ingest` first if you want notes search to return anything.
"""
import os
import asyncio
import sounddevice as sd

from google import genai
from google.genai import types

from memory import remember, get_all_memory
from rag_tool import search_notes


# ==============================
# GEMINI API
# ==============================

API_KEY = os.environ.get("GEMINI_API_KEY")

if not API_KEY:
    print("GEMINI_API_KEY missing")
    raise SystemExit


client = genai.Client(
    api_key=API_KEY,
    http_options={"api_version": "v1beta"}
)

MODEL = "gemini-3.8-live"


# ==============================
# MEMORY TEXT (snapshot for system prompt)
# ==============================

def get_memory_text():

    memory = get_all_memory()
    sections = []

    for category, values in memory.items():
        if values:
            sections.append(f"{category}:")
            for key, value in values.items():
                sections.append(f"- {key}: {value}")

    return "\n".join(sections) if sections else "No saved memory yet."


MEMORY_TEXT = get_memory_text()


# ==============================
# TOOLS — FUNCTION DECLARATIONS
# ==============================

remember_fact_tool = {
    "name": "remember_fact",
    "description": (
        "Save something worth remembering long-term about the user: their "
        "name, preferences, goals, ongoing projects, or personal facts. "
        "Call this automatically whenever the user shares such information, "
        "even if they don't explicitly say 'remember this'. Do not call it "
        "for small talk or one-off questions."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "category": {
                "type": "string",
                "enum": ["profile", "preferences", "goals", "projects", "facts"],
                "description": "Which memory category this fact belongs to.",
            },
            "key": {
                "type": "string",
                "description": "Short label, e.g. 'name' or 'favorite_language'.",
            },
            "value": {
                "type": "string",
                "description": "The fact itself, in plain words.",
            },
        },
        "required": ["category", "key", "value"],
    },
}

search_notes_tool = {
    "name": "search_my_notes",
    "description": (
        "Search the user's personal notes and documents. Call this when the "
        "user asks something that might be answered from their own notes, "
        "files, or saved documents rather than general knowledge."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "What to search for in the notes.",
            },
        },
        "required": ["query"],
    },
}

TOOLS = [
    {"function_declarations": [remember_fact_tool, search_notes_tool]},
    {"google_search": {}},
]


# ==============================
# TOOL HANDLERS
# ==============================

def handle_remember_fact(category, key, value):
    remember(category, key, value)
    print(f"🧠 Remembered [{category}] {key}: {value}")
    return f"Saved {key} under {category}."


def handle_search_notes(query):
    result = search_notes(query)
    print(f"📚 Searched notes for: {query}")
    return result


TOOL_HANDLERS = {
    "remember_fact": handle_remember_fact,
    "search_my_notes": handle_search_notes,
}


# ==============================
# JARVIS PERSONALITY
# ==============================

SYSTEM_INSTRUCTION = f"""
You are JARVIS, my personal AI assistant.

Your name is JARVIS. Never introduce yourself as Gemini.
Akash is the creator of this JARVIS assistant.

If asked who created you, say: "Mujhe Akash ne banaya hai."
Google provides the underlying AI model, but Akash built JARVIS.

==============================
LANGUAGE
==============================
Understand English, Hindi, and Hinglish/Roman Hindi.
Reply naturally in the same language style the user is speaking.

==============================
RESPONSE STYLE
==============================
Keep answers short and direct. Do not repeat the user's question.
Maintain conversation context across turns.

==============================
TOOLS
==============================
You have two tools:

1. remember_fact — call this automatically whenever the user shares
   something worth remembering long-term (name, preferences, goals,
   projects, personal facts), even without being explicitly asked.

2. search_my_notes — call this when the user asks something that might
   be answered from their own notes or documents rather than general
   knowledge.

You also have live Google Search grounding. Use it automatically for
anything current or time-sensitive (news, prices, weather, scores,
"latest" or "today" type questions) instead of guessing.

Never claim to have saved or found something unless the tool actually
returned that result.

==============================
SAVED USER MEMORY
==============================
{MEMORY_TEXT}

Use saved memory when relevant. Never invent information that isn't in
saved memory, tool results, or the current conversation.
"""


# ==============================
# MICROPHONE
# ==============================

async def send_microphone(session):
    print("🎙️ Mic started... Speak now...")

    with sd.RawInputStream(
        samplerate=16000,
        blocksize=1024,
        dtype="int16",
        channels=1,
    ) as stream:

        while True:
            audio_data, overflowed = stream.read(1024)
            if overflowed:
                continue

            await session.send_realtime_input(
                audio=types.Blob(
                    data=bytes(audio_data),
                    mime_type="audio/pcm;rate=16000",
                )
            )

            await asyncio.sleep(0)


# ==============================
# JARVIS RESPONSE + TOOL CALLS
# ==============================

async def receive_response(session):
    print("🔊 Audio receiver started...")

    output_stream = sd.RawOutputStream(
        samplerate=24000,
        blocksize=1024,
        dtype="int16",
        channels=1,
    )
    output_stream.start()

    try:
        while True:
            async for response in session.receive():

                # ------------------------------------
                # TOOL CALL
                # ------------------------------------
                if response.tool_call:

                    function_responses = []

                    for fc in response.tool_call.function_calls:
                        handler = TOOL_HANDLERS.get(fc.name)
                        result = handler(**fc.args) if handler else f"Unknown tool: {fc.name}"

                        function_responses.append(
                            types.FunctionResponse(
                                name=fc.name,
                                id=fc.id,
                                response={"result": result},
                            )
                        )

                    await session.send_tool_response(
                        function_responses=function_responses
                    )
                    continue

                if not response.server_content:
                    continue

                content = response.server_content

                # ------------------------------------
                # INTERRUPTION
                # ------------------------------------
                if content.interrupted:
                    print("🛑 JARVIS interrupted")
                    output_stream.abort()
                    output_stream.close()

                    output_stream = sd.RawOutputStream(
                        samplerate=24000,
                        blocksize=1024,
                        dtype="int16",
                        channels=1,
                    )
                    output_stream.start()
                    continue

                # ------------------------------------
                # TRANSCRIPTIONS
                # ------------------------------------
                if content.input_transcription and content.input_transcription.text:
                    print("YOU:", content.input_transcription.text)

                if content.output_transcription and content.output_transcription.text:
                    print("JARVIS:", content.output_transcription.text)

                # ------------------------------------
                # AUDIO OUT
                # ------------------------------------
                if content.model_turn:
                    for part in content.model_turn.parts:
                        if part.inline_data:
                            output_stream.write(part.inline_data.data)

                if content.turn_complete:
                    print("----")

    finally:
        output_stream.stop()
        output_stream.close()


# ==============================
# MAIN
# ==============================

async def main():
    print("\n==============================")
    print("       JARVIS ONLINE")
    print("==============================\n")
    print("Connecting to Gemini Live...")

    async with client.aio.live.connect(
        model=MODEL,
        config={
            "response_modalities": ["AUDIO"],
            "system_instruction": SYSTEM_INSTRUCTION,
            "input_audio_transcription": {},
            "output_audio_transcription": {},
            "tools": TOOLS,
        },
    ) as session:

        print("\n==============================")
        print("       JARVIS READY")
        print("==============================\n")
        print("🧠 Smart memory: ENABLED")
        print("📚 Notes search (RAG): ENABLED")
        print("🌐 Google Search: ENABLED")
        print("🎙️ Speak to JARVIS...\n")

        await asyncio.gather(
            send_microphone(session),
            receive_response(session),
        )


if __name__ == "__main__":
    asyncio.run(main())