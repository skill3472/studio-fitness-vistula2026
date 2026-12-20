# US-02-06 Odwołanie zajęć

- **Epika:** [SFV-5](README.md)
- **Aktor:** Admin
- **Priorytet:** Should

## Historyjka
Jako admin chcę odwołać zajęcia, aby zapisani klienci wiedzieli, że zajęcia się nie odbędą, i odzyskali wejścia.

## Kryteria akceptacji
| # | Sytuacja | Wynik |
|---|---|---|
| 1 | Odwołanie zajęć z zapisanymi | wszystkie Aktywne rezerwacje zmieniają status na **Odwołana**, wejścia wracają |
| 2 | Odwołanie zajęć bez zapisanych | termin oznaczony jako odwołany |
| 3 | Po odwołaniu | termin zostaje w grafiku z oznaczeniem „Odwołane”, zapis niemożliwy |
| 4 | Odwołanie zajęć, które już się zaczęły lub minęły | odmowa |
| 5 | Ponowne odwołanie już odwołanych zajęć | odmowa (nic się nie zmienia) |
| 6 | Odwołanie zajęć z zapisanymi (sfv-16) | każdy zapisany klient dostaje e-mail z nazwą, datą, godziną, trenerem i salą |
| 7 | Odwołanie treningu personalnego, na który klient jeszcze się nie zapisał | ten klient też dostaje e-mail |
| 8 | Wysyłka e-maili nie działa | zajęcia i tak są odwołane, błąd trafia do logu |

## Powiązane
BR-05, BR-08, BR-10, [US-02-05](US-02-05-zarzadzanie-grafikiem.md), [US-02-04](US-02-04-moje-rezerwacje.md)
