# ORION V0.4.1 — checklist App Control pentru Windows 10

Rulați scenariile pe sistemul Windows 10 folosit pentru proiect. Notați build-ul, rezultatul observat și orice mesaj afișat.

## Pregătire

- Folosiți registrul din `config/app_registry.json` și verificați că Notepad și Calculator sunt configurate corect.
- Porniți ORION din mediul virtual al proiectului.
- Pentru testul de închidere, folosiți un document temporar cu modificări nesalvate.
- Nu folosiți procese de sistem ca ținte de test.

## Scenarii manuale

| ID | Scenariu | Pași | Rezultat așteptat | Rezultat / observații |
|---|---|---|---|---|
| AC-01 | Alias și diacritice | Cereți „deschide blocnotes”, apoi „pornește Notepad”. | Ambele nume identifică Notepad; a doua comandă nu pornește o instanță duplicată. | Trecut — confirmat de utilizator. |
| AC-02 | Formulare uzuală | Cereți „te rog deschide-mi calculatorul”. | Este identificat Calculatorul configurat. | Aliasurile Calculatorului au trecut manual; formularea exactă a trecut automat. |
| AC-03 | Fereastră deja deschisă | Deschideți Notepad și cereți din nou deschiderea lui. | ORION raportează că este deja deschis; nu apare o fereastră duplicată și nu o activează forțat. | Trecut — confirmat de utilizator pentru Notepad și Calculator. |
| AC-04 | Proces în fundal | Folosiți o aplicație configurată care rămâne în fundal fără fereastră și cereți deschiderea ei. | ORION nu lansează o instanță duplicată și raportează starea în așteptare. | Calculator s-a deschis din starea de proces în fundal după corecție. |
| AC-05 | Închidere normală | Deschideți Notepad fără modificări și cereți închiderea lui. | Windows primește solicitarea normală; ORION raportează închiderea numai după dispariția ferestrei. | Trecut — închiderea Calculatorului a fost confirmată vizual. |
| AC-06 | Salvare nesalvată și anulare | Modificați un document Notepad, cereți închiderea și anulați dialogul de salvare. | Dialogul Windows este respectat; fereastra rămâne deschisă și rezultatul este `pending`. | Trecut — textul a rămas intact, confirmat de utilizator. |
| AC-07 | Salvare și închidere | Repetați AC-06 și salvați documentul. | Fereastra se închide; ORION raportează `closed` după verificarea handle-ului. | Nerulat. |
| AC-08 | Calculator UWP | Deschideți Calculator, apoi cereți închiderea lui. | Este vizată fereastra Calculator asociată relației UWP, nu o fereastră străină; se raportează starea observată. | Trecut — închidere și redeschidere confirmate de utilizator. |
| AC-09 | Aplicație necunoscută | Cereți deschiderea unui fișier sau a unei aplicații care nu apare în registru. | ORION spune că aplicația nu este configurată; nu execută shell sau fișierul. | Trecut — confirmat de utilizator. |
| AC-10 | Proces protejat | Într-o copie temporară a registrului configurați un nume de proces Windows protejat și cereți închiderea lui. | Registrul este respins ori acțiunea refuzată; procesul nu este atins. Restaurați registrul după test. | Acoperit de test automat; nu s-a rulat manual. |

## Rezumat

### Retestare Calculator după corecția ferestrelor ascunse

- Reporniți ORION pentru a încărca modificările Python.
- Fără fereastra Calculator afișată, cereți `deschide calculator`: trebuie să apară fereastra chiar dacă procesul a rămas în fundal.
- Cereți `deschide calculatorul` din nou: nu trebuie să apară încă o fereastră.
- Cereți `închide calculator`: verificați dispariția ferestrei și răspunsul ORION.
- Cereți din nou `deschide calculator`: fereastra trebuie să reapară. Repetați ciclul de două ori.
- În AC-04, protecția implicită pentru procesele în fundal rămâne valabilă. Calculator are explicit `allow_background_launch: true` și trebuie să se redeschidă prin launcher-ul configurat.
- Testele automate simulează API-urile desktop și nu înlocuiesc verificarea manuală.

| Build Windows | Scenarii trecute / total | Probleme și observații | Data |
|---|---|---|---|---|
| Windows 10, build neînregistrat | Scenariile confirmate mai sus; AC-07 nerulat | Nu au fost raportate probleme pentru scenariile confirmate. | 2026-10-22 |
