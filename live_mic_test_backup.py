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


MEMORY_TEXT = get_memory_text()


# ==============================
# JARVIS PERSONALITY
# ==============================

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
in the saved memory or current conversation.

If the user asks:

"Mere baare mein kya yaad hai?"

or

"What do you remember about me?"

summarize the saved memory naturally.


==============================
MEMORY
==============================

The user can explicitly ask JARVIS to remember something.

Examples:

"Yaad rakhna ki mujhe Python pasand hai."

"Remember that my favourite subject is Python."

"Isko yaad rakhna."

When the user explicitly asks you to remember something,
the JARVIS memory system will save it.

Do not claim something was saved unless
the memory system actually saved it.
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
# SAVE MEMORY FROM USER TEXT
# ==============================

async def process_memory(text, session):

    lower_text = text.lower().strip()


    # ==========================
    # NAME - HINDI
    # ==========================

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


    # ==========================
    # NAME - ENGLISH
    # ==========================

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


    # ==========================
    # EXPLICIT MEMORY REQUEST
    # ==========================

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


            # ==========================
            # GENERATE MEMORY KEY
            # ==========================

            memory = get_all_memory()

            facts = memory.get(
                "facts",
                {}
            )

            memory_number = len(facts) + 1

            key = f"memory_{memory_number}"


            # ==========================
            # SAVE
            # ==========================

            remember(

                "facts",

                key,

                information

            )


            print(
                f"🧠 Remembered: {information}"
            )


            # ==========================
            # UPDATE LIVE CONTEXT
            # ==========================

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

            "output_audio_transcription": {}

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