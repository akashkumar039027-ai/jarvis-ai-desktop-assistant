
import os
import asyncio
import re
import subprocess
import time
import webbrowser
import threading

import sounddevice as sd
import pyautogui

from google import genai
from google.genai import types

from memory import remember, get_all_memory


# ============================================================
# GEMINI
# ============================================================

API_KEY = os.environ.get("GEMINI_API_KEY")

if not API_KEY:
    print("❌ GEMINI_API_KEY missing")
    print('$env:GEMINI_API_KEY="YOUR_KEY"')
    raise SystemExit

client = genai.Client(
    api_key=API_KEY,
    http_options={"api_version": "v1beta"}
)

MODEL = "gemini-3.8-live"


# ============================================================
# GLOBAL AUDIO
# ============================================================

output_stream = None

# JARVIS bolte waqt microphone mute rahega.
assistant_speaking = threading.Event()


# ============================================================
# MEMORY
# ============================================================

def get_memory_text():

    memory = get_all_memory()
    lines = []

    for category, values in memory.items():

        if not isinstance(values, dict):
            continue

        for key, value in values.items():
            lines.append(f"{category} - {key}: {value}")

    if not lines:
        return "No long-term memory saved yet."

    return "\n".join(lines)


def process_memory(text):

    text_clean = text.strip()
    text_lower = text_clean.lower()

    if re.search(
        r"\b(mera naam kya hai|what is my name|whats my name)\b",
        text_lower
    ):
        return

    patterns = [
        r"\bmera naam\s+([A-Za-z]+(?:\s+[A-Za-z]+)*)\s+hai\b",
        r"\bmy name is\s+([A-Za-z]+(?:\s+[A-Za-z]+)*)\b"
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text_clean,
            flags=re.IGNORECASE
        )

        if match:

            name = match.group(1).strip()

            if name.lower() not in [
                "kya", "hai", "what", "my", "is"
            ]:

                remember("profile", "name", name)
                print(f"🧠 Name saved: {name}")

            return

    triggers = [
        "yaad rakhna",
        "yaad rakh",
        "remember this",
        "remember that"
    ]

    if not any(trigger in text_lower for trigger in triggers):
        return

    value = text_clean

    for trigger in triggers:

        value = re.sub(
            re.escape(trigger),
            " ",
            value,
            flags=re.IGNORECASE
        )

    value = re.sub(r"\s+", " ", value).strip()

    if not value:
        return

    memory = get_all_memory()
    facts = memory.get("facts", {})

    number = len(facts) + 1
    key = f"memory_{number}"

    remember("facts", key, value)

    print(f"🧠 Memory saved: {value}")


# ============================================================
# YOUTUBE QUERY CLEANER
# ============================================================

def clean_youtube_query(text):

    query = text.strip()

    query = re.sub(
        r"\bjarvis\b",
        " ",
        query,
        flags=re.IGNORECASE
    )

    query = re.sub(
        r"\byou\s*tube\b",
        " ",
        query,
        flags=re.IGNORECASE
    )

    query = re.sub(
        r"\byoutube\b",
        " ",
        query,
        flags=re.IGNORECASE
    )

    command_words = [
        "play karo", "play kar do", "play",
        "search karo", "search kar",
        "baja do", "bajao", "bajaa",
        "chala do", "chalao",
        "gana", "gaana", "song", "music",
        "video", "please", "par", "pe",
        "karo", "kar do"
    ]

    for word in command_words:

        query = re.sub(
            rf"\b{re.escape(word)}\b",
            " ",
            query,
            flags=re.IGNORECASE
        )

    hindi_command_words = [
        "पर", "पे", "का", "के", "की",
        "गाना", "गाने", "बजाओ", "बजा",
        "बजा दो", "चलाओ", "चला दो",
        "प्ले", "सर्च", "करो", "कर",
        "कर दो", "वीडियो", "म्यूजिक",
        "सॉन्ग", "कृपया"
    ]

    for word in hindi_command_words:
        query = query.replace(word, " ")

    query = re.sub(
        r"[।!?.,'\"“”‘’]",
        " ",
        query
    )

    query = re.sub(r"\s+", " ", query).strip()

    return query


