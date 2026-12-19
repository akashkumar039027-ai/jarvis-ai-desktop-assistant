import json
import os

MEMORY_FILE = "jarvis_memory.json"


def load_memory():
    """Load saved memory from file."""

    if not os.path.exists(MEMORY_FILE):
        return {
            "profile": {},
            "preferences": {},
            "goals": {},
            "projects": {},
            "facts": {}
        }

    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as file:
            memory = json.load(file)

        memory.setdefault("profile", {})
        memory.setdefault("preferences", {})
        memory.setdefault("goals", {})
        memory.setdefault("projects", {})
        memory.setdefault("facts", {})

        return memory

    except Exception:
        return {
            "profile": {},
            "preferences": {},
            "goals": {},
            "projects": {},
            "facts": {}
        }


def save_memory(memory):
    """Save memory to JSON file."""

    with open(MEMORY_FILE, "w", encoding="utf-8") as file:
        json.dump(
            memory,
            file,
            ensure_ascii=False,
            indent=4
        )


def remember(category, key, value):
    """Save a piece of information."""

    memory = load_memory()

    if category not in memory:
        memory[category] = {}

    memory[category][key] = value

    save_memory(memory)


def recall(category, key):
    """Recall one saved piece of information."""

    memory = load_memory()

    return memory.get(category, {}).get(key)


def get_all_memory():
    """Return complete memory."""

    return load_memory()


def forget(category, key):
    """Forget one saved piece of information."""

    memory = load_memory()

    if category in memory and key in memory[category]:

        del memory[category][key]

        save_memory(memory)

        return True

    return False


def clear_memory():
    """Clear all saved memory."""

    memory = {
        "profile": {},
        "preferences": {},
        "goals": {},
        "projects": {},
        "facts": {}
    }

    save_memory(memory)


def remember_fact(key, value):
    """Save an important long-term fact."""

    remember(
        "facts",
        key,
        value
    )