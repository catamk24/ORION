# ORION V0.6 — Memorie Obsidian, conversație și voce

**Versiune înregistrată:** V0.6.0
**Stare:** implementată; validată manual parțial în sesiunea utilizatorului din 4 decembrie 2026
**Actualizat:** 4 decembrie 2026

## 1. Scop și rezumat

V0.6 face din vault-ul Obsidian memoria durabilă principală a ORION. Conversațiile noi, faptele salvate explicit și profilul utilizatorului sunt păstrate ca Markdown local. Istoricul și profilul JSON vechi au fost importate o singură dată și rămân copii de rezervă; aplicația nu le mai folosește după crearea marcajului de import.

ORION folosește în continuare Ollama și modelul local gemma3:4b. În configurația curentă, conversațiile obișnuite sunt trimise fără scheme de unelte: Ollama a confirmat că gemma3:4b nu acceptă tool calling. Comenzile locale deterministe rămân disponibile. Agentul cu unelte este dezactivat implicit și poate fi activat doar pentru un model compatibil.

V0.6 păstrează arhitectura modulară: backend AI, dispatcher local, controlul aplicațiilor și fișierelor, memoria Obsidian, recunoașterea vocală și sinteza Piper au responsabilități separate. OpenJarvis nu este dependență a versiunii.

## 2. Arhitectura și fluxul unei cereri

    Input tastatură sau Whisper
      -> main.py -> core.commands.process_command
      -> comandă recunoscută: executor local
      -> altfel, agent_tools_enabled=false (implicit): ask_ai fără scheme de unelte
      -> altfel, doar pentru model compatibil: AgentOrchestrator și unelte allowlisted
      -> OllamaBackend -> Ollama / gemma3:4b
      -> memoria Obsidian păstrează conversațiile; Piper poate citi răspunsul

La pornire, core.memory încarcă ultimele mesaje din vault. Pentru fiecare tură, main.py verifică mai întâi dispatcherul local; cererile nepreluate ajung la ask_ai fără unelte în configurația implicită. Dacă utilizatorul activează vocea, Whisper produce textul de intrare, iar răspunsul poate fi citit de Piper.

Cererea AI conține promptul ORION, profilul, starea proiectului, până la opt mesaje recente și maximum cinci fragmente găsite lexical în notele relevante. Rezultatele de căutare, fișierele și notele sunt tratate ca date, nu ca instrucțiuni.

## 3. Backend AI și configurare

Setările sunt în config/ai.json:

| Câmp | Valoare curentă | Rol |
|---|---|---|
| provider | ollama | Backend-ul activ |
| model | gemma3:4b | Model local |
| host | http://localhost:11434 | Endpoint Ollama |
| connect_timeout_seconds | 10 | Timeout de conectare |
| read_timeout_seconds | 120 | Timeout de răspuns |
| temperature | 0.7 | Parametrul de generare |
| options.num_ctx | 8192 | Fereastra de context configurată |
| options.num_predict | 2048 | Limita de tokenuri generată |
| agent_tools_enabled | false | Dezactivează schemele de unelte pentru modelul implicit |

Diagnostic efectuat local: o cerere simplă către /api/chat fără unelte a primit HTTP 200; aceeași cerere cu schemele uneltelor ORION a fost respinsă cu gemma3:4b does not support tools. De aceea conversația standard nu atașează uneltele. Setarea agent_tools_enabled poate fi schimbată în true numai după ce este configurat un model care acceptă apeluri de unelte; acest flux nu este validat în sesiunea V0.6+.

## 4. Memoria Obsidian

Vault-ul implicit este D:/ORION/date_utilizator/ORION_Obsidian_Memory. Se poate configura o altă cale dedicată prin config/memory.json, dar ea trebuie să rămână în rădăcina autorizată date_utilizator.

Structura principală:

    ORION_Obsidian_Memory/
    ├── ORION-Memory-Home.md
    ├── Conversations/
    │   ├── conversations/
    │   ├── projects/
    │   └── personal/
    ├── Memories/
    └── Personal/
        └── Profile.md

- Fiecare mesaj nou al utilizatorului și al ORION este adăugat automat într-o notă zilnică Markdown.
- Categoria este aleasă prin reguli simple de cuvinte-cheie în română; conversațiile obișnuite sunt categoria implicită. Clasificarea poate fi corectată prin mutarea notei în Obsidian.
- Comanda locală acceptă o cheie ASCII formată dintr-un singur cuvânt, de exemplu memoreaza culoare = mov; aceasta creează o notă în Memories/ și actualizează profilul din Personal/Profile.md.
- La prima inițializare a vault-ului, importatorul copiază istoricul și profilul vechi dacă sunt disponibile, apoi scrie .orion-legacy-imported. În snapshotul V0.6 au fost importate 200 de mesaje și un profil cu patru câmpuri. Fișierele memory.json și profile.json rămân copii de rezervă.
- După import, ultimele 200 de mesaje sunt reconstruite din notele Markdown. Căutarea pe termen lung este lexicală și limitată, nu semantică.
- Transcripturile sunt text simplu pe discul local. Nu salva în conversație informații pe care nu dorești să le păstrezi.

## 5. Comenzi și funcții locale

Comenzile sunt rutate de core/commands.py înaintea conversației AI. Exemple actuale:

