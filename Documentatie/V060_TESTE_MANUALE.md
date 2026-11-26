# ORION V0.6 - manual verification guide

V0.6 moves permanent conversation and profile memory to the Obsidian vault. These steps have not been run by the implementation agent; they are for the next manual validation on the project machine.

## Start ORION

Open PowerShell:

```powershell
Set-Location D:\ORION
.\.venv\Scripts\python.exe .\main.py
```

## Existing migration status

V0.6 has already imported the current project data into the configured vault: 200 legacy conversation messages and a profile with 4 fields. The `.orion-legacy-imported` marker records completion. The original JSON files remain in place as backups. Legacy messages had no saved timestamps, so imported notes use the migration date.

1. Open `D:\ORION\date_utilizator\ORION_Obsidian_Memory` in Obsidian with **Open folder as vault**.
2. Confirm `ORION-Memory-Home.md`, category indexes, `Personal/Profile.md`, and `.orion-legacy-imported` exist.
3. Start ORION, exit, and confirm the existing categorized notes remain in place without duplicate import. Do not delete the marker in this vault.
4. To re-test a first-run import, use a separate isolated copy of the project and vault; do not clear the production marker.

## New conversations and categories

Enter these as separate turns:

```text
Salut, ce faci?
Vreau sa continuam proiectul ORION pentru robotica.
Memoreaza oras = Timisoara
```

Expected:

- Both user and ORION replies are appended to a daily note in `Conversations/conversations` or `Conversations/projects`, based on Romanian keyword rules.
- The explicit memory command also creates a note in `Memories/` and updates `Personal/Profile.md`.
- `Conversations/conversations/index.md` and `Conversations/projects/index.md` link to daily notes.
- If a category is wrong, move that day's note to the correct category folder in Obsidian. New automatic classification is keyword-based, not AI-based.

## Persistence and retrieval

1. Exit and restart ORION.
2. Ask: `Ce oras am salvat?` The profile/note should be available as context or via the agent's memory search tool.
3. Ask a specific question about the ORION robotics discussion. The relevant categorized transcript should appear in retrieved memory context when matching terms are present.
4. Inspect the vault to verify the full messages remain readable in Markdown.
5. Confirm no new `memory.json` or `profile.json` content was written. The originals remain legacy backups.

## Boundaries

- The Markdown vault is the permanent archive; only the latest 200 messages are loaded into the immediate conversation context. Older notes remain searchable.
- Search is lexical keyword matching, not semantic/vector search. It can miss paraphrases that share no keywords.
- Every user and assistant turn is saved automatically as plaintext. Do not use this mode if you do not want the conversation retained in the local vault.
- Existing voice, Piper, App Control, File Control, weather and web routes should be manually regression-checked separately using their existing checklists.
- Spotify only opens a search; selecting and playing a track is not implemented.
- OpenJarvis is outside V0.6. Ollama remains the configured backend.