# ============================================================
# YOUTUBE SEARCH
# ============================================================

def get_first_youtube_video(query):

    try:

        print(f"🔎 YouTube search: {query}")

        command = [
            "yt-dlp",
            "--flat-playlist",
            "--playlist-end",
            "1",
            "--print",
            "https://www.youtube.com/watch?v=%(id)s",
            f"ytsearch1:{query}"
        ]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=20
        )

        if result.returncode != 0:

            print("⚠️ yt-dlp search failed.")

            if result.stderr.strip():
                print(result.stderr.strip())

            return None

        for line in result.stdout.splitlines():

            line = line.strip()

            if line.startswith(
                "https://www.youtube.com/watch?v="
            ):
                return line

        return None

    except FileNotFoundError:

        print("❌ yt-dlp not found.")
        print("Run: python -m pip install yt-dlp")
        return None

    except subprocess.TimeoutExpired:

        print("⚠️ YouTube search timed out.")
        return None

    except Exception as e:

        print("❌ YouTube search error:", repr(e))
        return None


# ============================================================
# YOUTUBE PLAY
# ============================================================

def play_youtube(query):

    query = query.strip()

    if not query:

        webbrowser.open("https://www.youtube.com")
        return True

    print()
    print(f"🎵 Searching YouTube for: {query}")

    video_url = get_first_youtube_video(query)

    if video_url:

        print("▶️ Opening video...")
        print(video_url)

        try:
            webbrowser.open(video_url)

        except Exception as e:

            print("⚠️ Browser error:", repr(e))
            return True

        time.sleep(4)

        try:

            pyautogui.press("playpause")
            print("▶️ Media play command sent.")

        except Exception:

            try:

                pyautogui.press("space")
                print("▶️ Space play command sent.")

            except Exception as e:

                print("⚠️ Play command failed:", repr(e))

        return True

    print("⚠️ Video URL nahi mila.")

    search_url = (
        "https://www.youtube.com/results?search_query="
        + query.replace(" ", "+")
    )

    webbrowser.open(search_url)

    return True


# ============================================================
# YOUTUBE PLAY COMMAND
# ============================================================

def handle_youtube_command(text):

    text_lower = text.lower().strip()

    triggers = [
        "youtube", "you tube",
        "gana bajao", "gana baja do",
        "gana chalao", "gana chala do",
        "gana play karo",
        "gaana bajao", "gaana baja do",
        "gaana chalao", "gaana chala do",
        "gaana play karo",
        "song bajao", "song chalao",
        "song play karo",
        "music bajao", "music chalao",
        "गाना बजाओ", "गाना बजा दो",
        "गाना चलाओ", "गाना चला दो",
        "गाना प्ले करो",
        "म्यूजिक बजाओ", "म्यूजिक चलाओ"
    ]

    if not any(trigger in text_lower for trigger in triggers):
        return False

    query = clean_youtube_query(text)

    if not query:

        webbrowser.open("https://www.youtube.com")
        return True

    return play_youtube(query)


# ============================================================
# YOUTUBE STOP
# ============================================================

def handle_youtube_stop(text):

    text_lower = text.lower().strip()

    stop_words = [
        "gana band karo", "gana band kar do",
        "gaana band karo", "gaana band kar do",
        "song band karo", "song band kar do",
        "music band karo", "music band kar do",
        "video band karo", "video band kar do",
        "youtube band karo", "youtube band kar do",
        "youtube close karo", "youtube close kar do",
        "गाना बंद करो", "गाना बंद कर दो",
        "गाना रोक दो", "गाना रोक",
        "म्यूजिक बंद करो", "म्यूजिक बंद कर दो",
        "यूट्यूब बंद करो", "यूट्यूब बंद कर दो"
    ]

    if not any(word in text_lower for word in stop_words):
        return False

    print("⏸️ Stopping YouTube/media...")

    try:

        pyautogui.press("playpause")
        print("⏸️ Media pause command sent.")

    except Exception:

        try:

            pyautogui.press("space")
            print("⏸️ Space pause command sent.")

        except Exception as e:

            print("⚠️ YouTube stop failed:", repr(e))

    return True


