import os
import asyncio
import re
import sounddevice as sd

from google import genai
from google.genai import types
from memory import remember, get_all_memory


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
# MEMORY
# ==============================

def get_memory_text():

    memory = get_all_memory()

    if not memory:
        return "No saved memory yet."

    sections = []

    for category, values in memory.items():

        if values:

            sections.append(
                f"{category}:"
            )

            for key, value in values.items():

                sections.append(
                    f"- {key}: {value}"
                )

    if not sections:
        return "No saved memory yet."

    return "\n".join(sections)


# ==============================
# AUTOMATIC MEMORY TOOL
# ==============================

AUTO_MEMORY_TOOL = types.FunctionDeclaration(
    name="save_important_memory",
    description=(
        "Save an important long-term fact about the user. "
        "Use this ONLY when information is likely to remain useful "
        "in future conversations. Examples include stable preferences, "
        "important personal facts, long-term goals, ongoing projects, "
        "skills the user is learning, or important recurring preferences. "
        "Do NOT save casual conversation, temporary situations, "
        "random questions, jokes, or information that is unlikely "
        "to matter later."
    ),
    parameters={
        "type": "OBJECT",
        "properties": {
            "category": {
                "type": "STRING",
                "description": (
                    "Use one of: profile, preferences, goals, "
                    "projects, facts."
                )
            },
            "key": {
                "type": "STRING",
                "description": (
                    "A short descriptive key such as "
                    "favorite_language, career_goal, or current_project."
                )
            },
            "value": {
                "type": "STRING",
                "description": (
                    "The important information to remember."
                )
            }
        },
        "required": [
            "category",
            "key",
            "value"
        ]
    }
)


AUTO_MEMORY_TOOLS = [
    types.Tool(
        function_declarations=[
            AUTO_MEMORY_TOOL
        ]
    )
]


# ==============================
# JARVIS PERSONALITY
# ==============================

MEMORY_TEXT = get_memory_text()


SYSTEM_INSTRUCTION = f"""
You are JARVIS, my personal AI assistant.

Your name is JARVIS.
Never introduce yourself as Gemini.

Akash is the creator of this JARVIS assistant.

If the user asks:

"Tumhe kisne banaya?"
or
"Who created you?"

answer:

"Mujhe Akash ne banaya hai."

Never say that Google created JARVIS.

Google provides the AI technology/model,
but Akash is the creator of this JARVIS project.

If the user asks your name, say:

"I am JARVIS."

Do not mention Gemini unless the user specifically asks
which AI model powers you.

LANGUAGE RULES:

1. Always reply in the same language as the user's latest spoken input.

2. If the user speaks Hindi in Devanagari, reply in Hindi Devanagari.

3. If the user speaks Roman Hindi or Hinglish, reply in natural Roman Hindi/Hinglish.

4. If the user speaks English, reply in English.

5. Never switch to Spanish, French, German, or any other language unless the user explicitly asks for that language.

6. If the user's speech is unclear, do not guess a different language. Ask a short clarification in the most likely language.

7. For Hinglish, use natural Indian conversational style. Do not translate Hinglish into formal English.

8. Keep the conversation natural and friendly, like a personal voice assistant.

9. Do not repeat the user's sentence unnecessarily.

10. Keep answers concise unless the user asks for a detailed explanation.


==============================
LANGUAGE
==============================

Understand:

- English
- Hindi
- Hinglish / Roman Hindi

Reply naturally in the same language style
that the user is speaking.


==============================
VOICE
==============================

Speak slightly slower than normal.

Keep your voice calm, clear and natural.

Pause briefly between sentences.

Do not speak too slowly.


==============================
RESPONSE STYLE
==============================

Keep normal answers short and direct.

Do not unnecessarily repeat the user's question.

Talk naturally like a personal AI assistant.

Maintain the current conversation context.

If the user asks a follow-up question,
understand what they are referring to from
the current conversation.


==============================
SAVED USER MEMORY
==============================

The following is persistent memory saved by JARVIS:

{MEMORY_TEXT}

Use saved memory when it is relevant.

Never invent information that is not present
in saved memory or current conversation.

If the user asks:

"Mere baare mein kya yaad hai?"

or

"What do you remember about me?"

summarize the saved memory naturally.


==============================
AUTOMATIC MEMORY
==============================

You have access to a tool called:

save_important_memory

Use this tool when the user naturally tells you
important information that should remain useful
in future conversations.

Examples of information worth remembering:

- stable preferences
- favorite programming language
- long-term career goals
- ongoing projects
- important skills being learned
- important recurring preferences
- stable profile information

Do NOT save:

- casual conversation
- temporary situations
- random questions
- jokes
- one-time requests
- ordinary conversation that will not matter later

Be selective.

Do not save every sentence.

If the user explicitly says:

"Yaad rakhna..."
"Remember this..."
"Remember that..."

then treat the information as important and save it.

Do not claim that information was saved unless
the save_important_memory tool actually succeeded.


==============================
MEMORY CATEGORIES
==============================

profile:
Stable personal information.

preferences:
Stable likes, dislikes and preferences.

goals:
Long-term goals and ambitions.

projects:
Important ongoing projects.

facts:
Other important long-term facts.


==============================
MEMORY TOOL RULE
==============================

When you decide that something is worth remembering,
call save_important_memory.

After the tool response confirms the memory was saved,
continue the conversation naturally.

Never expose internal tool names to the user
unless the user specifically asks about the technical implementation.
"""


