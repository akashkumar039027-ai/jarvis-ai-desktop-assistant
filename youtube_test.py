import webbrowser
from urllib.parse import quote

song = "Arijit Singh"

url = "https://www.youtube.com/results?search_query=" + quote(song)

print("Opening YouTube...")
webbrowser.open(url)