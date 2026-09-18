import datetime

def process_command(user_input):
    command = user_input.lower()

    if command == "salut":
        return "Salut! Cu ce te pot ajuta?"

    elif command == "ce faci":
        return "Sunt bine. Toate sistemele funcționează."

    elif command == "ce ora este":
        return datetime.datetime.now().strftime("%H:%M:%S")

    elif command == "ce data este":
        return datetime.datetime.now().strftime("%d/%m/%Y")

    elif command == "cine esti":
        return "Sunt ORION, asistentul tău AI."

    elif command == "ajutor":
        return "Comenzi disponibile: salut, ce faci, ce ora este, ce data este, cine esti, ajutor, exit."

    else:
        return None