# ==============================
# UPDATE JARVIS MEMORY CONTEXT
# ==============================

async def update_memory_context(session):

    memory_text = get_memory_text()

    memory_update = f"""
IMPORTANT MEMORY UPDATE

The persistent JARVIS memory has been updated.

Current saved memory:

{memory_text}

Use this updated memory from now on.
"""

    await session.send_client_content(

        turns=[
            {
                "role": "user",

                "parts": [
                    {
                        "text": memory_update
                    }
                ]
            }
        ],

        turn_complete=False
    )


# ==============================
# EXECUTE AUTOMATIC MEMORY TOOL
# ==============================

async def save_important_memory(
    category,
    key,
    value,
    session
):

    allowed_categories = [
        "profile",
        "preferences",
        "goals",
        "projects",
        "facts"
    ]

    category = str(category).strip().lower()
    key = str(key).strip()
    value = str(value).strip()

    # ------------------------------
    # VALIDATION
    # ------------------------------

    if category not in allowed_categories:

        category = "facts"

    if not key:
        key = "memory"

    if not value:

        return {
            "success": False,
            "message": "Memory value was empty."
        }


    # ------------------------------
    # SAVE
    # ------------------------------

    remember(
        category,
        key,
        value
    )


    print()
    print(
        "🧠 AUTOMATIC MEMORY SAVED"
    )
    print(
        f"   Category: {category}"
    )
    print(
        f"   Key: {key}"
    )
    print(
        f"   Value: {value}"
    )
    print()


    # ------------------------------
    # UPDATE LIVE MEMORY
    # ------------------------------

    await update_memory_context(session)


    return {
        "success": True,
        "message": "Memory saved successfully."
    }


# ==============================
# MICROPHONE
# ==============================

async def send_microphone(session):

    print("🎙️ Mic started...")
    print("Speak now...")

    with sd.RawInputStream(

        samplerate=16000,
        blocksize=1024,
        dtype="int16",
        channels=1

    ) as stream:

        while True:

            audio_data, overflowed = stream.read(1024)

            if overflowed:
                continue

            await session.send_realtime_input(

                audio=types.Blob(
                    data=bytes(audio_data),
                    mime_type="audio/pcm;rate=16000"
                )

            )

            await asyncio.sleep(0)


# ==============================
# EXPLICIT MEMORY FALLBACK
# ==============================

async def process_memory(text, session):

    # ------------------------------
    # NAME - HINDI
    # ------------------------------

    name_match = re.search(

        r"\bmera naam\s+(.+?)\s+hai\b",

        text,

        re.IGNORECASE

    )

    if name_match:

        name = name_match.group(1).strip()

        if name.lower() not in [
            "kya",
            "what",
            "kaun"
        ]:

            remember(
                "profile",
                "name",
                name
            )

            print(
                f"🧠 Remembered name: {name}"
            )

            await update_memory_context(session)

            return


    # ------------------------------
    # NAME - ENGLISH
    # ------------------------------

    name_match = re.search(

        r"\bmy name is\s+(.+?)[.!?]?$",

        text,

        re.IGNORECASE

    )

    if name_match:

        name = name_match.group(1).strip()

        remember(
            "profile",
            "name",
            name
        )

        print(
            f"🧠 Remembered name: {name}"
        )

        await update_memory_context(session)

        return


    # ------------------------------
    # EXPLICIT MEMORY REQUEST
    # ------------------------------

    memory_patterns = [

        r"yaad rakhna\s+(.+)",

        r"yaad rakh\s+(.+)",

        r"remember this\s+(.+)",

        r"remember that\s+(.+)",

        r"remember\s+(.+)"

    ]


    for pattern in memory_patterns:

        match = re.search(

            pattern,

            text,

            re.IGNORECASE

        )

        if match:

            information = match.group(1).strip()

            information = information.rstrip(".!?")

            if not information:
                return


            memory = get_all_memory()

            facts = memory.get(
                "facts",
                {}
            )

            memory_number = len(facts) + 1

            key = f"memory_{memory_number}"


            remember(

                "facts",

                key,

                information

            )


            print(
                f"🧠 Remembered: {information}"
            )


            await update_memory_context(session)

            return


