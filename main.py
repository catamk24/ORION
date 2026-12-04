from core.commands import process_command
from core.agent_orchestrator import run_agent
from core.ai import ask_ai
from core.ai_config import load_ai_config
from core.memory import load_memory, add_message
from core.profile import load_profile
from whisper.voice_input import VoiceInput
import unicodedata
import re
from voice.voice import SentenceSpeaker, VoiceOutput
from core.debug import debug_print
from core.permission_system import PermissionRequest
import json

memory = load_memory()
profile = load_profile()

voice = None
voice_output = None
input_mode = "keyboard"


def approve_agent_action(request: PermissionRequest) -> bool:
    """Require an explicit one-time terminal approval for agent side effects."""
    if input_mode == "voice":
        print("ORION: Pentru siguranță, confirmă această acțiune în modul tastatură.")
        return False
    print("\nORION solicită aprobarea pentru o acțiune:")
    print(f"Unealtă: {request.tool_name}")
    print(f"Motiv: {request.reason}")
    print("Argumente:", json.dumps(request.arguments, ensure_ascii=False))
    print("Aprobarea se aplică numai acestei acțiuni.")
    answer = input("Aprobi? Scrie exact da sau nu: ").strip().casefold()
    return answer == "da"

print("Salut! Sunt ORION.")
print("Mod tastatura activ.")
print("Scrie /voice pentru a comuta la microfon.")
print("Scrie exit pentru a iesi.\n")


while True:
    try:
        # Alegem sursa de input
        if input_mode == "keyboard":
            user_input = input("Tu: ").strip()

        else:
            user_input = voice.listen().strip()
            print("Tu (voce):", user_input)

        if not user_input:
            continue

        normalized_input = "".join(
            c for c in unicodedata.normalize("NFD", user_input.lower().strip())
             if unicodedata.category(c) != "Mn"
        )
        normalized_input = re.sub(r"[,.;:!?]+", " ", normalized_input)
        normalized_input = " ".join(normalized_input.split())

        # Iesire
        if normalized_input in ["exit", "bye", "/bye"]:
            print("ORION: La revedere!")
            break

        # Comutare tastatura -> microfon
        if normalized_input == "/voice":
            if voice is None:
                print("ORION: Se incarca sistemul vocal...")
                voice = VoiceInput()

            if voice_output is None:
                print("ORION: Se incarca vocea...")
                voice_output = VoiceOutput()

            input_mode = "voice"
            print("ORION: Modul microfon activ.")
            continue

               # Comutare microfon -> tastatura
        keyboard_commands = [
            "mod tastatura",
            "mold tastatura",
            "moldul tastatura",
            "modul tastatura",
            "treci la tastatura",
            "tastatura",
            "opreste microfonul",
            "opreste ascultarea",
            "gata cu vocea",
            "revino la tastatura",
            "revenim la tastatura",
        ]

        if normalized_input in keyboard_commands or (
            "microfon" in normalized_input
            and ("opreste" in normalized_input or "preste" in normalized_input)
):
            input_mode = "keyboard"
            print("ORION: Modul tastatura activ.")
            continue

                # Procesare comenzi locale, cu streaming opțional
        streamed_parts = []

        def display_chunk(chunk):
            print(chunk, end="", flush=True)
            streamed_parts.append(chunk)

        print("ORION: ", end="", flush=True)

        response = process_command(
            user_input,
            on_chunk=display_chunk
        )
        if response is not None:
            if streamed_parts:
                print()
            else:
                print(response)

            if input_mode == "voice" and voice_output is not None:
                voice_output.speak(str(response))

            memory = add_message(memory, "user", user_input)
            memory = add_message(
                memory,
                "assistant",
                str(response)
            )
            profile = load_profile()

        else:
            memory = add_message(memory, "user", user_input)

            answer_parts = []
            sentence_speaker = (
                SentenceSpeaker(voice_output)
                if input_mode == "voice" and voice_output is not None
                else None
            )

            debug_print("\n[DEBUG Memory] Mesaje trimise către AI:")

            for msg in memory[:-1][-8:]:
                debug_print(
                    f"[{msg['role']}] "
                    f"{msg['content'][:150]!r}"
                )

            try:
                agent_tools_enabled = load_ai_config()["agent_tools_enabled"]
            except (OSError, TypeError, ValueError) as error:
                debug_print(f"[AI CONFIG] {type(error).__name__}: {error!r}")
                agent_tools_enabled = False

            if agent_tools_enabled:
                response_stream = run_agent(
                    user_input,
                    memory[:-1][-8:],
                    profile,
                    approval_callback=approve_agent_action,
                )
            else:
                response_stream = ask_ai(
                    user_input,
                    memory=memory[:-1][-8:],
                    profile=profile,
                )

            for chunk in response_stream:
                print(chunk, end="", flush=True)
                answer_parts.append(chunk)
                if sentence_speaker is not None:
                    sentence_speaker.feed(chunk)

            print()

            full_response = "".join(answer_parts)

            if sentence_speaker is not None:
                sentence_speaker.finish()

            memory = add_message(
                memory,
                "assistant",
                full_response
            )


    except KeyboardInterrupt:
        print("\nORION: Program oprit.")
        break
