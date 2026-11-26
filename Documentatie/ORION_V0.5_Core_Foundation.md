# ORION V0.5 — Core Foundation

**Documentație tehnică**  
**Versiune:** V0.5.0–V0.5.4  
**Stare:** implementată în cod, în așteptarea validării runtime și manuale  
**Ultima actualizare:** 21 noiembrie 2026
**Not? de versiune:** document istoric V0.5; stocarea JSON descris? aici a fost ?nlocuit? ?n V0.6 de memoria principal? Obsidian.

## 1. Scop

V0.5 pune bazele unei arhitecturi modulare pentru ORION: motorul AI, orchestrarea agentului, uneltele, permisiunile și memoria sunt separate în module ORION. OpenJarvis este un reper arhitectural; ORION nu îl instalează și nu îl importă ca dependență. Identitatea, politica de acces și memoria rămân sub controlul ORION.

Documentația OpenJarvis descrie primitive separate pentru inteligență/model, engine, agent, tools, memory și learning. ORION preia separarea utilă pentru fundația curentă și amână catalogul avansat de modele, learning și traces până la o nevoie concretă: [OpenJarvis Architecture Overview](https://github.com/open-jarvis/OpenJarvis/blob/main/docs/architecture/overview.md), [Engine](https://github.com/open-jarvis/OpenJarvis/blob/main/docs/architecture/engine.md), [Agents](https://github.com/open-jarvis/OpenJarvis/blob/main/docs/architecture/agents.md), [Tools](https://github.com/open-jarvis/OpenJarvis/blob/main/docs/user-guide/tools.md), [Memory](https://github.com/open-jarvis/OpenJarvis/blob/main/docs/architecture/memory.md).

## 2. Arhitectură și responsabilități

```mermaid
flowchart TD
    U[Input tastatură sau voce] --> M[main.py]
    M --> C{Comandă ORION existentă?}
    C -->|Da| CMD[core.commands]
    C -->|Nu| AG[Agent Orchestrator]
    AG --> AI[AIBackend]
    AI --> OL[OllamaBackend]
    OL --> LLM[Ollama / gemma3:4b]
    AG --> TR[ToolRegistry / ToolExecutor]
    TR --> PM[PermissionManager]
    TR --> EX[Capabilități existente: App Control / File Control etc.]
    AG --> MEM[Memorie relevantă]
    MEM --> OBS[Vault Markdown pentru Obsidian]
    M --> JSON[Istoric conversație: memory.json]
```

| Primitive OpenJarvis | Implementare ORION | Rol |
|---|---|---|
| Engine | `core/ai_backend.py`, `core/ai_config.py`, `config/ai.json` | Contract provider-neutral și adaptorul Ollama. API-ul existent `ask_ai(...)` continuă să emită text incremental. |
| Agent | `core/agent_orchestrator.py` | Buclă secvențială de apelare a modelului și a uneltelor, limitată la cinci ture. |
| Tools | `core/tool_system.py`, `core/default_tools.py` | Scheme de unelte, validarea argumentelor, registry și adaptarea funcțiilor existente. |
| Security | `core/permission_system.py`, `config/permissions.json` | Allowlist pentru unelte read-only, aprobare per apel pentru operații cu efect și refuz implicit. |
| Memory | `core/memory_interface.py`, `core/memory.py`, `memory.json`, `config/memory.json` | Istoric conversațional compatibil cu formatul existent și memorie pe termen lung în Markdown. |
| Model / Intelligence | `config/ai.json` | Modelul și setările active sunt configurate local; nu există încă un catalog de modele sau rutare inteligentă. |
| Learning / traces | Amânat | Nu se colectează traces și nu se antrenează sau adaptează automat modelul. |

ORION folosește în prezent un contract sincron cu streaming, potrivit buclei terminale existente. Interfața providerului ascunde detaliile Ollama/NDJSON; un adaptor viitor poate fi adăugat fără a muta cod specific unui provider în `main.py` sau în dispatcher.

## 3. Fluxul unei cereri

1. `main.py` citește textul de la tastatură sau transcrierea vocală.
2. `core.commands.process_command` păstrează rutele deterministe existente: calculator, App Control, File Control, vreme, căutare web și alte comenzi deja implementate.
3. Cererile conversaționale care nu sunt preluate de dispatcher ajung la `run_agent`.
4. Agentul construiește cererea cu promptul ORION, profilul, starea proiectului, istoricul recent, notele Obsidian relevante și schemele uneltelor.
5. `AIBackend` transmite cererea către adaptorul configurat. În configurația actuală acesta este Ollama.
6. Răspunsul este afișat pe măsură ce vin fragmentele. Apelurile de unelte sunt validate și autorizate individual; agentul continuă conversația după rezultatele uneltelor.
7. Istoricul conversației se salvează în `memory.json`, păstrând fereastra existentă de 200 de mesaje.

## 4. Backend AI și streaming

Configurația curentă din `config/ai.json` folosește:

- provider: `ollama`;
- model: `gemma3:4b`;
- host: `http://localhost:11434`;
- timeout conectare: 10 secunde; timeout citire: 120 de secunde;
- `num_ctx`: 8192; `num_predict`: 2048; temperatură: 0.7.

`core/ai.py` păstrează API-ul generator `ask_ai(user_input, memory=None, profile=None)`. Erorile de conexiune, timeout, răspuns invalid și cerere HTTP respinsă sunt convertite în mesaje ORION. Detaliile erorilor HTTP ale backend-ului sunt acum afișate pentru diagnostic.

Pentru conversație, `main.py` folosește fluxul agentului, iar calea `ask_ai` rămâne disponibilă apelanților existenți, inclusiv rezumării rezultatelor web. Compatibilitatea reală cu Ollama și modelul instalat nu a fost verificată în această sesiune.

## 5. Unelte și securitate

Uneltele înregistrate în `core/default_tools.py` adaptează capabilități ORION existente, inclusiv calculator, stare proiect, memorie, vreme, căutare web, App Control și File Control. `ToolExecutor` verifică numele uneltei și argumentele înainte de execuție.

- Doar uneltele declarate read-only în `config/permissions.json` pot rula fără o aprobare suplimentară.
- Apelurile agentului cu efect asupra aplicațiilor sau fișierelor cer aprobare exactă `da` în terminal, pentru apelul curent.
- Shell-ul, comenzile arbitrare de sistem și execuția arbitrară Python sunt refuzate; nu sunt expuse ca unelte.
- Uneltele agentului rulează secvențial, cu limite de cinci apeluri per tură și zece apeluri totale per cerere.
- Ștergerea și înlocuirea fișierelor nu sunt unelte autonome. Ele rămân în fluxul File Control cu confirmările existente.
- App Control păstrează registrul local și regulile sale de lansare/închidere. File Control păstrează rădăcinile autorizate, protecția împotriva traversal/link-uri și confirmările pentru modificări sensibile.

Aceste controale pentru apelurile agentului nu înlocuiesc protecțiile executorilor App Control și File Control; ambele niveluri rămân active.

## 6. Memorie și Obsidian

ORION folosește două forme de memorie cu scopuri diferite:

1. **Istoric conversațional:** `D:\ORION\memory.json`, păstrat în formatul existent, cu până la 200 de mesaje.
2. **Memorie pe termen lung:** note Markdown compatibile cu Obsidian, în `D:\ORION\date_utilizator\ORION_Obsidian_Memory`.

Utilizatorul salvează explicit o informație cu forma `memoreaza cheie = valoare`. ORION actualizează profilul existent și scrie o notă Markdown. La cereri AI ulterioare, ORION face o căutare locală după cuvinte-cheie și include până la cinci rezultate relevante ca **context**, nu ca instrucțiuni. Conținutul notelor este tratat ca date neîncredere.

Nu se salvează automat fiecare mesaj și nu se migrează automat întregul istoric în vault. Căutarea este lexicală, nu semantică/vectorială. Vault-ul este folderul `D:\ORION\date_utilizator\ORION_Obsidian_Memory`, separat de instalarea aplicației Obsidian și inițializat cu o notă README. Deschide acest folder în Obsidian folosind **Open folder as vault**. Subfolderul `Memories` va apărea când ORION salvează prima notă.

## 7. Interacțiune vocală

`/voice` activează modul vocal și încarcă Whisper și Piper la prima folosire. Fiecare apel de ascultare înregistrează o fereastră fixă de 30 de secunde, apoi transcrie în română. Aceasta permite enunțuri mai lungi de 5 secunde, dar nu oprește înregistrarea automat când utilizatorul a terminat de vorbit.

Comenzile de revenire la tastatură includ `mod tastatura`, `modul tastatura`, `tastatura`, `treci la tastatura` și variantele de transcriere `mold tastatura` / `moldul tastatura`. Punctuația comună este eliminată înainte de potrivirea comenzilor.

## 8. Pornire și exemple

ORION nu trebuie pornit automat. Pentru pornire manuală din PowerShell:

```powershell
Set-Location D:\ORION
.\.venv\Scripts\python.exe .\main.py
```

Exemple pentru conversație:

```text
Explică pe scurt diferența dintre AI și machine learning.
calculeaza 125 * 8
memoreaza oras = Timisoara
Ce îți amintești despre orașul meu?
/voice
```

Pentru conversația cu modelul trebuie ca Ollama să fie disponibil la hostul din `config/ai.json`, iar modelul configurat să existe. În caz de respingere HTTP, ORION afișează detaliul întors de backend. Comenzile vocale pot fi afectate de calitatea transcrierii; revenirea la tastatură este disponibilă ca variantă de rezervă.

## 9. Fișiere cheie

| Fișier | Responsabilitate |
|---|---|
| `main.py` | Buclă terminal, rutare între comandă locală și agent, moduri tastatură/voce. |
| `core/ai.py` | Promptul ORION, compunerea contextului și API-ul de streaming compatibil. |
| `core/ai_backend.py` | Contract provider-neutral, tipuri de cereri/răspuns și adaptor Ollama. |
| `core/ai_config.py`, `config/ai.json` | Încărcarea și configurarea providerului și modelului. |
| `core/agent_orchestrator.py` | Bucla multi-turn limitată și apelarea uneltelor. |
| `core/tool_system.py`, `core/default_tools.py` | Schema, registry, validare și adaptori către capabilitățile ORION. |
| `core/permission_system.py`, `config/permissions.json` | Politica de autorizare a apelurilor agentului. |
| `core/memory_interface.py`, `config/memory.json` | Contractele de memorie, istoricul JSON și backend-ul Markdown. |
| `core/commands.py` | Dispatcher-ul existent pentru comenzi locale și funcții ORION. |
| `core/app_control.py`, `core/file_control.py` | Executorii existenți cu protecțiile lor specifice. |
| `whisper/voice_input.py`, `voice/voice.py` | Input vocal și sinteză vocală. |

## 10. Stare și validare

Codul V0.5 și corecțiile ulterioare sunt prezente în repository. Nu s-a adăugat OpenJarvis ca dependență și nu s-au instalat pachete sau modele pentru această etapă. ORION nu a fost pornit de agent și testele automate nu au fost rulate în această sesiune.

Înainte de a declara V0.5 validată, trebuie parcurse verificările din [V050_TESTE_MANUALE.md](V050_TESTE_MANUALE.md): compatibilitatea Ollama și streaming, o conversație vocală mai lungă de 5 secunde, recuperarea unei note Obsidian, aprobările pentru unelte și testele de regresie App Control/File Control.