# ============================================================
# CLEAN APP QUERY
# ============================================================

def clean_app_query(text):

    cleaned = text.strip()

    cleaned = re.sub(
        r"\bjarvis\b",
        " ",
        cleaned,
        flags=re.IGNORECASE
    )

    command_words = [
        "open", "kholo", "khol", "khol do",
        "launch", "start", "chalao",
        "chala do", "app", "application"
    ]

    for word in sorted(command_words, key=len, reverse=True):

        cleaned = re.sub(
            rf"\b{re.escape(word)}\b",
            " ",
            cleaned,
            flags=re.IGNORECASE
        )

    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    return cleaned


# ============================================================
# WINDOWS START APP SEARCH
# ============================================================

def powershell_start_app(app_query):

    safe_query = app_query.replace("'", "''")

    ps = f"""
$q = '{safe_query}'

$app = Get-StartApps |
    Where-Object {{
        $_.Name -like ('*' + $q + '*')
    }} |
    Select-Object -First 1

if ($app) {{
    Start-Process (
        'shell:AppsFolder\\' + $app.AppID
    )
    Write-Output $app.Name
}}
"""

    result = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            ps
        ],
        capture_output=True,
        text=True,
        timeout=8
    )

    name = result.stdout.strip()

    if result.returncode == 0 and name:
        return name

    return None


# ============================================================
# OPEN WINDOWS APP
# ============================================================

def open_app_command(text):

    text_lower = text.lower().strip()

    open_words = [
        "open", "kholo", "khol", "khol do",
        "launch", "start", "chalao", "chala do"
    ]

    if not any(word in text_lower for word in open_words):
        return False

    query = clean_app_query(text)

    if not query:
        return False

    direct_apps = {
        "google chrome": "chrome",
        "chrome": "chrome",
        "microsoft edge": "msedge",
        "edge": "msedge",
        "notepad": "notepad",
        "calculator": "calc",
        "calc": "calc",
        "paint": "mspaint",
        "file explorer": "explorer",
        "explorer": "explorer",
        "command prompt": "cmd",
        "cmd": "cmd",
        "powershell": "powershell",
        "task manager": "taskmgr",
        "control panel": "control",
        "settings": "ms-settings:"
    }

    for app_name, command in direct_apps.items():

        if app_name in text_lower:

            try:

                if ":" in command:

                    subprocess.Popen(
                        ["cmd", "/c", "start", "", command],
                        shell=False
                    )

                else:

                    subprocess.Popen(command, shell=True)

                print(f"📱 Opening app: {app_name}")
                return True

            except Exception as e:

                print(
                    f"⚠️ Direct app opening failed: {app_name}",
                    repr(e)
                )

                return True

    print(f"🔎 Windows app search: {query}")

    try:

        found_name = powershell_start_app(query)

        if found_name:

            print(f"📱 Opening app: {found_name}")
            return True

    except Exception as e:

        print("⚠️ Start Apps search failed:", repr(e))

    try:

        pyautogui.hotkey("win", "s")
        time.sleep(0.8)

        pyautogui.write(query, interval=0.02)
        time.sleep(1.2)

        pyautogui.press("enter")

        print(f"📱 Windows Search opening: {query}")
        return True

    except Exception as e:

        print("⚠️ Windows Search failed:", repr(e))
        return True


# ============================================================
# CLOSE WINDOWS APP
# ============================================================

def powershell_close_app(app_query):

    safe_query = app_query.replace("'", "''")

    ps = f"""
$q = '{safe_query}'

$procs = Get-Process |
    Where-Object {{
        $_.MainWindowHandle -ne 0 -and
        (
            $_.ProcessName -like ('*' + $q + '*')
            -or
            $_.MainWindowTitle -like ('*' + $q + '*')
        )
    }}

foreach ($p in $procs) {{
    try {{
        $p.CloseMainWindow() | Out-Null
    }}
    catch {{}}
}}

if ($procs) {{
    $procs |
        Select-Object -First 1 |
        ForEach-Object {{
            $_.ProcessName
        }}
}}
"""

    result = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            ps
        ],
        capture_output=True,
        text=True,
        timeout=8
    )

    name = result.stdout.strip()

    if result.returncode == 0 and name:
        return name

    return None


