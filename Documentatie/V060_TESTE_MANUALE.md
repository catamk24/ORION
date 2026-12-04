# ORION V0.6 — ghid de verificare manuală

Acest ghid separă verificările făcute în sesiunea utilizatorului de cele care încă trebuie parcurse. Pentru descrierea completă a arhitecturii și limitelor, vezi ORION_V0.6_Documentatie.md.

## Stare observată la 4 decembrie 2026

Utilizatorul a confirmat conversația Ollama, răspunsul local despre versiune, transcrierea Whisper, răspunsul vocal Piper și revenirea la tastatură. Comanda de fapt introdusă avea o cheie cu mai multe cuvinte, neacceptată de parserul local; răspunsul AI nu dovedește că faptul a fost salvat. Nu au fost încă verificate persistența după repornire, actualizarea profilului, noua rută Spotify sau remedierea suprapunerii Piper. Nu s-au rulat teste automate după modificările V0.6+.

## Lansare

În configurația utilizatorului, ORION pornește automat din mediul .venv. Folosește terminalul lansat de setup-ul existent. Dacă este nevoie de pornire manuală în PowerShell:

    Set-Location D:/ORION
    ./.venv/Scripts/python.exe ./main.py

## Verificări deja confirmate

1. Introdu „Ce versiune are ORION?”; răspuns observat: „Versiunea curentă este V0.6.0.”
2. Pune o întrebare simplă, de exemplu „Salut, spune-mi pe scurt ce poți face.”; răspunsul trebuie să vină de la Ollama fără HTTP 400 pentru tool calling.
3. Introdu /voice, așteaptă încărcarea Whisper/Piper și spune o propoziție; sesiunea transmisă a confirmat transcriere și răspuns vocal.
4. Spune mod tastatura; răspuns observat: „Modul tastatură activ.”

## Verificări rămase

### Memorie și profil

1. Introdu exact memoreaza culoare = mov. Parserul local acceptă o singură cheie ASCII fără spații; așteaptă confirmarea: Am salvat în profil și în memoria locală ORION: culoare = mov. Dacă primești doar un răspuns conversațional, comanda nu a fost executată local.
2. Închide ORION cu exit, apoi redeschide-l.
3. Întreabă Ce culoare am salvat? și verifică dacă faptul este recuperat din vault după repornire.
4. Verifică în vault-ul D:/ORION/date_utilizator/ORION_Obsidian_Memory notele din Conversations/, faptul din Memories/ și Personal/Profile.md.
5. Confirmă că memory.json și profile.json nu au fost modificate după migrare. Nu șterge .orion-legacy-imported din vault-ul activ.

### Spotify

1. Introdu „Caută pe Spotify Imagine Dragons”.
2. ORION trebuie să deschidă căutarea Spotify și să-ți ceară să alegi rezultatul potrivit.
3. Confirmă că ORION nu pretinde că redarea a început automat. Rutarea nouă nu a fost încă verificată manual.

### Voce și Piper

1. Introdu /voice; la prima utilizare, lasă modelul Whisper să se descarce în D:/ORION/models/whisper.
2. Spune o propoziție în română, apoi așteaptă transcrierea și răspunsul Piper.
3. Verifică dacă textul ORION și anunțurile vorbirii nu se mai amestecă în terminal.
4. Spune mod tastatura pentru revenire și exit pentru închidere.
5. Repetă cu mai multe distanțe, volume și zgomote de fundal; logul anterior conținea transcrieri probabil greșite.

### Web și vreme

1. Introdu „Caută pe internet roboți pentru jocul X și 0”.
2. Verifică dacă ORION prezintă rezultatele ca o căutare generală, include URL-uri și precizează când rezultatele sunt irelevante. Nu trebuie să le numească știri recente dacă nu ai cerut știri și rezultatele nu includ date care susțin afirmația.
3. Introdu „Vremea în Timișoara”; verifică dacă răspunsul include condiții, valori disponibile și sursa meteo.

## Limite cunoscute

- Ollama confirmă că modelul curent gemma3:4b nu suportă tool calling. agent_tools_enabled rămâne false; comenzile locale deterministe sunt disponibile separat.
- Spotify deschide căutarea; selecția și redarea sunt manuale.
- Clasificarea conversațiilor Obsidian folosește reguli lexicale și poate necesita mutarea notei.
- Avertismentele HF despre autentificare și symlinkuri nu au oprit încărcarea Whisper în sesiunea observată; fără symlinkuri cache-ul poate ocupa mai mult spațiu.
- File Control și App Control își păstrează ghidurile separate: FILE_CONTROL_TESTE_MANUALE.md și APP_CONTROL_TESTE_MANUALE.md.
