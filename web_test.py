import os
from google import genai
from google.genai import types

API_KEY = os.environ.get("GEMINI_API_KEY")

if not API_KEY:
    print("GEMINI_API_KEY missing")
    raise SystemExit

client = genai.Client(api_key=API_KEY)

print("Testing Google Search...")

response = client.models.generate_content(
    model="gemini-3.8-flash",
    contents="What is the current weather in Indore, Madhya Pradesh?",
    config=types.GenerateContentConfig(
        tools=[
            types.Tool(
                google_search=types.GoogleSearch()
            )
        ]
    )
)

print("\nJARVIS SEARCH RESULT:")
print(response.text)