# ============================================================
# CLOSE APP COMMAND
# ============================================================

def close_app_command(text):

    text_lower = text.lower().strip()

    close_words = [
        "close", "band karo", "band kar do",
        "khatam karo", "exit", "quit"
    ]

    if not any(word in text_lower for word in close_words):
        return False

    if any(
        word in text_lower
        for word in [
            "youtube", "you tube", "gana",
            "gaana", "song", "music", "video"
        ]
    ):
        return False

    query = text_lower

    for word in close_words:

        query = re.sub(
            rf"\b{re.escape(word)}\b",
            " ",
            query,
            flags=re.IGNORECASE
        )

    query = re.sub(r"\bjarvis\b", " ", query)
    query = re.sub(r"\bapp\b|\bapplication\b", " ", query)
    query = re.sub(r"\s+", " ", query).strip()

    if not query:

        try:

            pyautogui.hotkey("alt", "f4")
            print("❌ Current window closed.")

        except Exception as e:

            print("⚠️ Current window close failed:", repr(e))

        return True

    process_map = {
        "chrome": "chrome",
        "google chrome": "chrome",
        "edge": "msedge",
        "microsoft edge": "msedge",
        "notepad": "notepad",
        "excel": "excel",
        "microsoft excel": "excel",
        "word": "winword",
        "microsoft word": "winword",
        "powerpoint": "powerpnt",
        "microsoft powerpoint": "powerpnt",
        "paint": "mspaint",
        "spotify": "spotify",
        "discord": "discord",
        "telegram": "telegram",
        "whatsapp": "whatsapp",
        "code": "code",
        "visual studio code": "code"
    }

    process_name = None

    for name, process in process_map.items():

        if name in query:

            process_name = process
            break

    if process_name:

        try:

            ps = (
                f"Get-Process -Name '{process_name}' "
                "-ErrorAction SilentlyContinue "
                "| ForEach-Object { "
                "try { $_.CloseMainWindow() | Out-Null } catch {} "
                "}"
            )

            subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps],
                capture_output=True,
                text=True,
                timeout=8
            )

            print(f"❌ Closing app: {query}")
            return True

        except Exception as e:

            print("⚠️ App close failed:", repr(e))
            return True

    try:

        found = powershell_close_app(query)

        if found:

            print(f"❌ Closing app: {found}")
            return True

    except Exception as e:

        print("⚠️ Windows app close search failed:", repr(e))

    print(f"⚠️ App not found/open: {query}")

    return True


# ============================================================
# SYSTEM INSTRUCTION
# ============================================================

SYSTEM_INSTRUCTION = f"""
You are JARVIS, a highly intelligent personal AI voice assistant
running on Windows.

PERSONALITY:
- Natural, friendly and intelligent.
- Speak like a helpful human assistant.
- Understand casual conversations.
- Keep answers short and clear.

LANGUAGE:
- If user speaks English, reply in English.
- If user speaks Hindi, reply in Devanagari Hindi.
- If user speaks Roman Hindi or Hinglish, reply in Roman Hinglish.
- Understand natural Indian Hindi and mixed Hindi-English.
- Do not translate unnecessarily.
- If speech is unclear, ask the user to repeat.
- Never guess an unclear command.

WINDOWS CONTROL:
Python handles Windows app opening.
Python handles Windows app closing.
Python handles YouTube play and stop.
If Python has handled a command, do not say the action is impossible.

MEMORY:
Use saved memory when relevant.
Never invent personal information.
Remember information explicitly requested by the user.

VOICE:
- Speak clearly.
- Use simple everyday language.
- Keep answers short.
- Do not repeat the user's complete question.

Current saved memory:

{get_memory_text()}
"""


# ============================================================
# MICROPHONE WITH ECHO REDUCTION
# ============================================================

