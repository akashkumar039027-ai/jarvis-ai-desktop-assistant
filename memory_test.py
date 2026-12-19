from memory import remember, recall

print("JARVIS MEMORY TEST")
print("------------------")

name = input("Tumhara naam kya hai? ")

remember("name", name)

print()
print("Memory me save ho gaya.")

print()
print("JARVIS ko memory se yaad hai:")
print("Tumhara naam hai", recall("name"))