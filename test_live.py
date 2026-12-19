import os
import asyncio

from google import genai


API_KEY = os.environ.get("GEMINI_API_KEY")

if not API_KEY:
    print("GEMINI_API_KEY missing")
    raise SystemExit


client = genai.Client(
    api_key=API_KEY,
    http_options={
        "api_version": "v1beta"
    }
)


async def main():

    print("Connecting to Gemini Live...")

    async with client.aio.live.connect(

        model="gemini-3.8-live",

        config={
            "response_modalities": ["AUDIO"]
        }

    ):

        print("")
        print("==============================")
        print("   GEMINI LIVE CONNECTION OK")
        print("==============================")
        print("")

        print("Connection successful.")


asyncio.run(main())