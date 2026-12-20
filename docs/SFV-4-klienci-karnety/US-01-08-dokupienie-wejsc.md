# US-01-08 Dokupienie wejść

- **Epika:** [SFV-4](README.md)
- **Aktor:** Admin
- **Priorytet:** Should

## Historyjka

Jako admin chcę dodać klientowi dokupione wejścia, gdy skończyły się wejścia na jego karnecie, aby mógł dalej zapisywać się na zajęcia w tym okresie.

Decyzja PO sfv-7: klient płaci w recepcji ustaloną kwotę za każde wejście. Nie ma płatności online (sfv-8).

## Kryteria akceptacji

| # | Sytuacja | Wynik |
| --- | --- | --- |
| 1 | Karnet ilościowy ważny, 0 z 8 wejść, admin dodaje 3 wejścia | karnet ma „3 z 11”, klient może się zapisać |
| 2 | Cena wejścia jest ustalona | admin widzi kwotę do zapłaty (cena × liczba wejść), zapisaną przy dokupieniu |
| 3 | Karnet ma jeszcze wolne wejścia | odmowa: „Karnet ma jeszcze wolne wejścia” |
| 4 | Karnet czasowy | odmowa: „Karnet czasowy nie ma limitu wejść” |
| 5 | Karnet wygasł | odmowa: „Karnet wygasł” |
| 6 | Klient ma już nowy karnet na te same dni | odmowa: „Klient ma już karnet w tym okresie” |
| 7 | Liczba wejść mniejsza niż 1 | odmowa |
| 8 | Osoba bez roli admina | odmowa (brak uprawnień) |
| 9 | Klient z wykorzystanym karnetem | w „Mój karnet” widzi, że może dokupić wejścia w recepcji, i cenę wejścia |

## Do ustalenia z PO

Kwota za wejście i to, czy zależy od rodzaju karnetu. Teraz jest jedna cena z konfiguracji (`EXTRA_ENTRY_PRICE`).

## Powiązane

Z8, BR-01-08, [US-01-04](US-01-04-przypisywanie-karnetu.md), [US-01-05](US-01-05-moj-karnet.md).
