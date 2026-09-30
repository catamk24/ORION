
import json
from pathlib import Path

PROFILE_FILE = Path(__file__).resolve().parent.parent / "profile.json"


def load_profile():
    """Încarcă profilul personal al utilizatorului."""
    if not PROFILE_FILE.exists():
        return {}

    try:
        with open(PROFILE_FILE, "r", encoding="utf-8") as file:
            profile = json.load(file)

        if isinstance(profile, dict):
            return profile

        return {}

    except (json.JSONDecodeError, OSError):
        return {}


def save_profile(profile):
    """Salvează profilul personal."""
    with open(PROFILE_FILE, "w", encoding="utf-8") as file:
        json.dump(profile, file, ensure_ascii=False, indent=4)


def update_profile(profile, key, value):
    """Adaugă sau actualizează o informație confirmată."""
    profile[key] = value
    save_profile(profile)
    return profile