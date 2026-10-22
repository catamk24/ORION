# ORION V0.4.2 — File Control: testare manuală

Acest ghid descrie comenzile verificate în `core/file_control.py` și în testele de integrare. Căile de mai jos folosesc singurul director permis inițial: `D:\ORION\date_utilizator`. Pentru toate exemplele de ștergere și înlocuire, folosește doar elementele de test create în `V042-demo`.

## Pornire și teste automate

În PowerShell:

```powershell
Set-Location D:\ORION
.\.venv\Scripts\python.exe main.py
```

Rulează suita completă dintr-o a doua fereastră PowerShell:

```powershell
Set-Location D:\ORION
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Teste File Control separat:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_file_control.py" -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_commands_file_control.py" -v
```

La verificarea din 2026-10-22, suita completă a avut 70 teste reușite și unul omis, din 71 descoperite. Testul omis încearcă să creeze un symlink, operație interzisă de mediul respectiv.

## Descoperire și citire

1. **Listează fișiere și directoare**

   ```text
   Listează fișierele din "D:\ORION\date_utilizator"
   ```

   Răspuns așteptat: numărul elementelor și numele lor. Symlink-urile și junction-urile sunt marcate ca refuzate.

2. **Caută după nume, recursiv**

   ```text
   Caută fișierele cu idei în "D:\ORION\date_utilizator"
   ```

   Răspuns așteptat: căile fișierelor și folderelor al căror nume conține `idei`; rezultatele sunt limitate.

3. **Citește un fișier text**

   După crearea fișierului din pasul următor:

   ```text
   Citește fișierul "D:\ORION\date_utilizator\V042-demo\notițe\idei.txt"
   ```

   Răspuns așteptat: conținutul UTF-8. Fișierele binare, textul UTF-8 invalid sau fișierele mai mari decât limita configurată sunt refuzate.

## Creare și editare

1. **Creează un folder și subfolderul lui**

   ```text
   Creează folderul "D:\ORION\date_utilizator\V042-demo\notițe"
   ```

   Răspuns așteptat: confirmarea că directorul a fost creat. Părinții lipsă sunt creați în interiorul rădăcinii autorizate.

2. **Creează un fișier nou cu text**

   ```text
   Creează fișierul "D:\ORION\date_utilizator\V042-demo\notițe\idei.txt" cu textul "Prima linie."
   ```

   Răspuns așteptat: confirmarea creării. Dacă fișierul există deja, ORION refuză operația și păstrează conținutul.

3. **Adaugă text la un fișier**

   ```text
   Adaugă textul " A doua linie." la fișierul "D:\ORION\date_utilizator\V042-demo\notițe\idei.txt"
   ```

   Răspuns așteptat: confirmarea adăugării. Textul existent rămâne păstrat; fișierele care nu sunt UTF-8 nu sunt modificate.

4. **Înlocuiește textul existent**

   ```text
   Înlocuiește conținutul fișierului "D:\ORION\date_utilizator\V042-demo\notițe\idei.txt" cu "Text nou."
   ```

   ORION afișează ținta și cere o expresie de confirmare. Copiază exact textul generat de ORION, inclusiv codul aleator. Formatul este:

   ```text
   CONFIRMĂ ÎNLOCUIREA FIȘIERULUI D:\ORION\date_utilizator\V042-demo\notițe\idei.txt COD <codul afișat de ORION>
   ```

   Răspunsul așteptat după confirmarea exactă: confirmarea înlocuirii. „Da”, „okay” sau o țintă schimbată nu autorizează înlocuirea. Confirmarea expiră după 120 de secunde și se poate folosi o singură dată.

## Copiere, mutare și redenumire

Destinația trebuie să nu existe deja. Pentru comenzile cu două căi, pune fiecare cale între ghilimele.

1. **Copiază un fișier**

   ```text
   Copiază "D:\ORION\date_utilizator\V042-demo\notițe\idei.txt" în "D:\ORION\date_utilizator\V042-demo\idei-copie.txt"
   ```

   Așteptat: mesaj cu sursa și destinația; fișierul original rămâne.

2. **Copiază un folder recursiv**

   ```text
   Copiază "D:\ORION\date_utilizator\V042-demo\notițe" în "D:\ORION\date_utilizator\V042-demo\notițe-copie"
   ```

   Așteptat: folderul și conținutul copiate în destinația nouă, în limitele recursive configurate.

3. **Mută un fișier**

   ```text
   Mută "D:\ORION\date_utilizator\V042-demo\idei-copie.txt" în "D:\ORION\date_utilizator\V042-demo\idei-mutata.txt"
   ```

   Așteptat: mesaj cu sursa și destinația; fișierul apare la destinație.

4. **Mută un folder**

   ```text
   Mută "D:\ORION\date_utilizator\V042-demo\notițe-copie" în "D:\ORION\date_utilizator\V042-demo\notițe-mutata"
   ```

   Așteptat: mesaj cu sursa și destinația; folderul apare la destinație.

