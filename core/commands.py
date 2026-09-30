
import datetime
import ast
import operator
import re
from core.profile import load_profile, update_profile

# Operatii matematice permise
OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def calculate(expression):
    """Calculeaza o expresie matematica in siguranta."""

    def evaluate(node):
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)):
                return node.value
            raise ValueError("Valoare invalida")

        elif isinstance(node, ast.BinOp):
            op = OPERATORS.get(type(node.op))

            if op is None:
                raise ValueError("Operator nepermis")

            left = evaluate(node.left)
            right = evaluate(node.right)

            if isinstance(node.op, ast.Pow) and abs(right) > 10:
                raise ValueError("Exponent prea mare")

            result = op(left, right)

            if abs(result) > 10**100:
                raise ValueError("Rezultat prea mare")

            return result

        elif isinstance(node, ast.UnaryOp):
            op = OPERATORS.get(type(node.op))

            if op is None:
                raise ValueError("Operator nepermis")

            return op(evaluate(node.operand))

        raise ValueError("Expresie invalida")

    tree = ast.parse(expression, mode="eval")
    return evaluate(tree.body)

def save_user_fact(user_input):
    """Salvează o informație explicită în profilul utilizatorului."""
    match = re.match(
        r"^memoreaza\s+([a-zA-Z_]+)\s*=\s*(.+)$",
        user_input.strip(),
        re.IGNORECASE
    )

    if not match:
        return None

    key = match.group(1).lower()
    value = match.group(2).strip()

    if not value:
        return "Spune-mi ce valoare vrei să memorez."

    profile = load_profile()
    update_profile(profile, key, value)

    return f"Am salvat în profil: {key} = {value}"

def process_command(user_input):
    command = user_input.lower().strip()

    profile_response = save_user_fact(user_input)

    if profile_response is not None:
        return profile_response
    
    if command == "salut":
        return "Salut! Cu ce te pot ajuta?"

    elif command == "ce faci":
        return "Sunt bine. Toate sistemele functioneaza."

    elif command in (
        "ce ora este",
        "cat este ora",
        "ce ora e",
        "cat e ora",
        "spune-mi ora",
        "what time is it",
):
        return datetime.datetime.now().strftime("%H:%M:%S")

    elif command in (
        "ce data este",
        "cat este data",
        "ce data e",
        "cat e data",
        "in ce data suntem",
        "what is the date",
):
        return datetime.datetime.now().strftime("%d/%m/%Y")

    elif command in ("cine esti", "who are you"):
        return "Sunt ORION, asistentul tau AI."

    elif command in ("ajutor", "help"):
        return (
            "Comenzi disponibile: salut, ce faci, ce ora este, "
            "ce data este, cine esti, ajutor, calculeaza, exit."
        )

    # Calculator
    elif command.startswith(("calculeaza ", "calculate ")):
        expression = command.split(" ", 1)[1]

    elif command.startswith("what is "):
        expression = command[8:].rstrip("? ")

    elif command.startswith("cat face "):
        expression = command[9:].rstrip("? ")

    else:
        return None

    # Normalizam simbolurile
    expression = expression.replace("×", "*").replace("÷", "/")

    try:
        result = calculate(expression)
        return str(result)

    except (ValueError, SyntaxError, ZeroDivisionError, OverflowError):
        return "Nu am putut calcula expresia. Verifica formatul."

