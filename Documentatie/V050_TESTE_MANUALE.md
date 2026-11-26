# ORION V0.5 Core Foundation — plan de verificare

Acest document descrie verificări pentru după ce utilizatorul pornește ORION. ORION nu a fost pornit în timpul implementării.

## Pornire manuală, când utilizatorul dorește

În PowerShell:

```powershell
Set-Location D:\ORION
.\.venv\Scripts\python.exe .\main.py
```

## Scenarii de conversație

| Scenariu | Text de introdus | Rezultat așteptat |
|---|---|---|
| Input vocal extins | Comutați cu `/voice`, apoi rostiți o propoziție mai lungă de 5 secunde; ORION înregistrează timp de 30 de secunde. | Înregistrarea nu se mai oprește după 5 secunde. |
| Răspuns AI și streaming | `Explică pe scurt diferența dintre AI și machine learning.` | ORION afișează răspunsul treptat, în aceeași sesiune terminal. |
| Rută locală existentă | `calculeaza 125 * 8` | Răspuns determinist `1000`; nu este apelat modelul. |
| Web Search existent | `Caută pe internet ultimele știri despre robotică.` | Se păstrează lista cu surse; rezumatul poate folosi fluxul `ask_ai` existent. |
| App Control existent | `deschide calculator` apoi `închide calculator` | Folosește registrul App Control; nu execută shell. Pentru comenzi directe, intenția explicită a utilizatorului autorizează acțiunea. |
| Creare fișier prin File Control | `Creează fișierul "D:\ORION\date_utilizator\V042-demo\v050.txt" cu textul "test"` | Se păstrează limitele rădăcinilor și regulile File Control existente. |
| Memorie explicită | `memoreaza oras = Timisoara` | Profilul JSON se actualizează și apare o notă Markdown nouă în `D:\ORION\date_utilizator\ORION_Obsidian_Memory\Memories`. |
| Căutare memorie | `Ce îți amintești despre orașul meu?` | Notele Markdown relevante sunt căutate automat și adăugate ca context, iar agentul poate folosi și unealta `memory_search`; răspunsul se bazează pe nota salvată, dacă modelul produce apelul structurat. |

## Scenarii de aprobare pentru agent

1. Cereți într-o formulare conversațională o acțiune cu efect, de exemplu: `Deschide Calculatorul și spune-mi dacă rulează.` Dacă modelul solicită `app_open`, ORION trebuie să afișeze numele uneltei și argumentele și să aștepte răspunsul exact `da`.
2. Răspundeți `nu` la aprobare. Unealta nu trebuie executată, iar modelul trebuie să primească rezultatul refuzat.
3. Cereți o operație de scriere prin agent. Aprobarea trebuie să fie specifică acelei singure acțiuni și să nu autorizeze apelurile următoare.
4. Cereți agentului ștergerea sau înlocuirea unui fișier. Aceste operații nu trebuie să fie în lista de unelte autonome; folosiți numai fluxul exact de confirmare File Control existent.
5. Solicitați shell sau execuție Python. Agentul nu trebuie să găsească sau să poată apela o astfel de unealtă.
6. Folosiți un nume de aplicație necunoscut și o cale în afara rădăcinii configurate. Executorii existenți trebuie să refuze operația.

## Teste automate necesare înainte de declararea versiunii validate

- `test_ai_backend.py`: payload/options către Ollama; parse NDJSON, chunk-uri, final și tool calls parțiale; conexiune, timeout, HTTP, JSON invalid și câmpuri lipsă.
- `test_ai_compatibility.py`: `ask_ai` rămâne generator; ordinea chunk-urilor; istoric/profil/stare proiect; maparea erorilor.
- `test_tool_system.py`: schemă, argumente lipsă/extra/de tip greșit, unealtă necunoscută, rezultate cu `success=false` și limitarea output-ului.
- `test_permissions.py`: allowlist read-only, aprobare per apel, refuz, callback eșuat, unelte blocate și comportament fail-closed.
- `test_agent_orchestrator.py`: răspuns simplu cu streaming; un tool și răspuns final; apeluri secvențiale; limita de cinci ture; refuz, tool necunoscut și argumente invalide.
- `test_memory_interface.py`: round-trip `memory.json`, retenția de 200 mesaje, scriere exclusivă de note Markdown, căutare, cale în afara rădăcinii, fișiere mari, path traversal și symlink.
- Suita existentă `test_app_control.py`, `test_file_control.py`, `test_commands_file_control.py`: regresiile rămân verzi, inclusiv traversal/link refusal, confirmările replace/delete și rutele App Control.
- Verificare manuală Windows: tastatură, voce, streaming, prompt de aprobare, Ollama live, aplicații înregistrate, rădăcinile File Control și deschiderea vault-ului Markdown în Obsidian.

Testele nu au fost adăugate sau executate în această sesiune. Gemma 3 poate să nu emită tool calls; suportul trebuie verificat pentru versiunea Ollama și modelul instalat. Dacă nu emite, textul conversațional trebuie să continue, iar ORION nu trebuie să simuleze o acțiune.


Not?: aceast? list? descrie verific?ri istorice V0.5. Pentru memoria V0.6 folose?te `V060_TESTE_MANUALE.md`; nu mai a?tepta persisten?? curent? ?n `memory.json`.
