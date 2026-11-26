# Test manual pentru vocea ORION

Aceste verificări nu au fost rulate în această sesiune. Pornește `D:\ORION\main.py` folosind mediul existent din `D:\ORION\.venv`, apoi:

1. Scrie `/voice`. Așteaptă inițializarea modelelor; dacă Whisper `small` lipsește, descărcarea este configurată în `D:\ORION\models\whisper`.
2. Spune o propoziție în română și fă pauză. Captura se încheie după aproximativ 0,6 secunde de liniște; timpul maxim al unei fraze este 25 secunde.
3. Spune: `ORION deschide Spotify și pornește melodia [titlu]`. ORION trebuie să confirme că a deschis căutarea Spotify. Alege manual piesa potrivită; pornirea redării nu este implementată/confirmată.
4. Spune `mod tastatura` pentru a reveni la tastatură și `exit` pentru a ieși.

Pentru acțiuni AI care modifică aplicații/fișiere, modul vocal refuză aprobarea implicită și cere schimbarea la tastatură, astfel încât microfonul să nu poată aproba accidental.
