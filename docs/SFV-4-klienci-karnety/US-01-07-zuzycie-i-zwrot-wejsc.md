# US-01-07 Zużycie i zwrot wejść

- **Epika:** [SFV-4](README.md)
- **Aktor:** Klient, Admin
- **Priorytet:** Must

## Historyjka

Jako system chcę odejmować wejście po zapisie i oddawać je po dozwolonym anulowaniu, aby stan karnetu był poprawny.

## Kryteria akceptacji

| # | Sytuacja | Wynik |
| --- | --- | --- |
| 1 | Udany zapis klienta z karnetem ilościowym (5 wejść) | rezerwacja aktywna, zostają 4 wejścia |
| 2 | Udany zapis klienta z karnetem czasowym | rezerwacja aktywna, brak odejmowania wejść |
| 3 | Zapis się nie udał, np. brak miejsca | liczba wejść się nie zmienia |
| 4 | Klient anuluje rezerwację co najmniej 12 h przed zajęciami | rezerwacja anulowana, zużyte wejście wraca |
| 5 | Admin anuluje rezerwację co najmniej 12 h przed zajęciami | zużyte wejście wraca |
| 5a | Admin anuluje rezerwację mniej niż 12 h przed zajęciami (sfv-15) | wejście **nie wraca**, chyba że admin zaznaczy wyjątek |
| 6 | Admin odwołuje całe zajęcia przed rozpoczęciem | wejścia wracają wszystkim z aktywnymi rezerwacjami ilościowymi |
| 7 | Ta sama rezerwacja została już rozliczona | ponowne żądanie nie odejmuje ani nie zwraca wejścia drugi raz |
| 8 | Karnet na grudzień jest wykorzystany, a klient ma już karnet na styczeń (sfv-7) | zapis na zajęcia w grudniu: „Brak wolnych wejść na karnecie”; na zajęcia w styczniu: wejście ze styczniowego karnetu |

## Powiązane

BR-01-06, BR-01-07, SFV-5 / US-02-02, US-02-03, US-02-06.

