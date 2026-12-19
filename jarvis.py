import os
import time
import asyncio
import tempfile
import re
import threading
import math

import tkinter as tk

import sounddevice as sd
import numpy as np
from scipy.io.wavfile import write
from faster_whisper import WhisperModel
from google import genai
import edge_tts
import pygame
import webrtcvad


# ============================================================
# SETTINGS
# ============================================================

GEMINI_MODEL = "gemini-3.6-flash"

SAMPLE_RATE = 16000
WHISPER_MODEL = "base"

ENGLISH_VOICE = "en-IN-PrabhatNeural"
HINDI_VOICE = "hi-IN-MadhurNeural"

INPUT_FILE = "jarvis_input.wav"

FRAME_MS = 20
MAX_RECORD_SECONDS = 10

START_FRAMES = 3
SILENCE_FRAMES = 30


# ============================================================
# GEMINI API
# ============================================================

api_key = os.environ.get("GEMINI_API_KEY")

if not api_key:
    print("")
    print("ERROR: GEMINI_API_KEY is not set.")
    print("")
    print('$env:GEMINI_API_KEY="YOUR_GEMINI_API_KEY"')
    print("")
    raise SystemExit


client = genai.Client(
    api_key=api_key
)

previous_interaction_id = None


SYSTEM_PROMPT = """
You are JARVIS, a fast and natural personal AI assistant.

Rules:
- Reply naturally like a real person.
- Keep normal answers short and direct.
- Do not unnecessarily repeat the question.
- If the user asks for detail, give detail.
- English user -> English reply.
- Hindi user -> Hindi reply.
- Hinglish/Roman Hindi user -> natural Hinglish/Roman Hindi reply.
- Do not use Markdown formatting.
- Do not use *, **, #, backticks, bullet symbols or unnecessary formatting.
- Write replies in plain text because your response will be spoken aloud.
- Never say "As mentioned a moment ago" unless actually necessary.
- Do not claim live internet access unless a search tool is actually available.
"""


def ask_gemini(user_text):

    global previous_interaction_id

    request = {
        "model": GEMINI_MODEL,
        "system_instruction": SYSTEM_PROMPT,
        "input": user_text
    }

    if previous_interaction_id:
        request["previous_interaction_id"] = previous_interaction_id
        
        start = time.time()

    response = client.interactions.create(**request)

    previous_interaction_id = response.id
    reply = response.output_text.strip()

    print(f"Gemini response time: {time.time() - start:.2f} seconds")

    return reply



# ============================================================
# CLEAN TEXT
# ============================================================

def clean_for_voice(text):

    text = re.sub(
        r'\[([^\]]+)\]\([^)]+\)',
        r'\1',
        text
    )

    text = text.replace("**", "")
    text = text.replace("__", "")
    text = text.replace("`", "")
    text = text.replace("*", "")
    text = text.replace("#", "")
    text = text.replace("~", "")

    text = re.sub(
        r'\s+',
        ' ',
        text
    )

    return text.strip()


# ============================================================
# TEXT TO SPEECH
# ============================================================

async def create_voice(text, language, output_file):

    if language == "hi":
        voice = HINDI_VOICE
    else:
        voice = ENGLISH_VOICE

    communicate = edge_tts.Communicate(
        text,
        voice
    )

    await communicate.save(output_file)


def speak(text, language):

    text = clean_for_voice(text)

    if not text:
        return

    # UI status
    set_status(
        "SPEAKING",
        "JARVIS is responding..."
    )

    temp_file = tempfile.NamedTemporaryFile(
        prefix="jarvis_",
        suffix=".mp3",
        delete=False
    )

    audio_file = temp_file.name
    temp_file.close()

    try:

        try:
            pygame.mixer.music.stop()
        except Exception:
            pass

        try:
            pygame.mixer.music.unload()
        except Exception:
            pass

        asyncio.run(
            create_voice(
                text,
                language,
                audio_file
            )
        )

        pygame.mixer.music.load(
            audio_file
        )

        pygame.mixer.music.play()

        while pygame.mixer.music.get_busy():

            time.sleep(0.02)

        pygame.mixer.music.stop()

        try:
            pygame.mixer.music.unload()
        except Exception:
            pass

    finally:

        try:
            if os.path.exists(audio_file):
                os.remove(audio_file)
        except Exception:
            pass


