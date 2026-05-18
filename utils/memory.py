import json
import os

from utils.logger import (
    log_memory_io
)

# Ensure memory directory exists on first run (fresh clone safety)
os.makedirs("memory", exist_ok=True)


def load_memory(
    memory_path: str
):

    if not os.path.exists(memory_path):

        return []

    with open(
        memory_path,
        "r",
        encoding="utf-8"
    ) as file:

        try:
             return json.load(file)
        except json.JSONDecodeError:
             return []


def save_memory(
    memory_path: str,
    data
):

    with open(
        memory_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            indent=2
        )


CALLBACK_PATH = "memory/callback_index.json"


def add_callback(
    callback_item: dict
):

    callbacks = load_memory(
        CALLBACK_PATH
    )

    callbacks.append(
        callback_item
    )

    save_memory(
        CALLBACK_PATH,
        callbacks
    )

    log_memory_io(
        operation="write",
        memory_type="callback",
        payload=callback_item
    )


def get_callbacks():

    callbacks = load_memory(
        CALLBACK_PATH
    )

    log_memory_io(
        operation="read",
        memory_type="callback",
        payload={
            "count": len(callbacks)
        }
    )

    return callbacks


GLOSSARY_PATH = "memory/glossary.json"


def add_glossary_terms(
    terms: list
):

    glossary = load_memory(
        GLOSSARY_PATH
    )

    term_dict = {}
    for item in glossary:
        if isinstance(item, dict) and "term" in item:
            term_dict[item["term"]] = item
        elif isinstance(item, str):
            term_dict[item] = {"term": item, "definition": ""}

    for item in terms:
        if isinstance(item, dict) and "term" in item:
            term_dict[item["term"]] = item
        elif isinstance(item, str):
            term_dict[item] = {"term": item, "definition": ""}

    unique_glossary = list(term_dict.values())

    save_memory(
        GLOSSARY_PATH,
        unique_glossary
    )

    log_memory_io(
        operation="write",
        memory_type="glossary",
        payload={
            "terms_added": terms
        }
    )


def get_glossary():

    glossary = load_memory(
        GLOSSARY_PATH
    )

    log_memory_io(
        operation="read",
        memory_type="glossary",
        payload={
            "count": len(glossary)
        }
    )

    return glossary


DECISION_LOG_PATH = "memory/decision_log.json"


def add_decision(
    decision_item: dict
):

    decisions = load_memory(
        DECISION_LOG_PATH
    )

    decisions.append(
        decision_item
    )

    save_memory(
        DECISION_LOG_PATH,
        decisions
    )

    log_memory_io(
        operation="write",
        memory_type="decision_log",
        payload=decision_item
    )


TONE_PATH = "memory/tone_profiles.json"


def save_tone_profile(
    tone_data: dict
):

    save_memory(
        TONE_PATH,
        tone_data
    )

    log_memory_io(
        operation="write",
        memory_type="tone_profile",
        payload=tone_data
    )


def get_tone_profile():

    return load_memory(
        TONE_PATH
    )


CHARACTER_PATH = "memory/character_bible.json"


def add_character(
    character_data: dict
):

    characters = load_memory(
        CHARACTER_PATH
    )

    characters.append(
        character_data
    )

    save_memory(
        CHARACTER_PATH,
        characters
    )

    log_memory_io(
        operation="write",
        memory_type="character_bible",
        payload=character_data
    )


def get_characters():

    return load_memory(
        CHARACTER_PATH
    )


def get_recent_callbacks(
    limit: int = 5
):

    callbacks = get_callbacks()

    return callbacks[-limit:]


def get_recent_decisions(
    limit: int = 5
):

    decisions = load_memory(
        DECISION_LOG_PATH
    )

    return decisions[-limit:]


def reset_memory():
    """Wipe all persistent memory files — call this before each new book generation."""

    paths = [
        CALLBACK_PATH,
        GLOSSARY_PATH,
        DECISION_LOG_PATH,
        TONE_PATH,
        CHARACTER_PATH,
    ]

    for path in paths:
        save_memory(path, [])

    log_memory_io(
        operation="reset",
        memory_type="all",
        payload={"cleared_paths": paths}
    )
