
import requests
import json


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
- Use the conversation history as context.
- Distinguish between information the user explicitly provided
  and information you are merely guessing.
- Do not treat related information as proof.
- For example, knowing what the user studies does not mean
  you know which university or faculty they attend.
- If you do not know something, say so clearly.
- Never invent personal details about the user.
- If necessary, ask the user for clarification.

STYLE:
- Be friendly, clear and helpful.
- Adapt your response length to the user's request.
- Avoid unnecessary repetition.
"""

def ask_ai(user_input, memory=None, profile=None):
    if memory is None:
        memory = []

    if profile is None:
        profile={}

    url = "http://localhost:11434/api/chat"

    messages = [
    {
        "role": "system",
        "content": SYSTEM_PROMPT
        + "\n\nUSER PROFILE:\n"
        + json.dumps(profile, ensure_ascii=False, indent=2)
        + "\n\nUse this profile as factual information about the user. "
          "If a detail is absent, do not invent it."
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
    }

    try:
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
                    break

    except requests.exceptions.ConnectionError:
        yield "\nNu mă pot conecta la Ollama. Verifică dacă este pornit."

    except requests.exceptions.Timeout:
        yield "\nModelul AI a răspuns prea greu. Încearcă din nou."

    except requests.exceptions.RequestException as error:
        yield f"\nEroare la comunicarea cu Ollama: {error}"

    except (KeyError, ValueError):
        yield "\nAm primit un răspuns neașteptat de la Ollama."