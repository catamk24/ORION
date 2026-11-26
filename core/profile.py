"""User profile stored as a readable note in the Obsidian vault."""
from core.memory_interface import get_memory


def load_profile():
    return get_memory().load_profile()


def save_profile(profile):
    get_memory().save_profile(profile)


def update_profile(profile, key, value):
    profile[key] = value
    save_profile(profile)
    return profile