# ============================================================
# MICROPHONE + VAD + WHISPER
# ============================================================

def listen():

    set_status(
        "LISTENING",
        "Listening for your voice..."
    )

    vad = webrtcvad.Vad(2)

    frame_size = int(
        SAMPLE_RATE * FRAME_MS / 1000
    )

    max_frames = int(
        MAX_RECORD_SECONDS * 1000 / FRAME_MS
    )

    frames = []

    speech_started = False
    speech_count = 0
    silence_count = 0

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="int16",
        blocksize=frame_size
    ) as stream:

        for _ in range(max_frames):

            audio, overflowed = stream.read(
                frame_size
            )

            if overflowed:
                continue

            audio = audio.reshape(-1)

            is_speech = vad.is_speech(
                audio.tobytes(),
                SAMPLE_RATE
            )

            # Waiting for speech
            if not speech_started:

                if is_speech:

                    speech_count += 1

                    frames.append(
                        audio.copy()
                    )

                    if speech_count >= START_FRAMES:

                        speech_started = True

                        set_status(
                            "LISTENING",
                            "Hearing you..."
                        )

                else:

                    speech_count = 0

            # Speech started
            else:

                frames.append(
                    audio.copy()
                )

                if is_speech:

                    silence_count = 0

                else:

                    silence_count += 1

                if silence_count >= SILENCE_FRAMES:

                    break

    if not frames or not speech_started:

        return "", ""

    final_audio = np.concatenate(
        frames
    )

    write(
        INPUT_FILE,
        SAMPLE_RATE,
        final_audio
    )

    set_status(
        "THINKING",
        "Understanding..."
    )

    segments, info = whisper.transcribe(
        INPUT_FILE,
        beam_size=1,
        best_of=1,
        vad_filter=False,
        condition_on_previous_text=False
    )

    text = " ".join(
        segment.text
        for segment in segments
    ).strip()

    return text, info.language


# ============================================================
# JARVIS UI
# ============================================================

WIDTH = 1200
HEIGHT = 700

root = tk.Tk()

root.title(
    "J.A.R.V.I.S"
)

root.geometry(
    f"{WIDTH}x{HEIGHT}"
)

root.configure(
    bg="#02050a"
)

root.resizable(
    False,
    False
)

canvas = tk.Canvas(
    root,
    width=WIDTH,
    height=HEIGHT,
    bg="#02050a",
    highlightthickness=0
)

canvas.pack()


CX = WIDTH // 2
CY = 310


# ============================================================
# BACKGROUND
# ============================================================

for x in range(
    0,
    WIDTH,
    60
):

    canvas.create_line(
        x,
        80,
        x,
        HEIGHT - 50,
        fill="#06141c"
    )


for y in range(
    80,
    HEIGHT - 50,
    55
):

    canvas.create_line(
        0,
        y,
        WIDTH,
        y,
        fill="#06141c"
    )


# ============================================================
# HEADER
# ============================================================

canvas.create_text(
    40,
    35,
    text="J.A.R.V.I.S",
    fill="#00eaff",
    font=("Segoe UI", 25, "bold"),
    anchor="w"
)

canvas.create_text(
    40,
    65,
    text="PERSONAL ARTIFICIAL INTELLIGENCE SYSTEM",
    fill="#41636d",
    font=("Segoe UI", 9),
    anchor="w"
)

online_text = canvas.create_text(
    WIDTH - 40,
    40,
    text="● SYSTEM ONLINE",
    fill="#00ff88",
    font=("Segoe UI", 12, "bold"),
    anchor="e"
)


# ============================================================
# LEFT SYSTEM PANEL
# ============================================================

canvas.create_text(
    40,
    145,
    text="SYSTEM",
    fill="#00eaff",
    font=("Segoe UI", 11, "bold"),
    anchor="w"
)

system_items = [
    "VOICE CORE       ONLINE",
    "AI BRAIN         ONLINE",
    "AUDIO            READY",
    "VISION           OFFLINE"
]

for i, text in enumerate(system_items):

    canvas.create_text(
        40,
        178 + i * 27,
        text=text,
        fill="#58747d",
        font=("Consolas", 10),
        anchor="w"
    )


# ============================================================
# RIGHT MODULE PANEL
# ============================================================

canvas.create_text(
    WIDTH - 40,
    145,
    text="MODULES",
    fill="#00eaff",
    font=("Segoe UI", 11, "bold"),
    anchor="e"
)

