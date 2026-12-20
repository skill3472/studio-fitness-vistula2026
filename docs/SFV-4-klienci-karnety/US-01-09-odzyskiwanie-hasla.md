# US-01-09 Odzyskiwanie hasła

- **Epika:** [SFV-4](README.md)
- **Aktor:** Gość
- **Priorytet:** Should

## Historyjka

Jako klient, który nie pamięta hasła, chcę ustawić nowe hasło kodem z e-maila, aby znów zalogować się na swoje konto.

## Przebieg (decyzja PO sfv-23)

1. Na stronie logowania klient klika „Nie pamiętasz hasła?” i podaje e-mail.
2. Na ten e-mail przychodzi 6-cyfrowy kod autoryzacyjny.
3. Klient wkleja kod w formularzu na stronie.
4. Gdy kod jest poprawny, strona pokazuje pola „Nowe hasło” i „Powtórz nowe hasło”.
5. Po zapisaniu klient loguje się nowym hasłem.

## Kryteria akceptacji

| # | Sytuacja | Wynik |
| --- | --- | --- |
| 1 | Poprawny kod i poprawne nowe hasło | hasło zmienione, stare przestaje działać |
| 2 | E-mail, do którego nie ma konta | ten sam komunikat co dla istniejącego konta, e-mail nie jest wysyłany |
| 3 | Zły kod | odmowa: „Niepoprawny lub wygasły kod” |
| 4 | Kod starszy niż 15 minut | odmowa: „Niepoprawny lub wygasły kod” |
| 5 | Kod już użyty | odmowa: „Niepoprawny lub wygasły kod” |
| 6 | 5 błędnych prób | kod przestaje działać, trzeba poprosić o nowy |
| 7 | Prośba o nowy kod | poprzedni kod przestaje działać |
| 8 | Ponowna prośba w ciągu minuty | drugi e-mail nie jest wysyłany |
| 9 | Nowe hasło za krótkie albo hasła się różnią | odmowa jak przy rejestracji |

## Powiązane

Z9, BR-01-09, [US-01-01](US-01-01-rejestracja-klienta.md).
