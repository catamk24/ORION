
import requests

def ask_ai(user_input):
    url = "http://localhost:11434/api/chat"

    data = {
        "model": "qwen2.5:3b",
        "messages": [
            {"role": "user", "content": user_input}
        ],
        "stream": False
    }

    try:
        response = requests.post(url, json=data, timeout=120)
        response.raise_for_status()

        result = response.json()
        return result["message"]["content"]

    except requests.exceptions.ConnectionError:
        return "Nu mă pot conecta la Ollama. Verifică dacă este pornit."

    except requests.exceptions.Timeout:
        return "Modelul AI a răspuns prea greu. Încearcă din nou."

    except requests.exceptions.RequestException as error:
        return f"A apărut o eroare la comunicarea cu Ollama: {error}"

    except (KeyError, ValueError):
        return "Am primit un răspuns neașteptat de la Ollama."