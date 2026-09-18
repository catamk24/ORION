
from core.commands import process_command
from core.ai import ask_ai

print("Salut! Sunt ORION.")

while True:
    user_input = input("Tu: ").strip()

    if user_input.lower() in ["exit", "bye", "/bye"]:
        print("ORION: La revedere!")
        break

    response = process_command(user_input)

    if response is not None:
        print("ORION:", response)
    else:
        response = ask_ai(user_input)
        print("ORION:", response)