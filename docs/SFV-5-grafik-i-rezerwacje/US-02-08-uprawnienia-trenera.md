# US-02-08 Uprawnienia trenera

- **Epika:** [SFV-5](README.md)
- **Aktor:** Admin
- **Priorytet:** Should
- **Decyzja PO:** SFV-62 (20.12.2026)

## Historyjka
Jako admin chcę nadawać i odbierać uprawnienia trenera z panelu, aby dodawać trenerów bez zmiany konfiguracji serwera.

## Zasady
- Trenerem zostaje istniejące konto klienta. Trener zakłada je sam (rejestracja) albo z pomocą recepcji.
- Konto ma jedną rolę naraz (sfv-4). Trener nie zapisuje się na zajęcia, a po odebraniu uprawnień znów jest zwykłym klientem.
- Konfiguracja serwera nie tworzy już kont trenerów. Trenerzy dodani wcześniej zostają trenerami.
- Zajęcia „zaplanowane” to takie, które nie są odwołane i jeszcze się nie skończyły (także trwające).

## Kryteria akceptacji
| # | Sytuacja | Wynik |
|---|---|---|
| 1 | Admin nadaje uprawnienia trenera klientowi | konto ma rolę trenera i pojawia się na liście trenerów |
| 2 | Admin dodaje zajęcia nowemu trenerowi | dozwolone |
| 3 | Admin odbiera uprawnienia trenerowi bez zaplanowanych zajęć | konto znów jest kontem klienta i znika z listy trenerów |
| 4 | Trener ma zaplanowane zajęcia | odmowa: „Trener ma zaplanowane zajęcia” |
| 5 | Po odebraniu uprawnień | minione i odwołane zajęcia zostają przypisane do tego trenera |
| 6 | Były trener ma ważny karnet | może zapisywać się na zajęcia jak każdy klient |
| 7 | Admin nadaje uprawnienia trenera kontu admina | odmowa: „Uprawnienia trenera można nadać tylko klientowi” |
| 8 | Klient ma aktywną rezerwację albo trening personalny, które się jeszcze nie skończyły | odmowa: „Klient ma zaplanowane zajęcia” |
| 9 | Klient lub trener próbuje nadać albo odebrać uprawnienia | odmowa (brak uprawnień) |
| 10 | Konto jest już trenerem | odmowa: „Użytkownik jest już trenerem” |

Kryterium #8 wynika z sfv-4: trener nie może mieć rezerwacji.

## Powiązane
Z7, BR-12, BR-13, [US-02-05](US-02-05-zarzadzanie-grafikiem.md), [US-02-07](US-02-07-lista-uczestnikow.md)