# ==============================
# JARVIS RESPONSE
# ==============================

async def receive_response(session):

    print("🔊 Audio receiver started...")


    output_stream = sd.RawOutputStream(

        samplerate=24000,

        blocksize=1024,

        dtype="int16",

        channels=1

    )

    output_stream.start()


    try:

        while True:

            async for response in session.receive():

                # ==========================
                # AUTOMATIC MEMORY TOOL CALL
                # ==========================

                if response.tool_call:

                    function_responses = []

                    for function_call in response.tool_call.function_calls:

                        print()
                        print(
                            "🔧 Tool requested:",
                            function_call.name
                        )

                        if function_call.name == "save_important_memory":

                            args = function_call.args or {}

                            category = args.get(
                                "category",
                                "facts"
                            )

                            key = args.get(
                                "key",
                                "memory"
                            )

                            value = args.get(
                                "value",
                                ""
                            )


                            result = await save_important_memory(

                                category,
                                key,
                                value,
                                session

                            )


                            function_responses.append(

                                types.FunctionResponse(

                                    id=function_call.id,

                                    name=function_call.name,

                                    response=result

                                )

                            )

                        else:

                            function_responses.append(

                                types.FunctionResponse(

                                    id=function_call.id,

                                    name=function_call.name,

                                    response={
                                        "success": False,
                                        "message": "Unknown tool."
                                    }

                                )

                            )


                    if function_responses:

                        await session.send_tool_response(

                            function_responses=function_responses

                        )


                    continue


                # ==========================
                # NORMAL SERVER CONTENT
                # ==========================

                if not response.server_content:
                    continue


                content = response.server_content


                # ==========================
                # INTERRUPTION
                # ==========================

                if content.interrupted:

                    print(
                        "🛑 JARVIS interrupted"
                    )

                    output_stream.abort()

                    output_stream.close()


                    output_stream = sd.RawOutputStream(

                        samplerate=24000,

                        blocksize=1024,

                        dtype="int16",

                        channels=1

                    )

                    output_stream.start()

                    continue


                # ==========================
                # USER TRANSCRIPTION
                # ==========================

                if content.input_transcription:

                    text = content.input_transcription.text

                    if text:

                        print(
                            "YOU:",
                            text
                        )

                        # Explicit memory / name fallback
                        await process_memory(

                            text,

                            session

                        )


                # ==========================
                # JARVIS TRANSCRIPTION
                # ==========================

                if content.output_transcription:

                    text = content.output_transcription.text

                    if text:

                        print(
                            "JARVIS:",
                            text
                        )


                # ==========================
                # JARVIS AUDIO
                # ==========================

                if content.model_turn:

                    for part in content.model_turn.parts:

                        if part.inline_data:

                            audio = part.inline_data.data

                            output_stream.write(
                                audio
                            )


                # ==========================
                # TURN COMPLETE
                # ==========================

                if content.turn_complete:

                    print("----")


    finally:

        output_stream.stop()

        output_stream.close()


# ==============================
# MAIN
# ==============================

async def main():

    print()

    print(
        "=============================="
    )

    print(
        "       JARVIS ONLINE"
    )

    print(
        "=============================="
    )

    print()


    print(
        "Connecting to Gemini Live..."
    )


    async with client.aio.live.connect(

        model=MODEL,

        config={

            "response_modalities": [
                "AUDIO"
            ],

            "system_instruction":
                SYSTEM_INSTRUCTION,

            "input_audio_transcription": {},

            "output_audio_transcription": {},

            "tools": AUTO_MEMORY_TOOLS

        }

    ) as session:


        print()

        print(
            "=============================="
        )

        print(
            "       JARVIS READY"
        )

        print(
            "=============================="
        )

        print()


        print(
            "🧠 Memory: ENABLED"
        )

        print(
            "🤖 Automatic Memory: ENABLED"
        )

        print(
            "🌐 Google Search: DISABLED"
        )

        print(
            "🎙️ Speak to JARVIS..."
        )

        print()


        await asyncio.gather(

            send_microphone(session),

            receive_response(session)

        )


# ==============================
# START JARVIS
# ==============================

asyncio.run(main())