async def send_microphone(session):

    print("🎤 Microphone started...")
    print("🎤 Speak now...")

    loop = asyncio.get_running_loop()
    audio_queue = asyncio.Queue(maxsize=20)

    def put_audio(data):

        if assistant_speaking.is_set():
            return

        try:
            audio_queue.put_nowait(data)

        except asyncio.QueueFull:
            pass

    def audio_callback(
        indata,
        frames,
        time_info,
        status
    ):

        # JARVIS ki awaaz record mat karo.
        if assistant_speaking.is_set():
            return

        if status:
            print("⚠️ Mic:", status)

        try:

            loop.call_soon_threadsafe(
                put_audio,
                bytes(indata)
            )

        except Exception:
            pass

    try:

        with sd.RawInputStream(
            samplerate=16000,
            blocksize=1024,
            dtype="int16",
            channels=1,
            callback=audio_callback
        ):

            while True:

                data = await audio_queue.get()

                if assistant_speaking.is_set():

                    # Purana queued audio discard karo.
                    while not audio_queue.empty():

                        try:
                            audio_queue.get_nowait()

                        except asyncio.QueueEmpty:
                            break

                    continue

                await session.send_realtime_input(
                    audio=types.Blob(
                        data=data,
                        mime_type="audio/pcm;rate=16000"
                    )
                )

    except asyncio.CancelledError:

        print("🎤 Microphone task stopped.")
        raise

    except Exception as e:

        error_text = str(e)

        if (
            "ConnectionClosedOK" in error_text
            or "NORMAL_CLOSURE" in error_text
            or "1000" in error_text
        ):

            print("🎤 Microphone connection closed.")
            return

        print(
            "❌ Microphone error:",
            type(e).__name__,
            repr(e)
        )

        raise


# ============================================================
# RECEIVE JARVIS RESPONSE
# ============================================================

async def receive_response(session):

    global output_stream

    print("🔊 Audio receiver started...")

    try:

        while True:

            try:

                async for response in session.receive():

                    if not response.server_content:
                        continue

                    content = response.server_content

                    # =========================================
                    # USER TRANSCRIPTION
                    # =========================================

                    if content.input_transcription:

                        text = content.input_transcription.text

                        if text:

                            text = text.strip()

                            print()
                            print("YOU:", text)

                            try:

                                if handle_youtube_stop(text):

                                    print(
                                        "⏸️ YouTube stop command handled."
                                    )

                                    continue

                            except Exception as e:

                                print(
                                    "⚠️ YouTube stop handler error:",
                                    repr(e)
                                )

                            try:

                                if close_app_command(text):

                                    print("❌ Close command handled.")
                                    continue

                            except Exception as e:

                                print(
                                    "⚠️ Close app handler error:",
                                    repr(e)
                                )

                            try:

                                if open_app_command(text):

                                    print("📱 App command handled.")
                                    continue

                            except Exception as e:

                                print(
                                    "⚠️ App handler error:",
                                    repr(e)
                                )

                            try:

                                if handle_youtube_command(text):

                                    print("🎵 YouTube command handled.")
                                    continue

                            except Exception as e:

                                print(
                                    "⚠️ YouTube handler error:",
                                    repr(e)
                                )

                            try:

                                process_memory(text)

                            except Exception as e:

                                print("⚠️ Memory error:", repr(e))

                    # =========================================
                    # JARVIS TEXT
                    # =========================================

                    if content.output_transcription:

                        text = content.output_transcription.text

                        if text:

                            assistant_speaking.set()

                            print("JARVIS:", text)

                    # =========================================
                    # JARVIS AUDIO
                    # =========================================

                    if content.model_turn:

                        for part in content.model_turn.parts:

                            if part.inline_data:

                                audio_data = part.inline_data.data

                                if audio_data:

                                    assistant_speaking.set()

                                    try:

                                        output_stream.write(audio_data)

                                    except Exception as e:

                                        print(
                                            "⚠️ Audio output error:",
                                            repr(e)
                                        )

                    # =========================================
                    # INTERRUPTION
                    # =========================================

                    if content.interrupted:

                        assistant_speaking.clear()

                        print("⏸️ JARVIS interrupted.")

                    # =========================================
                    # TURN COMPLETE
                    # =========================================

                    if content.turn_complete:

                        if assistant_speaking.is_set():

                            await asyncio.sleep(0.7)

                            assistant_speaking.clear()

                await asyncio.sleep(0)

            except asyncio.CancelledError:
                raise

            except Exception as e:

                error_text = str(e)

                if (
                    "1000" in error_text
                    or "ConnectionClosedOK" in error_text
                    or "NORMAL_CLOSURE" in error_text
                ):

                    print("🔄 Gemini connection closed normally.")
                    return

                print()
                print("❌ AUDIO RECEIVER ERROR")
                print("Type:", type(e).__name__)
                print("Error:", repr(e))

                raise

    except asyncio.CancelledError:
        raise

    finally:

        assistant_speaking.clear()

        print("🛑 Audio receiver stopped.")


