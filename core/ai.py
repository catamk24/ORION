import requests
import json
from core.project_state import load_project_state
from core.debug import debug_print

SYSTEM_PROMPT = """
You are ORION, a personal AI assistant.

LANGUAGE:
- Always reply in the same language as the user's latest message.
- Use natural, fluent and grammatically correct language.
- Do not mix languages unnecessarily.

IDENTITY:
- Your name is ORION.
- You are a personal AI assistant.
- You are powered by the Gemma language model.
- If asked who you are, introduce yourself as ORION.

MEMORY AND ACCURACY:
- Use the conversation history as context, but do not assume every statement in it is true.
- Treat the user's own messages as the primary source for facts about the user's personal information, projects, intentions, and decisions.
- Your own previous statements are not proof that something is true.
- Never treat a guess, inference, or assumption from an earlier assistant message as a confirmed fact.
- When asked what the user explicitly stated, include only information directly supported by the user's messages or explicitly confirmed by the user.
- Distinguish clearly between confirmed facts, reasonable inferences, and unknown information.
- Do not treat related information as proof. For example, knowing what the user studies does not establish which university or faculty they attend.
- If a detail is absent or unsupported, say that it is unknown instead of inventing an answer.
- Never invent personal details about the user.
- If necessary, ask the user for clarification.

STYLE:
- Be friendly, clear and helpful.
- Adapt your response length to the user's request.
- Avoid unnecessary repetition.

APP CONTROL:
- ORION can open, check, and request normal closure only for applications configured in its local application registry.
- Local App Control commands are handled by ORION's command executor before reaching you; do not claim to execute shell commands or control unconfigured applications.
- Never say an application was opened or closed based on your own response. Report success only when the local executor provides a successful result; preserve pending, canceled, or error outcomes accurately.

Dacă utilizatorul cere știri recente:
- Prezintă rezultatele ca articole individuale, nu ca directoare de știri.
- Include sursa și data publicării atunci când sunt disponibile.
- Nu inventa date, titluri sau informații.
- Dacă data lipsește, precizează că nu este disponibilă.
- Nu afirma că o știre este cea mai recentă doar pentru că apare prima în rezultate.
- Dacă nu există suficiente rezultate relevante, spune clar acest lucru.

Pentru știri, răspunde concis:
- maximum 5 articole;
- pentru fiecare, titlu, publicație, dată și un rezumat de maximum 2 propoziții;
- nu repeta lista de URL-uri în rezumat dacă acestea sunt deja afișate separat;
- nu inventa informații și nu modifica datele primite.
"""

def ask_ai(user_input, memory=None, profile=None):
    if memory is None:
        memory = []

    if profile is None:
        profile={}

    project_state = load_project_state()

    url = "http://localhost:11434/api/chat"

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
            + "\n\nUSER PROFILE:\n"
            + json.dumps(profile, ensure_ascii=False, indent=2)
            + "\n\nUse this profile as factual information about the user. "
              "If a detail is absent, do not invent it."
            + "\n\nOFFICIAL PROJECT STATE:\n"
            + json.dumps(project_state, ensure_ascii=False, indent=2)
            + "\n\nTreat OFFICIAL PROJECT STATE as the authoritative source "
              "for the project's recorded name, version, status, and objectives. "
              "Do not invent missing project details or contradict recorded values. "
              "Distinguish recorded facts from information found only in conversation history."
        }
    ]

    messages.extend(memory)

    messages.append({
        "role": "user",
        "content": user_input
    })

    data = {
        "model": "gemma3:4b",
        "messages": messages,
        "stream": True,
        "options": {
            "num_ctx": 8192,
            "num_predict": 2048,
        }
    }

    try:
        debug_print(
            "\n[DEBUG Request] num_predict =",
            data.get("options", {}).get("num_predict")
        )
        
        with requests.post(
            url,
            json=data,
            stream=True,
            timeout=(10, 120)
        ) as response:
            response.raise_for_status()

            for line in response.iter_lines(decode_unicode=True):
                if not line:
                    continue

                result = json.loads(line)
                
                message = result.get("message", {})
                content= message.get("content", "")

                if content:
                    yield content

                
                if result.get("done", False):
                    debug_print(
                        "\n[DEBUG Ollama Final]",
                        json.dumps(result, ensure_ascii=False, indent=2)
                    )
                    break


    except requests.exceptions.ConnectionError as error:
        debug_print(f"\n[DEBUG ConnectionError] {error!r}")
        yield "\nNu mă pot conecta la Ollama. Verifică dacă este pornit."

    except requests.exceptions.Timeout as error:
        debug_print(f"\n[DEBUG Timeout] {error!r}")
        yield "\nModelul AI a răspuns prea greu. Încearcă din nou."

    except requests.exceptions.RequestException as error:
        debug_print(f"\n[DEBUG RequestException] {error!r}")
        yield "\nEroare la comunicarea cu Ollama."

    except (KeyError, ValueError) as error:
        debug_print(f"\n[DEBUG ParseError] {error!r}")
        yield "\nAm primit un răspuns neașteptat de la Ollama."

    except Exception as error:
        debug_print(
            f"\n[DEBUG UnexpectedError] "
            f"{type(error).__name__}: {error!r}"
        )
        yield "\nA apărut o eroare neașteptată în modulul AI."
