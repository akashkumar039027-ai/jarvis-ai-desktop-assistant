import os
import asyncio
import threading
import queue
import tkinter as tk

import sounddevice as sd

from google import genai
from google.genai import types


# ============================================================
# SETTINGS
# ============================================================

MODEL = "gemini-3.8-live"

SAMPLE_RATE_IN = 16000
SAMPLE_RATE_OUT = 24000

CHANNELS = 1
BLOCK_SIZE = 2048

VOICE_NAME = "Puck"


SYSTEM_PROMPT = """
You are JARVIS, a natural personal AI assistant.

Speak like a real conversational assistant.

Rules:
- Be fast and concise.
- Do not give unnecessarily long answers.
- Speak naturally.
- Understand English, Hindi and Hinglish.
- Reply in the language the user is naturally using.
- Keep conversational context.
- If the user asks a simple question, answer simply.
- Do not use Markdown.
- Do not use bullet symbols.
- Do not say that you are processing or thinking unless necessary.
- Sound natural and human-like.
"""


# ============================================================
# API KEY
# ============================================================

API_KEY = os.environ.get("GEMINI_API_KEY")

if not API_KEY:
    print("")
    print("ERROR: GEMINI_API_KEY is not set.")
    print("")
    print('Run:')
    print('$env:GEMINI_API_KEY="YOUR_GEMINI_API_KEY"')
    print("")
    raise SystemExit


# ============================================================
# GEMINI CLIENT
# ============================================================

client = genai.Client(
    api_key=API_KEY,
    http_options={
        "api_version": "v1beta"
    }
)


# ============================================================
# THREAD QUEUES
# ============================================================

mic_queue = queue.Queue(
    maxsize=30
)

speaker_queue = queue.Queue()

ui_queue = queue.Queue()


running = True


# ============================================================
# UI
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
# GRID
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
        HEIGHT - 40,
        fill="#06141c"
    )


for y in range(
    80,
    HEIGHT - 40,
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

canvas.create_text(
    WIDTH - 40,
    40,
    text="● SYSTEM ONLINE",
    fill="#00ff88",
    font=("Segoe UI", 12, "bold"),
    anchor="e"
)


# ============================================================
# SYSTEM PANEL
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
    "REALTIME AUDIO   ONLINE",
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
# MODULE PANEL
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
    "LIVE AI          READY",
    "MEMORY           READY",
    "CAMERA           OFF",
    "WEB SEARCH       READY"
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

    rings.append(
        (ring, radius)
    )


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
# WAVE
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
    text="STATUS: CONNECTING",
    fill="#00eaff",
    font=("Segoe UI", 18, "bold")
)

status_detail = canvas.create_text(
    CX,
    500,
    text="Connecting to Gemini Live...",
    fill="#55747e",
    font=("Segoe UI", 10)
)


# ============================================================
# CHAT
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
    598,
    text="",
    fill="#00dfff",
    font=("Segoe UI", 11, "bold"),
    anchor="w"
)


# ============================================================
# UI FUNCTIONS
# ============================================================

def set_status(status, detail):

    ui_queue.put(
        (
            "status",
            status,
            detail
        )
    )


def set_user(text):

    ui_queue.put(
        (
            "user",
            text
        )
    )


def set_jarvis(text):

    ui_queue.put(
        (
            "jarvis",
            text
        )
    )


def process_ui_queue():

    try:

        while True:

            item = ui_queue.get_nowait()

            if item[0] == "status":

                canvas.itemconfig(
                    status_text,
                    text=f"STATUS: {item[1]}"
                )

                canvas.itemconfig(
                    status_detail,
                    text=item[2]
                )

            elif item[0] == "user":

                canvas.itemconfig(
                    user_display,
                    text=f"YOU: {item[1][:120]}"
                )

            elif item[0] == "jarvis":

                canvas.itemconfig(
                    jarvis_display,
                    text=f"JARVIS: {item[1][:140]}"
                )

    except queue.Empty:
        pass

    root.after(
        30,
        process_ui_queue
    )


# ============================================================
# ANIMATION
# ============================================================

import math
import time

start_time = time.time()