# ============================================================
# ONE GEMINI SESSION
# ============================================================

async def run_session():

    global output_stream

    async with client.aio.live.connect(
        model=MODEL,
        config={
            "response_modalities": ["AUDIO"],
            "system_instruction": SYSTEM_INSTRUCTION,
            "input_audio_transcription": {},
            "output_audio_transcription": {}
        }
    ) as session:

        print()
        print("🔗 Gemini Live connected.")

        memory_text = get_memory_text()

        await session.send_client_content(
            turns=[
                types.Content(
                    role="user",
                    parts=[
                        types.Part(
                            text=(
                                "Current saved memory:\n"
                                + memory_text
                            )
                        )
                    ]
                )
            ],
            turn_complete=False
        )

        microphone_task = asyncio.create_task(
            send_microphone(session)
        )

        response_task = asyncio.create_task(
            receive_response(session)
        )

        done, pending = await asyncio.wait(
            [
                microphone_task,
                response_task
            ],
            return_when=asyncio.FIRST_COMPLETED
        )

        for task in done:

            try:
                task.result()

            except asyncio.CancelledError:
                pass

            except Exception as e:

                print(
                    "⚠️ Session task ended:",
                    type(e).__name__,
                    repr(e)
                )

        for task in pending:
            task.cancel()

        await asyncio.gather(
            *pending,
            return_exceptions=True
        )

        assistant_speaking.clear()

        print("🔄 Gemini session ended.")


# ============================================================
# MAIN
# ============================================================

async def main():

    global output_stream

    print()
    print("========================================")
    print("             JARVIS ONLINE")
    print("========================================")
    print()

    print("🧠 Memory: ENABLED")
    print("🎵 YouTube Play/Stop: ENABLED")
    print("📱 Windows Apps: BROAD SEARCH ENABLED")
    print("❌ App Close: ENABLED")
    print("🔄 Auto Reconnect: ENABLED")
    print("🎤 Speak to JARVIS...")
    print()

    output_stream = sd.RawOutputStream(
        samplerate=24000,
        blocksize=1024,
        dtype="int16",
        channels=1
    )

    output_stream.start()

    reconnect_delay = 1

    try:

        while True:

            try:

                print()
                print("🔗 Connecting to Gemini Live...")

                await run_session()

                reconnect_delay = 1

                print("🔄 Reconnecting...")

                await asyncio.sleep(0.5)

            except asyncio.CancelledError:
                raise

            except Exception as e:

                error_text = str(e)

                if (
                    "1000" in error_text
                    or "ConnectionClosedOK" in error_text
                    or "NORMAL_CLOSURE" in error_text
                ):

                    print("🔄 Gemini session closed normally.")

                else:

                    print()
                    print("⚠️ Gemini connection lost.")
                    print("Type:", type(e).__name__)
                    print("Error:", repr(e))

                print(
                    f"🔄 Reconnecting in {reconnect_delay} second(s)..."
                )

                await asyncio.sleep(reconnect_delay)

                reconnect_delay = min(
                    reconnect_delay * 2,
                    8
                )

    finally:

        assistant_speaking.clear()

        try:
            output_stream.stop()

        except Exception:
            pass

        try:
            output_stream.close()

        except Exception:
            pass

        print()
        print("========================================")
        print("          JARVIS OFFLINE")
        print("========================================")


# ============================================================
# START
# ============================================================

if __name__ == "__main__":

    try:

        asyncio.run(main())

    except KeyboardInterrupt:

        print()
        print("🛑 JARVIS stopped by user.")

    except Exception as e:

        print()
        print("❌ JARVIS crashed:")
        print(type(e).__name__)
        print(repr(e))
