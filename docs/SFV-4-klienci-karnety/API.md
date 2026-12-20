# SFV-4 – API backendu

Pełny, aktualny opis: `http://127.0.0.1:8000/docs` (Swagger) po uruchomieniu backendu.

## Kto co czyta

| Sekcja | Dla kogo |
| --- | --- |
| [Decyzje PO](#decyzje-po) | Product Owner: decyzje z 17.12.2026 i 20.12.2026 oraz to, co jeszcze trzeba ustalić |
| [Endpointy](#endpointy) | wszyscy: lista endpointów SFV-4 |
| [Zmiany wymagane we frontendzie](#zmiany-wymagane-we-frontendzie) | programista frontendu |
| [Dla programistów SFV-5](#dla-programistów-sfv-5-backend-rezerwacji) | programista backendu rezerwacji: jak korzystać z karnetów; to nie są decyzje dla PO |
| [Konfiguracja](#konfiguracja), [Testy](#testy) | backend, DevOps, testerzy |

## Decyzje PO

Decyzje z 17.12.2026 (Aleksander Surganow). Numery to numery pytań z listy dla PO.

| Nr | Decyzja | Co to zmienia w backendzie |
| --- | --- | --- |
| sfv-6 | Wykorzystany karnet ilościowy nie blokuje przypisania następnego. | bez zmian |
| sfv-7 | Gdy w karnecie skończą się wejścia, klient może dokupić wejścia za określoną kwotę. Karnetu na kolejny okres (np. styczniowego) nie można wykorzystać wcześniej (w grudniu). | nowe: dokupienie wejść (US-01-08), karnet z wyprzedzeniem |
| sfv-8 | Płatności i zakup online są poza wersją 1. Karnety przypisuje tylko recepcja. | bez zmian (Z2 potwierdzone) |
| sfv-9 | W wersji 1 nie ma panelu do zarządzania ofertą. Rodzaje karnetów są wpisane na starcie. Panel do karnetów, rodzajów zajęć i trenerów będzie w wersji 2. | bez zmian |
| sfv-10 | Jeden karnet w jednym okresie rozliczeniowym. Dokupienie pojedynczej lekcji może wejść w wersji 2. | reguła BR-01-03 sprawdza teraz nakładanie się okresów |
| sfv-21 | Konta trenerów w wersji 1 przez konfigurację przy starcie, rejestracja trenera w panelu później. | **zastąpiona** przez SFV-62 |
| sfv-23 | Odzyskiwanie hasła kodem wysłanym na e-mail. | nowe: US-01-09 |
| SFV-62 | (20.12.2026) Admin nadaje i odbiera uprawnienia trenera z panelu, konfiguracja nie tworzy już trenerów. Odebranie zablokowane, dopóki trener ma zaplanowane zajęcia. Historia zajęć zostaje z trenerem. Konto ma jedną rolę naraz. | nowe: US-02-08 w SFV-5; usunięta zmienna `TRAINERS` |

Decyzje dotyczące grafiku i rezerwacji (sfv-1 do sfv-5, sfv-11 do sfv-20) oraz szczegóły SFV-62 są w [API SFV-5](../SFV-5-grafik-i-rezerwacje/API.md#decyzje-po).

### Karnet z wyprzedzeniem (sfv-7, sfv-10)

Recepcja może przypisać karnet na kolejny okres, gdy obecny jest jeszcze ważny, jeśli okresy się nie nakładają. Odmowa 409 „Klient ma już karnet w tym okresie” pojawia się tylko wtedy, gdy nowy okres ma choć jeden wspólny dzień z innym karnetem, który nie wygasł i ma wolne wejścia. Karnet wykorzystany (0 wejść) nie blokuje (sfv-6).

Przy zapisie liczy się karnet ważny **w dniu zajęć**, więc karnet styczniowy nie obejmuje zajęć grudniowych. Gdy w grudniu skończą się wejścia, klient dostaje przy zapisie „Brak wolnych wejść na karnecie” i może dokupić wejścia (US-01-08).

„Mój karnet” (`GET /api/passes/me`) pokazuje karnet ważny dzisiaj, także wykorzystany. Gdy takiego nie ma, pokazuje najbliższy nadchodzący, a gdy i tego nie ma, ostatni wygasły. Wszystkie karnety klienta, także te z wyprzedzeniem, zwraca `GET /api/passes/me/all`.

### Do ustalenia

- **Cena dokupionego wejścia (sfv-7):** decyzja mówi o „określonej kwocie”, ale jej nie podaje. Teraz cenę ustawia się w `.env` (`EXTRA_ENTRY_PRICE`, jedna cena dla wszystkich karnetów). Bez tej zmiennej wejścia da się dokupić, ale cena nigdzie się nie pokazuje. Potrzebna kwota od PO i odpowiedź, czy zależy od rodzaju karnetu.
- **Kiedy można dokupić:** zgodnie z decyzją dopiero wtedy, gdy wejścia się skończą (0 wejść). Przy np. 1 wolnym wejściu recepcja dostaje 409 „Karnet ma jeszcze wolne wejścia”.

## Endpointy

| Metoda i ścieżka | Kto | Historyjka | Opis |
| --- | --- | --- | --- |
| `POST /api/auth/register` | gość | US-01-01 | `{username (e-mail), password, first_name, last_name}` → 201 |
| `POST /api/auth/login` | gość | – | formularz `username`, `password` → token |
| `GET /api/auth/me` | zalogowany | US-01-02 | własne dane |
| `GET /api/auth/{id}` | zalogowany | US-01-02 | własne dane; cudze tylko admin (inaczej 403) |
| `POST /api/auth/password-reset` | gość | US-01-09 | `{email}` → 202, wysyła kod na e-mail |
| `POST /api/auth/password-reset/verify` | gość | US-01-09 | `{email, code}` → 204 albo 400 |
| `POST /api/auth/password-reset/confirm` | gość | US-01-09 | `{email, code, password}` → 204 |
| `GET /api/passes/types` | każdy | US-01-03 | dostępne rodzaje karnetów |
| `GET /api/passes/extra-entry-price` | każdy | US-01-08 | `{price}`: cena jednego dokupionego wejścia albo `null` |
| `GET /api/passes/me` | zalogowany | US-01-05 | mój karnet albo `null` („Nie masz aktywnego karnetu”) |
| `GET /api/passes/me/all` | zalogowany | US-01-05 | wszystkie moje karnety, od najnowszego |
| `GET /api/passes/me/check?on=YYYY-MM-DD` | zalogowany | US-01-06 | `{allowed, reason, pass}` |
| `GET /api/clients` | admin | – | lista klientów |
| `GET /api/clients/{id}` | admin | – | dane klienta |
| `GET /api/clients/{id}/passes` | admin | – | historia karnetów klienta |
| `POST /api/clients/{id}/passes` | admin | US-01-04 | `{pass_type_id, start_date, end_date?}` → 201 |
| `POST /api/clients/{id}/passes/{pass_id}/top-ups` | admin | US-01-08 | `{entries}` (1–100) → 201, dokupienie wejść |
| `GET /api/clients/{id}/passes/{pass_id}/top-ups` | admin | US-01-08 | historia dokupionych wejść |

`end_date` można pominąć, wtedy wynosi `start_date + duration_days - 1`. Karnetu, który już wygasł (`end_date` przed dzisiejszą datą), nie da się przypisać.

Pole `status` karnetu: `active`, `upcoming` (zaczyna się w przyszłości), `exhausted` (0 wejść), `expired` („Wygasły”).
Dla karnetu ilościowego „5 z 8” to `entries_left` z `entries_total`; dla czasowego `unlimited: true`.

Błędy domenowe zwracają `{"detail": "<komunikat z historyjki>"}`, np. 409 „Klient ma już karnet w tym okresie”.

### Dokupienie wejść (US-01-08)

`POST /api/clients/{id}/passes/{pass_id}/top-ups` z `{"entries": 3}` dodaje wejścia do wykorzystanego karnetu ilościowego: `entries_left` = 3, a `entries_total` rośnie o 3 (np. „3 z 11”). Odpowiedź:

```json
{"id": 1, "client_pass_id": 7, "entries": 3, "price_per_entry": "25.00",
 "total_price": "75.00", "created_at": "..."}
```

`price_per_entry` to `EXTRA_ENTRY_PRICE` z chwili dokupienia (`null`, gdy nie ustawiono). Płatność przyjmuje recepcja, system tylko ją zapisuje.

| Status | `detail` |
| --- | --- |
| 409 | „Karnet ma jeszcze wolne wejścia”, „Karnet czasowy nie ma limitu wejść”, „Karnet wygasł”, „Klient ma już karnet w tym okresie” (recepcja przypisała już nowy karnet na te dni) |
| 404 | „Nie znaleziono klienta”, „Nie znaleziono karnetu” |

### Odzyskiwanie hasła (US-01-09)

1. `POST /api/auth/password-reset` z `{"email": "..."}`. Zawsze 202, także dla nieistniejącego konta, żeby formularz nie zdradzał, kto ma konto. Na e-mail idzie 6-cyfrowy kod, ważny 15 minut (`PASSWORD_RESET_CODE_MINUTES`). Ponowne żądanie w ciągu minuty nie wysyła drugiego e-maila. Nowy kod unieważnia poprzedni.
2. `POST /api/auth/password-reset/verify` z `{"email", "code"}`: 204, gdy kod jest dobry. Wtedy frontend pokazuje pola nowego hasła.
3. `POST /api/auth/password-reset/confirm` z `{"email", "code", "password"}`: 204, hasło zmienione, kod przestaje działać.

Zły, wygasły albo zużyty kod daje 400 „Niepoprawny lub wygasły kod”. Po 5 błędnych próbach (`PASSWORD_RESET_MAX_ATTEMPTS`) kod przestaje działać i trzeba poprosić o nowy. Nowe hasło przechodzi tę samą walidację co przy rejestracji (422 z `loc: ["body", "password"]`).

Wydane wcześniej tokeny logowania działają dalej do wygaśnięcia: backend nie przechowuje sesji, więc nie może ich unieważnić.

## Zmiany wymagane we frontendzie

Backend SFV-4 jest gotowy, ale frontend jeszcze z niego nie korzysta. Poniżej wszystko, co trzeba zmienić, żeby SFV-4 działał tak, jak opisują historyjki.

### Pilne: rejestracja teraz nie działa (US-01-01)

Backend wymaga pól `first_name` i `last_name`. Obecny formularz ich nie wysyła, więc każda rejestracja kończy się błędem 422 („first_name: Field required; last_name: Field required”).

- [ ] `pages/RegisterPage.jsx`: dodać pola „Imię” i „Nazwisko” (wymagane, niepuste, najwyżej 100 znaków) i przekazać je do `signUp`.
- [ ] `auth/AuthContext.jsx`: `signUp(email, password)` → `signUp({ email, password, firstName, lastName })`; przekazać dalej do `register`.
- [ ] `api/auth.js`: `register` ma wysyłać `{ username: email, password, first_name, last_name }`.
- [ ] `api/client.js`: w `FIELD_LABELS` dodać `first_name: "imię"` i `last_name: "nazwisko"`, żeby błędy 422 miały polskie nazwy pól.

Pozostałe zmiany w rejestracji, niczego nie psują:

- Odpowiedź ma status **201** zamiast 200 (`response.ok` dalej działa).
- Błędy walidacji e-maila i hasła mają w `msg` gotowy polski komunikat, np. `Niepoprawny e-mail` (pole wskazuje `loc`).
- Backend sam zamienia e-mail na małe litery, a logowanie nie rozróżnia wielkości liter.

### Moje dane (US-01-02)

- [ ] `components/UserDetails.jsx`: zamiast „—” pokazać `user.first_name` i `user.last_name`. Pola są już w odpowiedzi `GET /api/auth/{id}` (i `GET /api/auth/me`).
- [ ] `pages/ProfilePage.jsx`: w nagłówku można pokazać imię i nazwisko zamiast samego e-maila; inicjał w awatarze z `first_name`.

Odpowiedź z danymi użytkownika ma teraz również pole `role` (`"client"` lub `"admin"`). Przyda się przy panelu admina poniżej.

### Rodzaje karnetów (US-01-03)

- [ ] `pages/OfferPage.jsx`: zamiast szkieletów „Wkrótce” pobrać `GET /api/passes/types` (bez logowania) i dla każdego rodzaju pokazać:
  - nazwę (`name`),
  - typ: `kind` `"quantity"` → „Ilościowy”, `"time"` → „Czasowy”,
  - dla ilościowego: liczbę wejść (`entries`), np. „8 wejść”,
  - dla czasowego (`unlimited: true`): czas ważności (`duration_days`) i „Bez limitu wejść”.
- [ ] Nowy plik `api/passes.js` z wywołaniami `/passes/...` (zgodnie z opisem struktury w `frontend/README.md`).

Niedostępne rodzaje backend sam pomija (kryterium #4). Nie ma zakupu online (Z2), więc przycisk na karcie może kierować np. do kontaktu z recepcją.

### Mój karnet (US-01-05)

- [ ] `pages/ProfilePage.jsx`: sekcję „Mój karnet” wypełnić danymi z `GET /api/passes/me` (przez `withAuth`):

| Odpowiedź | Co pokazać |
| --- | --- |
| `null` | „Nie masz aktywnego karnetu” (jak teraz) |
| `unlimited: false` | nazwa, daty i „`entries_left` z `entries_total`”, np. „5 z 8” |
| `unlimited: true` | nazwa, daty i „Bez limitu wejść” |
| `status: "expired"` | oznaczenie „Wygasły” |
| `status: "upcoming"` | np. „Ważny od `start_date`” |
| `status: "exhausted"` | np. „Wykorzystany (0 z 8)” |

Nazwa karnetu jest w `pass_type.name`. `start_date` i `end_date` to same daty (`"2026-12-06"`). `parseApiDate` z `lib/date.js` czyta je jako północ UTC: w Polsce wychodzi poprawny dzień, ale lepiej parsować je jako datę lokalną albo formatować bez strefy czasowej.

Kryterium #5 (cudzy karnet) obsługuje backend: klient ma tylko `/passes/me`, a `/clients/...` zwraca mu 403.

### Panel admina: przypisywanie karnetu (US-01-04)

We frontendzie nie ma jeszcze żadnych widoków dla admina. Potrzebne są:

- [ ] Ochrona trasy dla admina, np. `RequireAdmin` w `auth/guards.jsx` (warunek `user.role === "admin"`), i link w nawigacji (`components/Layout.jsx`) widoczny tylko dla admina.
- [ ] Lista klientów: `GET /api/clients` (imię, nazwisko, e-mail).
- [ ] Widok klienta: `GET /api/clients/{id}` i historia karnetów `GET /api/clients/{id}/passes` (z tymi samymi oznaczeniami statusu co w „Mój karnet”).
- [ ] Formularz przypisania: `POST /api/clients/{id}/passes` z polami:
  - rodzaj karnetu: lista z `GET /api/passes/types`, wysyłany jako `pass_type_id`,
  - data początku (`start_date`, `YYYY-MM-DD`),
  - data końca (`end_date`, opcjonalna; bez niej backend liczy `start_date + duration_days - 1`).

Błędy do pokazania (komunikat jest w `detail`, można wyświetlić go bez zmian):

| Status | `detail` |
| --- | --- |
| 409 | „Klient ma już karnet w tym okresie” |
| 422 | „Niepoprawny okres ważności” (koniec przed początkiem albo karnet już wygasł) |
| 404 | „Nie znaleziono klienta” albo „Nie znaleziono rodzaju karnetu” |
| 403 | „Brak uprawnień” |

Uwaga: `client.js` dla każdego 422 dokleja „Niepoprawne dane.” i próbuje czytać listę błędów walidacji. Dla „Niepoprawny okres ważności” `detail` jest zwykłym tekstem, więc komunikat będzie poprawny, ale z tym przedrostkiem. Można go nadpisać przez `messages: { 422: ... }` albo pokazać `detail` bez przedrostka.

Konto admina tworzy backend przy starcie z `ADMIN_EMAIL` i `ADMIN_PASSWORD` w `.env` (patrz „Konfiguracja”). Admin loguje się tym samym formularzem co klient.

### Sprawdzanie karnetu przy zapisie (US-01-06, US-01-07)

Te historyjki obsługuje backend podczas rezerwacji z SFV-5. Endpointów rezerwacji jeszcze nie ma, więc we frontendzie SFV-4 nie trzeba tu niczego robić.

Opcjonalnie: w kalendarzu przed zapisem można wywołać `GET /api/passes/me/check?on=YYYY-MM-DD` i od razu pokazać powód z pola `reason` („Nie masz aktywnego karnetu”, „Karnet nie obejmuje tej daty”, „Brak wolnych wejść na karnecie”). Ostateczne sprawdzenie i tak robi backend przy zapisie.

## Dla programistów SFV-5 (backend rezerwacji)

Ta sekcja opisuje, jak kod rezerwacji z SFV-5 ma korzystać z karnetów. To ustalenia techniczne między programistami, nie decyzje dla PO.

Rezerwacje korzystają z `PassService` (`src/passes/service.py`) w tej samej sesji bazy:

| Metoda | Kiedy |
| --- | --- |
| `check_pass(user_id, class_date)` | przed zapisem; rzuca `NoActivePass`, `PassDoesNotCoverDate` lub `NoEntriesLeft` |
| `consume_entry(user_id, class_date, reservation_id)` | przy udanym zapisie |
| `refund_entry(reservation_id)` | po anulowaniu, które zwraca wejście: klient co najmniej 12 h przed zajęciami, admin co najmniej 12 h przed nimi albo z wyjątkiem (sfv-15). Zasady sprawdza SFV-5 |
| `refund_entries([reservation_id, ...])` | przy odwołaniu zajęć |

- `consume_entry` i `refund_entry` **nie robią commit**. Reszta zapisu w SFV-5 robi jeden `commit()` na końcu. Jeśli zapis się nie uda, `rollback()` cofa też zużycie wejścia.
- Obie metody są idempotentne względem `reservation_id`: powtórzone żądanie nie odejmuje ani nie zwraca wejścia drugi raz (BR-01-07).
- **Każdy zapis musi mieć nowe `reservation_id`.** Rezerwacja raz rozliczona (wejście zużyte i zwrócone) jest zamknięta: ponowne `consume_entry` z tym samym ID nic nie odejmuje. Gdyby SFV-5 przywracał anulowaną rezerwację pod tym samym ID, klient dostałby wejście za darmo. Ponowny zapis na te same zajęcia to nowa rezerwacja z nowym ID.
- `consume_entry` sama wywołuje `check_pass` i zmniejsza licznik warunkowo (`entries_left > 0`), więc dwa równoczesne zapisy nie zejdą poniżej zera.

## Konfiguracja

Zmienne w `.env`:

- `ADMIN_EMAIL`, `ADMIN_PASSWORD`: konto admina (recepcji) tworzone przy starcie. Trenerów admin dodaje potem w panelu (SFV-62); zmienna `TRAINERS` została usunięta, a jeśli zostanie w `.env`, backend ją pomija.
- `TIMEZONE`: strefa czasu dla „dzisiaj” przy ważności karnetu (domyślnie `Europe/Warsaw`).
- `EXTRA_ENTRY_PRICE`: cena jednego dokupionego wejścia w zł, np. `25.00` (US-01-08). Bez niej cena się nie pokazuje.
- `RESEND_API_KEY`, `MAIL_FROM`: wysyłka e-maili przez [Resend](https://resend.com) (kody do zmiany hasła i powiadomienia o odwołanych zajęciach). `MAIL_FROM` musi być w domenie zweryfikowanej w Resend. Bez `RESEND_API_KEY` e-maile trafiają tylko do logu backendu, co wystarcza do pracy lokalnej (kod widać w konsoli).
- `PASSWORD_RESET_CODE_MINUTES` (15), `PASSWORD_RESET_MAX_ATTEMPTS` (5): ważność kodu i limit błędnych prób.

Rodzaje karnetów są wczytywane przy starcie, gdy tabela jest pusta (`DEFAULT_PASS_TYPES` w `src/passes/service.py`).

Migracja `1418aeb77e38` dodaje tabele `pass_top_ups` i `password_reset_codes` oraz kolumnę `class_sessions.client_id`. Aplikacja wykonuje ją sama przy starcie.

## Testy

```
uv run pytest
```