5. **Redenumește un fișier**

   ```text
   Redenumește "D:\ORION\date_utilizator\V042-demo\idei-mutata.txt" în "D:\ORION\date_utilizator\V042-demo\idei-final.txt"
   ```

   Așteptat: mesaj cu vechea și noua cale.

6. **Redenumește un folder**

   ```text
   Redenumește "D:\ORION\date_utilizator\V042-demo\notițe-mutata" în "D:\ORION\date_utilizator\V042-demo\notițe-finale"
   ```

   Așteptat: mesaj cu vechea și noua cale; conținutul folderului se păstrează.

## Ștergere și confirmare

Ștergerea normală cere previzualizare și confirmare explicită. ORION arată numele și calea completă; pentru folder arată și numărul de fișiere și subdirectoare. Nu răspunde doar „da”.

1. **Șterge fișierul de test**

   ```text
   Tu: Șterge fișierul "D:\ORION\date_utilizator\V042-demo\idei-final.txt"
   ORION: Previzualizare ... Țintă exactă: D:\ORION\date_utilizator\V042-demo\idei-final.txt
          Pentru autorizare, trimite exact: CONFIRMĂ ȘTERGEREA fișierul D:\ORION\date_utilizator\V042-demo\idei-final.txt COD <cod generat>
   Tu: [lipește exact expresia de confirmare afișată, cu codul real]
   ORION: Am mutat ținta în Coșul de reciclare: D:\ORION\date_utilizator\V042-demo\idei-final.txt.
   ```

   Calea exactă și codul diferă în funcție de ținta și cererea curentă. Folosește expresia afișată în sesiunea ta, nu șablonul cu `<cod generat>`. După aceea, confirmarea repetată este refuzată.

2. **Șterge recursiv folderul rămas pentru test**

   ```text
   Tu: Șterge folderul "D:\ORION\date_utilizator\V042-demo\notițe-finale"
   ORION: Previzualizare ... Țintă exactă: D:\ORION\date_utilizator\V042-demo\notițe-finale ... fișiere și subdirectoare ...
          Pentru autorizare, trimite exact: CONFIRMĂ ȘTERGEREA folderul D:\ORION\date_utilizator\V042-demo\notițe-finale COD <cod generat>
   Tu: [lipește exact expresia completă afișată de ORION]
   ORION: Am mutat ținta în Coșul de reciclare: D:\ORION\date_utilizator\V042-demo\notițe-finale.
   ```

   Numărul afișat depinde de conținutul rămas în folder. Dacă folderul se schimbă între previzualizare și confirmare, ORION anulează operația și cere o cerere nouă.

3. **Anulează o cerere**

   După o previzualizare, scrie `nu` sau `anulează`. Răspunsul așteptat este că toate confirmările în așteptare au fost anulate; ținta rămâne neatinsă.

4. **Ștergere definitivă**

   Este dezactivată implicit prin `allow_permanent_delete: false`. Pentru a o testa, oprește ORION, activează setarea numai pentru un fișier temporar de test, repornește ORION și cere:

   ```text
   Șterge definitiv fișierul "D:\ORION\date_utilizator\V042-demo\temporar.txt"
   ```

   ORION cere confirmarea distinctă `CONFIRMĂ ȘTERGEREA DEFINITIVĂ ... COD <cod generat>`. Confirmarea obișnuită nu este acceptată pentru această operație. După test, oprește ORION și setează înapoi `allow_permanent_delete` la `false`.

Testele automate folosesc fișiere temporare; ștergerea reală prin Windows Recycle Bin nu a fost verificată manual în această sesiune. Dacă Windows nu acceptă mutarea în Coșul de reciclare, ORION trebuie să raporteze eroarea și să nu șteargă definitiv.

## Limite curente

- Rădăcina activă este numai `D:\ORION\date_utilizator`; Desktop, Documents și Downloads nu sunt autorizate automat.
- ORION blochează modificările în repository în afara directorului de date.
- Căutarea este după numele fișierelor/directoarelor, nu în conținutul lor.
- Confirmările sunt valabile numai în procesul ORION curent și expiră după 120 de secunde.
- Deschiderea folderelor în Explorer nu este implementată. Nici comenzile libere interpretate de AI nu pot autoriza operații de fișiere.
- Confirmările sunt rutate în cod, dar transcrierea vocală a căii și codului aleator nu a fost validată. Pentru teste de ștergere folosește tastatura și copiază exact fraza afișată.

## Ce este implementat și ce rămâne pentru viitor

Comenzile din secțiunile de mai sus sunt rutate de `core/commands.py` și acoperite de teste automate. Ștergerea definitivă este implementată, dar configurată `false` implicit și necesită activare deliberată înaintea testului. Deschiderea folderelor în Explorer, căutarea în conținutul fișierelor, accesul la Desktop/Documents/Downloads și interpretarea liberă a intențiilor prin AI nu sunt implementate în această versiune.
