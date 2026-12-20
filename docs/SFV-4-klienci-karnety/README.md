# SFV-4 Klienci i karnety

**Cel:** Klient może utworzyć konto, sprawdzić swój karnet oraz liczbę pozostałych wejść. Admin (recepcja) zarządza klientami, rodzajami karnetów i przypisaniem karnetów. System pilnuje ważności karnetu i prawidłowo rozlicza wejścia podczas rezerwacji zajęć z SFV-5.

## Aktorzy

- **Gość (niezalogowany):** może się zarejestrować, zalogować i odzyskać hasło; nie widzi danych klientów ani ich karnetów.
- **Klient:** widzi swój profil, rodzaje karnetów, własny karnet i dostępne wejścia. Zapisuje się na zajęcia w SFV-5.
- **Admin (recepcja):** przegląda konta klientów, przypisuje im karnety i dodaje dokupione wejścia. Rodzaje karnetów są wpisane na starcie (Z7).
- **System rezerwacji (SFV-5):** sprawdza karnet przy zapisie oraz zleca zużycie lub zwrot wejścia.

## Pojęcia

| Pojęcie | Znaczenie | Przykład |
| --- | --- | --- |
| Klient | osoba z kontem w studiu | Jan Kowalski |
| Karnet ilościowy | karnet z ustaloną liczbą wejść | 8 wejść |
| Karnet czasowy | karnet bez limitu wejść w okresie ważności | 30 dni |
| Karnet klienta | rodzaj karnetu przypisany konkretnej osobie | karnet Jana, ważny do 30.11 |

## Założenia

| Nr | Założenie |
| --- | --- |
| Z1 | Są dwa rodzaje karnetów: **ilościowy** (np. 8 wejść) i **czasowy** (np. miesiąc bez limitu). Jak w Z1 SFV-5. |
| Z2 | Karnety przypisuje klientom **admin**. Nie robimy zakupów ani płatności online (decyzja PO sfv-8). |
| Z3 | Jeden karnet w **jednym okresie rozliczeniowym**. Karnet na kolejny okres można przypisać z wyprzedzeniem, ale działa dopiero od swojej daty początku (sfv-7, sfv-10). Jak w Z6 SFV-5. |
| Z4 | Karnet ma datę początku i końca ważności. Musi obejmować **dzień wybranych zajęć**. |
| Z5 | Udany zapis **od razu zużywa 1 wejście** z karnetu ilościowego; czasowy nie ma licznika. Jak w Z2 SFV-5. |
| Z6 | Dozwolone anulowanie rezerwacji lub odwołanie zajęć zwraca zużyte wejście zgodnie z SFV-5. |
| Z7 | Logowanie i role są wspólne dla całego systemu; rodzaje karnetów są wprowadzone na starcie (bez panelu do edycji oferty, sfv-9). Uprawnienia trenera nadaje admin w panelu (SFV-62, zastępuje sfv-21). |
| Z8 | Gdy w karnecie ilościowym skończą się wejścia, klient może dokupić wejścia w recepcji za ustaloną kwotę (sfv-7). |
| Z9 | Jedyne e-maile w wersji 1 to kod do zmiany hasła (sfv-23) i powiadomienie o odwołanych zajęciach z SFV-5 (sfv-16). |

## Reguły biznesowe

| Nr | Reguła |
| --- | --- |
| BR-01-01 | Jeden adres e-mail może mieć tylko jedno konto klienta. |
| BR-01-02 | Tylko admin przypisuje karnet klientowi. |
| BR-01-03 | Okresy ważności karnetów klienta nie mogą się nakładać. Karnet wykorzystany (0 wejść) albo wygasły nie blokuje nowego. |
| BR-01-04 | Zapis wymaga karnetu ważnego w dniu zajęć. |
| BR-01-05 | Karnet ilościowy musi mieć co najmniej 1 wolne wejście. |
| BR-01-06 | Udana rezerwacja zużywa dokładnie 1 wejście ilościowe; dla karnetu czasowego niczego nie odejmuje. |
| BR-01-07 | Po dozwolonym anulowaniu lub odwołaniu zajęć wejście wraca **tylko raz**, jeśli wcześniej zostało zużyte. |
| BR-01-08 | Wejścia dokupuje się tylko do wykorzystanego (0 wejść) i ważnego karnetu ilościowego. |
| BR-01-09 | Kod do zmiany hasła działa raz, przez 15 minut i najwyżej przez 5 błędnych prób. |

## Historyjki użytkownika

| ID | Historyjka | Aktor | Priorytet |
| --- | --- | --- | --- |
| [US-01-01](US-01-01-rejestracja-klienta.md) | Rejestracja klienta | Gość | Must |
| [US-01-02](US-01-02-moje-dane.md) | Moje dane | Klient | Should |
| [US-01-03](US-01-03-rodzaje-karnetow.md) | Rodzaje karnetów | Klient | Must |
| [US-01-04](US-01-04-przypisywanie-karnetu.md) | Przypisywanie karnetu | Admin | Must |
| [US-01-05](US-01-05-moj-karnet.md) | Mój karnet | Klient | Must |
| [US-01-06](US-01-06-sprawdzanie-karnetu.md) | Sprawdzanie karnetu przy zapisie | System SFV-5 | Must |
| [US-01-07](US-01-07-zuzycie-i-zwrot-wejsc.md) | Zużycie i zwrot wejść | System SFV-5 | Must |
| [US-01-08](US-01-08-dokupienie-wejsc.md) | Dokupienie wejść | Admin | Should |
| [US-01-09](US-01-09-odzyskiwanie-hasla.md) | Odzyskiwanie hasła | Gość | Should |

## Powiązanie z SFV-5

| Akcja w SFV-5 | Co robi SFV-4 |
| --- | --- |
| US-02-02 Zapis na zajęcia | Sprawdza karnet i zużywa wejście przy udanym zapisie. |
| US-02-03 Anulowanie rezerwacji | Zwraca zużyte wejście, gdy anulowanie jest co najmniej 12 h przed zajęciami. Admin może anulować później (przed rozpoczęciem), ale wtedy wejście wraca tylko wtedy, gdy zaznaczy wyjątek (sfv-15). |
| US-02-06 Odwołanie zajęć | Zwraca wejścia wszystkim klientom z aktywnymi rezerwacjami na odwołane zajęcia. |

**Podział odpowiedzialności:** SFV-5 obsługuje grafik, dostępne miejsca i rezerwacje. SFV-4 obsługuje konta klientów, karnety i saldo wejść.

## Wersja 2

Decyzje PO (sfv-9, sfv-10): panel do zarządzania rodzajami karnetów i rodzajami zajęć oraz dokupienie pojedynczej lekcji bez karnetu. Uprawnienia trenera admin nadaje w panelu już teraz (SFV-62).