module_items = [
    "WEB SEARCH       READY",
    "MEMORY           READY",
    "CAMERA           OFF",
    "COMPUTER         READY"
]

for i, text in enumerate(module_items):

    canvas.create_text(
        WIDTH - 40,
        178 + i * 27,
        text=text,
        fill="#58747d",
        font=("Consolas", 10),
        anchor="e"
    )


# ============================================================
# PARTICLES
# ============================================================

particles = []

for _ in range(250):

    angle = np.random.uniform(
        0,
        math.pi * 2
    )

    radius = np.random.uniform(
        90,
        280
    )

    x = (
        CX
        + math.cos(angle) * radius
    )

    y = (
        CY
        + math.sin(angle)
        * radius
        * 0.60
    )

    size = random_size = np.random.choice(
        [1, 1, 1, 2]
    )

    particle = canvas.create_oval(
        x,
        y,
        x + size,
        y + size,
        fill=np.random.choice([
            "#0088a0",
            "#00aeca",
            "#00dfff"
        ]),
        outline=""
    )

    particles.append({
        "id": particle,
        "angle": angle,
        "radius": radius,
        "speed": np.random.uniform(
            0.001,
            0.005
        ),
        "size": size
    })


# ============================================================
# CORE RINGS
# ============================================================

rings = []

for radius in [
    220,
    190,
    160,
    130,
    105
]:

    ring = canvas.create_oval(
        CX - radius,
        CY - radius * 0.63,
        CX + radius,
        CY + radius * 0.63,
        outline="#00758b",
        width=1
    )

    rings.append({
        "id": ring,
        "radius": radius
    })


# ============================================================
# CORE
# ============================================================

outer_core = canvas.create_oval(
    CX - 75,
    CY - 75,
    CX + 75,
    CY + 75,
    outline="#00dfff",
    width=3
)

middle_core = canvas.create_oval(
    CX - 55,
    CY - 55,
    CX + 55,
    CY + 55,
    outline="#00aeca",
    width=2
)

inner_core = canvas.create_oval(
    CX - 35,
    CY - 35,
    CX + 35,
    CY + 35,
    fill="#00aeca",
    outline="#bfffff",
    width=2
)

core_light = canvas.create_oval(
    CX - 14,
    CY - 14,
    CX + 14,
    CY + 14,
    fill="#eaffff",
    outline=""
)


# ============================================================
# WAVEFORM
# ============================================================

wave = canvas.create_line(
    CX - 180,
    CY,
    CX - 90,
    CY,
    CX,
    CY,
    CX + 90,
    CY,
    CX + 180,
    CY,
    fill="#00dfff",
    width=2,
    smooth=True
)


# ============================================================
# STATUS
# ============================================================

status_text = canvas.create_text(
    CX,
    470,
    text="STATUS: INITIALIZING",
    fill="#00eaff",
    font=("Segoe UI", 18, "bold")
)

status_detail = canvas.create_text(
    CX,
    500,
    text="Starting JARVIS...",
    fill="#55747e",
    font=("Segoe UI", 10)
)


# ============================================================
# CHAT TEXT
# ============================================================

user_display = canvas.create_text(
    40,
    570,
    text="",
    fill="#66858e",
    font=("Segoe UI", 10),
    anchor="w"
)

jarvis_display = canvas.create_text(
    40,
    595,
    text="",
    fill="#00dfff",
    font=("Segoe UI", 11, "bold"),
    anchor="w"
)


# ============================================================
# STATUS FUNCTION
# ============================================================

def set_status(status, detail):

    def update():

        canvas.itemconfig(
            status_text,
            text=f"STATUS: {status}"
        )

        canvas.itemconfig(
            status_detail,
            text=detail
        )

    root.after(
        0,
        update
    )


# ============================================================
# CHAT UPDATE
# ============================================================

def show_user(text):

    def update():

        canvas.itemconfig(
            user_display,
            text=f"YOU: {text[:100]}"
        )

    root.after(
        0,
        update
    )


def show_jarvis(text):

    def update():

        canvas.itemconfig(
            jarvis_display,
            text=f"JARVIS: {text[:120]}"
        )

    root.after(
        0,
        update
    )


# ============================================================
# ANIMATION
# ============================================================

start_time = time.time()