def animate():

    elapsed = (
        time.time()
        - start_time
    )

    pulse = (
        math.sin(
            elapsed * 3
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


    for i, (ring, radius) in enumerate(rings):

        movement = (
            math.sin(
                elapsed * 1.4 + i
            ) * 4
        )

        canvas.coords(
            ring,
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
# MICROPHONE
# ============================================================

def microphone_callback(
    indata,
    frames,
    time_info,
    status
):

    if status:
        print(
            "MIC:",
            status
        )

    try:

        mic_queue.put_nowait(
            bytes(indata)
        )

    except queue.Full:

        pass


# ============================================================
# AUDIO OUTPUT
# ============================================================

def speaker_callback(
    outdata,
    frames,
    time_info,
    status
):

    needed = (
        frames * 2
    )

    output = bytearray()

    while len(output) < needed:

        try:

            chunk = speaker_queue.get_nowait()

            output.extend(
                chunk
            )

        except queue.Empty:

            break


    if len(output) < needed:

        output.extend(
            b"\x00"
            * (
                needed
                - len(output)
            )
        )


    outdata[:] = bytes(
        output[:needed]
    ).reshape(
        -1,
        1
    )


# ============================================================
# GEMINI LIVE
# ============================================================

async def send_microphone(
    session
):

    while running:

        audio = await asyncio.to_thread(
            mic_queue.get
        )

        if not running:
            break

        await session.send_realtime_input(
            audio=types.Blob(
                data=audio,
                mime_type="audio/pcm;rate=16000"
            )
        )


# ============================================================
# RECEIVE GEMINI
# ============================================================

async def receive_gemini(
    session
):

    current_user = ""
    current_jarvis = ""

    async for response in session.receive():

        if not running:
            break

        content = response.server_content

        if not content:
            continue


        # ----------------------------------------------------
        # USER TRANSCRIPTION
        # ----------------------------------------------------

        if content.input_transcription:

            text = (
                content.input_transcription.text
            )

            if text:

                current_user += text

                set_user(
                    current_user
                )


        # ----------------------------------------------------
        # JARVIS TRANSCRIPTION
        # ----------------------------------------------------

        if content.output_transcription:

            text = (
                content.output_transcription.text
            )

            if text:

                current_jarvis += text

                set_jarvis(
                    current_jarvis
                )


        # ----------------------------------------------------
        # AUDIO
        # ----------------------------------------------------

        if content.model_turn:

            set_status(
                "SPEAKING",
                "JARVIS is responding..."
            )

            for part in content.model_turn.parts:

                if part.inline_data:

                    audio = (
                        part.inline_data.data
                    )

                    if audio:

                        speaker_queue.put(
                            audio
                        )


        # ----------------------------------------------------
        # INTERRUPTION
        # ----------------------------------------------------

        if content.interrupted:

            set_status(
                "LISTENING",
                "Listening..."
            )

            while True:

                try:
                    speaker_queue.get_nowait()

                except queue.Empty:
                    break


        # ----------------------------------------------------
        # TURN COMPLETE
        # ----------------------------------------------------

        if content.turn_complete:

            current_user = ""
            current_jarvis = ""

            set_status(
                "LISTENING",
                "Listening..."
            )


# ============================================================
# LIVE SESSION
# ============================================================

async def run_live():

    config = {

        "response_modalities": [
            "AUDIO"
        ],

        "system_instruction": SYSTEM_PROMPT,

        "speech_config": {

            "voice_config": {

                "prebuilt_voice_config": {

                    "voice_name": VOICE_NAME
                }
            }
        },

        "input_audio_transcription": {},

        "output_audio_transcription": {},

        "enable_affective_dialog": True,

        "realtime_input_config": {

            "automatic_activity_detection": {

                "disabled": False,

                "prefix_padding_ms": 20,

                "silence_duration_ms": 250
            }
        }
    }


    set_status(
        "CONNECTING",
        "Connecting to Gemini Live..."
    )


    async with client.aio.live.connect(
        model=MODEL,
        config=config
    ) as session:

        print("")
        print("==============================")
        print("     JARVIS LIVE ONLINE")
        print("==============================")
        print("")

        set_status(
            "LISTENING",
            "Live voice interface active"
        )

        await asyncio.gather(

            send_microphone(
                session
            ),

            receive_gemini(
                session
            )
        )


# ============================================================
# ASYNC THREAD
# ============================================================

def start_live():

    try:

        asyncio.run(
            run_live()
        )

    except Exception as e:

        print("")
        print("LIVE API ERROR:")
        print(e)
        print("")

        set_status(
            "ERROR",
            str(e)[:100]
        )


# ============================================================
# AUDIO STREAMS
# ============================================================

input_stream = sd.InputStream(
    samplerate=SAMPLE_RATE_IN,
    channels=CHANNELS,
    dtype="int16",
    blocksize=BLOCK_SIZE,
    callback=microphone_callback
)

output_stream = sd.RawOutputStream(
    samplerate=SAMPLE_RATE_OUT,
    channels=CHANNELS,
    dtype="int16",
    blocksize=BLOCK_SIZE,
    callback=speaker_callback
)


input_stream.start()
output_stream.start()


# ============================================================
# START
# ============================================================

animate()

process_ui_queue()


live_thread = threading.Thread(
    target=start_live,
    daemon=True
)

live_thread.start()


# ============================================================
# CLOSE
# ============================================================

def shutdown():

    global running

    running = False

    try:
        input_stream.stop()
        input_stream.close()
    except Exception:
        pass

    try:
        output_stream.stop()
        output_stream.close()
    except Exception:
        pass

    root.destroy()


root.protocol(
    "WM_DELETE_WINDOW",
    shutdown
)


root.mainloop()