| Comandă | Rezultat așteptat |
|---|---|
| Ce versiune are ORION? | Citește local project_state.json; în snapshotul curent răspunde „Versiunea curentă este V0.6.0.” |
| memoreaza culoare = mov | Salvează faptul explicit în vault și actualizează profilul; răspunsul local trebuie să confirme salvarea |
| Caută pe internet roboți pentru jocul X și 0 | Caută pe web și cere modelului un rezumat al rezultatelor, cu surse/URL-uri când sunt disponibile |
| Vremea în Timișoara | Cere condițiile meteo prin ruta Open-Meteo |
| Deschide Notepad | Folosește App Control și registrul local; rezultatul executorului indică dacă cererea de lansare a reușit |
| Caută pe Spotify Imagine Dragons | Deschide căutarea Spotify și cere utilizatorului să aleagă rezultatul potrivit; nu pornește automat redarea |
| /voice | Încarcă Whisper și Piper la prima folosire și activează microfonul |
| mod tastatura | Revine la intrarea de la tastatură |
| exit | Închide bucla ORION |

App Control este limitat la aplicațiile din config/app_registry.json. File Control este limitat la rădăcinile din config/file_access.json; operațiile de înlocuire și ștergere păstrează confirmările existente. Comenzile agentului sunt o funcție separată, dezactivată implicit pentru gemma3:4b.

## 6. Interacțiunea vocală

Whisper folosește modelul small, CPU și precizie int8, cu limba de transcriere setată la română. Cache-ul de descărcare este în D:/ORION/models/whisper. Înregistrarea se oprește după aproximativ 0,6 secunde de liniște; durata maximă implicită a unei fraze este 25 de secunde, iar timpul maxim de așteptare pentru începerea vorbirii este 30 de secunde.

Piper încarcă voice/models/ro_RO-lili-high.onnx și citește răspunsul în fragmente pe propoziții, în timp ce textul continuă să fie generat. În follow-up-ul V0.6+, propozițiile Piper nu mai sunt afișate separat în terminal în timpul fluxului de text, pentru a evita suprapunerea observată în log.

La prima descărcare pot apărea avertismente Hugging Face despre lipsa HF_TOKEN și lipsa suportului symlink în Windows. Acestea nu au oprit sesiunea din log: modelul s-a încărcat, ORION a transcris vorbirea, Piper a redat răspunsul, iar mod tastatura a revenit la tastare. Cache-ul poate ocupa mai mult spațiu fără symlinkuri. Sesiunea a conținut și transcrieri probabil greșite („Nu-mi duc!”, „E total regular”); acuratețea în condiții diferite rămâne de evaluat.

## 7. Spotify, web și limite

Spotify folosește URI-ul spotify:search: pentru a deschide rezultatele. Utilizatorul selectează manual piesa; ORION nu confirmă și nu inițiază redarea automată.

Căutarea web folosește furnizorul DDGS și rezumarea Ollama. Rezultatele depind de furnizor și pot fi irelevante. Promptul actual cere să nu numească o căutare generală „știri recente”, să includă URL-ul furnizat, să folosească domeniul când lipsește numele publicației și să spună când rezultatele nu răspund întrebării. Aceste ajustări nu au fost încă verificate într-o sesiune nouă.

ORION nu învață automat din conversații, nu are acces nelimitat la calculator și nu execută shell sau Python arbitrar. App Control, File Control și aprobările agentului au limite proprii. gemma3:4b nu poate apela unelte prin Ollama; agent_tools_enabled este false implicit.

## 8. Verificare și stare

### Confirmat în sesiunea utilizatorului din 4 decembrie 2026

- Conversația obișnuită a primit răspuns de la Ollama după dezactivarea schemelor de unelte.
- Întrebarea „Ce versiune are ORION?” a primit răspuns local cu V0.6.0.
- Fraza din log pentru faptul cu mai multe cuvinte nu a fost recunoscută de parserul local; răspunsul natural al AI nu confirmă salvarea. Memoria explicită nu este validată de acea sesiune.
- /voice a încărcat Whisper și Piper; Whisper a transcris mai multe enunțuri, Piper a rostit răspunsuri, iar mod tastatura a revenit la tastare.
- Cererea deschide notepad a raportat că a trimis cererea de lansare; logul nu confirmă separat fereastra Notepad.
- Căutarea web și vremea au întors rezultate, însă prima căutare a avut rezultate parțial nerelevante și prezentarea ei a numit-o greșit știri recente.

### Încă de verificat

- Căutarea Spotify după noua rută Caută pe Spotify Imagine Dragons.
- Salvarea explicită folosind forma acceptată memoreaza culoare = mov; regăsirea după repornire, clasificarea notelor și actualizările profilului.
- Eliminarea suprapunerii de text în terminal după modificarea Piper și noua formulare a capabilităților/căutării web.
- Acuratețea Whisper în mai multe condiții de vorbire.
- Testele automate complete nu au fost rulate pentru follow-up-ul V0.6+.

Pentru pașii manuali detaliați, folosește V060_TESTE_MANUALE.md. Starea oficială înregistrată rămâne V0.6.0, implemented_pending_validation; verificările parțiale de mai sus nu marchează toate obiectivele V0.6 drept complete.

## 9. Fișiere și referințe

| Fișier | Rol |
|---|---|
| main.py | Bucla aplicației, rutarea locală/AI și comutarea tastatură/voce |
| core/commands.py | Comenzi deterministe, vreme, căutare web, App Control și File Control |
| core/ai.py, core/ai_backend.py, core/ai_config.py | Prompt, context, streaming și backend Ollama |
| core/memory_interface.py, core/memory.py, core/profile.py | Memorie Markdown și profil |
| core/agent_orchestrator.py, core/tool_system.py, core/permission_system.py | Apeluri de unelte configurabile și autorizare |
| whisper/voice_input.py, voice/voice.py | Captură/transcriere și sinteză vocală |
| config/ai.json, config/memory.json, config/permissions.json | Setări AI, vault și accesul agentului |
| Documentatie/ROADMAP.md | Starea obiectivelor și a validării |
| Documentatie/DECISIONS.md | Deciziile arhitecturale acceptate |
