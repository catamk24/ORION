"""Small, explicit Spotify URI helper; never claims that playback started."""

import os
from urllib.parse import quote


def search_track(track: str) -> str:
    track = track.strip()
    if not track or len(track) > 160:
        return "Spune-mi titlul melodiei (maximum 160 de caractere)."
    try:
        os.startfile("spotify:search:" + quote(track, safe=""))
    except (OSError, AttributeError) as error:
        return f"Nu am putut deschide căutarea Spotify ({type(error).__name__})."
    return f"Am înțeles. Am deschis Spotify și am căutat «{track}». Alege rezultatul potrivit ca să pornească redarea."
