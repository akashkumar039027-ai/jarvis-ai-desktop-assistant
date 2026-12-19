# Jarvis AI Desktop Assistant

A voice-based AI desktop assistant for Windows, powered by the Google Gemini Live API. Talk to Jarvis through your microphone and it responds in real time, controls your PC, and remembers things about you.

## Features

- Live voice conversation using the Gemini Live API
- Open apps on Windows by voice
- YouTube and web actions by voice
- Long-term memory: Jarvis remembers details you tell it
- RAG (document knowledge) using ChromaDB

## Requirements

- Windows 10 or 11
- Python 3.12
- A working microphone
- A Google Gemini API key

## Setup

1. Clone the repository:

```
git clone https://github.com/akashkumar039027-ai/jarvis-ai-desktop-assistant.git
```

2. Create and activate a virtual environment:

```
python -m venv venv
venv\Scripts\activate
```

3. Install dependencies:

```
python -m pip install -r requirements.txt
```

4. Set your Gemini API key (then reopen the terminal):

```
setx GEMINI_API_KEY "your_key_here"
```

## Run

```
python live_mic_test_auto_memory.py
```

## Notes

- Never commit your API key. It is read from the GEMINI_API_KEY environment variable.
- Personal data (jarvis_memory.json, docs/, chroma_db/) is excluded via .gitignore.

## Author

Akash Kumar