def animate():

    elapsed = (
        time.time()
        - start_time
    )


    # --------------------------------------------------------
    # PARTICLES
    # --------------------------------------------------------

    for p in particles:

        p["angle"] += p["speed"]

        x = (
            CX
            + math.cos(p["angle"])
            * p["radius"]
        )

        y = (
            CY
            + math.sin(p["angle"])
            * p["radius"]
            * 0.60
        )

        canvas.coords(
            p["id"],
            x,
            y,
            x + p["size"],
            y + p["size"]
        )


    # --------------------------------------------------------
    # CORE PULSE
    # --------------------------------------------------------

    pulse = (
        math.sin(
            elapsed * 3.2
        ) + 1
    ) / 2

    outer = 70 + pulse * 10
    middle = 52 + pulse * 7
    inner = 34 + pulse * 5

    canvas.coords(
        outer_core,
        CX - outer,
        CY - outer,
        CX + outer,
        CY + outer
    )

    canvas.coords(
        middle_core,
        CX - middle,
        CY - middle,
        CX + middle,
        CY + middle
    )

    canvas.coords(
        inner_core,
        CX - inner,
        CY - inner,
        CX + inner,
        CY + inner
    )


    # --------------------------------------------------------
    # WAVEFORM
    # --------------------------------------------------------

    points = []

    for x in range(
        CX - 180,
        CX + 181,
        6
    ):

        distance = abs(
            x - CX
        )

        envelope = max(
            0,
            1 - distance / 200
        )

        y = (
            CY
            + math.sin(
                x * 0.055
                + elapsed * 5
            )
            * 35
            * envelope
        )

        points.extend(
            [x, y]
        )

    canvas.coords(
        wave,
        *points
    )


    # --------------------------------------------------------
    # RINGS
    # --------------------------------------------------------

    for i, ring in enumerate(rings):

        radius = ring["radius"]

        movement = (
            math.sin(
                elapsed * 1.4
                + i
            ) * 4
        )

        canvas.coords(
            ring["id"],
            CX - radius - movement,
            CY - radius * 0.63 - movement,
            CX + radius + movement,
            CY + radius * 0.63 + movement
        )


    root.after(
        30,
        animate
    )


# ============================================================
# JARVIS VOICE THREAD
# ============================================================

def jarvis_loop():

    print("")
    print("Loading Whisper base model...")

    global whisper

    whisper = WhisperModel(
        WHISPER_MODEL,
        device="cpu",
        compute_type="int8"
    )

    print("Whisper ready.")

    set_status(
        "LISTENING",
        "Voice interface active"
    )

    while True:

        try:

            user_text, detected_language = listen()

            if not user_text:
                continue

            print(
                f"YOU [{detected_language}]: {user_text}"
            )

            show_user(
                user_text
            )

            clean_text = (
                user_text
                .lower()
                .strip()
            )

            # Exit
            if clean_text in [
                "exit",
                "quit",
                "stop jarvis",
                "goodbye jarvis",
                "bye jarvis"
            ]:

                reply = "Goodbye."

                show_jarvis(
                    reply
                )

                speak(
                    reply,
                    "en"
                )

                root.after(
                    0,
                    root.destroy
                )

                break


            # Thinking
            set_status(
                "THINKING",
                "JARVIS is processing..."
            )

            reply = ask_gemini(
                user_text
            )

            if not reply:

                reply = (
                    "I didn't get a response."
                )

            reply = clean_for_voice(
                reply
            )

            print(
                f"JARVIS: {reply}"
            )

            show_jarvis(
                reply
            )


            # Voice
            if detected_language == "hi":

                speak(
                    reply,
                    "hi"
                )

            else:

                speak(
                    reply,
                    "en"
                )


        except Exception as e:

            print(
                "ERROR:",
                e
            )

            set_status(
                "ERROR",
                "Something went wrong"
            )

            time.sleep(1)

            set_status(
                "LISTENING",
                "Voice interface active"
            )


# ============================================================
# INITIALIZE AUDIO
# ============================================================

pygame.mixer.init()


# ============================================================
# START ANIMATION
# ============================================================

animate()


# ============================================================
# START VOICE ENGINE
# ============================================================

voice_thread = threading.Thread(
    target=jarvis_loop,
    daemon=True
)

voice_thread.start()


# ============================================================
# START UI
# ============================================================

root.mainloop()