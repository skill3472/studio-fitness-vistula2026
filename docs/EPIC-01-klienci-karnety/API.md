# EPIC-01 – API backendu

Pełny, aktualny opis: `http://127.0.0.1:8000/docs` (Swagger) po uruchomieniu backendu.

## Kto co czyta

| Sekcja | Dla kogo |
| --- | --- |
| [Do decyzji PO](#do-decyzji-po) | Product Owner: dwa otwarte pytania o regułę jednego aktywnego karnetu |
| [Endpointy](#endpointy) | wszyscy: lista endpointów EPIC-01 |
| [Zmiany wymagane we frontendzie](#zmiany-wymagane-we-frontendzie) | programista frontendu |
| [Dla programistów EPIC-02](#dla-programistów-epic-02-backend-rezerwacji) | programista backendu rezerwacji: jak korzystać z karnetów; to nie są decyzje dla PO |
| [Konfiguracja](#konfiguracja), [Testy](#testy) | backend, DevOps, testerzy |

## Do decyzji PO

Historyjki nie rozstrzygają dwóch przypadków reguły BR-01-03 („klient ma najwyżej jeden aktywny karnet naraz”). Backend działa teraz tak, jak opisano w kolumnie „Teraz”. Każdą z tych decyzji łatwo zmienić.

| # | Pytanie | Teraz | Druga możliwość |
| --- | --- | --- | --- |
| 1 | Czy wykorzystany karnet ilościowy (0 wejść, data jeszcze ważna) blokuje przypisanie nowego? | **Nie blokuje.** Recepcja od razu przypisuje następny karnet. | Blokuje do końca ważności starego karnetu: recepcja widzi „Klient ma już aktywny karnet”, a klient czeka na wygaśnięcie. |
| 2 | Czy można przypisać karnet z wyprzedzeniem (np. styczniowy, gdy grudniowy jest jeszcze ważny)? | **Nie można.** Recepcja widzi „Klient ma już aktywny karnet” i przypisuje nowy dopiero po wygaśnięciu lub wykorzystaniu starego. | Można, jeśli okresy ważności się nie nakładają. |

Dlaczego to niejasne w historyjkach: US-01-06 #5 traktuje karnet z 0 wejść jako wciąż aktywny (komunikat „Brak wolnych wejść”, a nie „Nie masz aktywnego karnetu”). Przy dosłownym czytaniu US-01-04 #3 taki karnet blokowałby więc przypisanie nowego. Wybrałem wygodniejszą dla recepcji wersję, ale to decyzja biznesowa.

Po decyzji: wpisać ją w „Założeniach” EPIC-01 (README) i dać znać backendowi.

## Endpointy

| Metoda i ścieżka | Kto | Historyjka | Opis |
| --- | --- | --- | --- |
| `POST /api/auth/register` | gość | US-01-01 | `{username (e-mail), password, first_name, last_name}` → 201 |
| `POST /api/auth/login` | gość | – | formularz `username`, `password` → token |
| `GET /api/auth/me` | zalogowany | US-01-02 | własne dane |
| `GET /api/auth/{id}` | zalogowany | US-01-02 | własne dane; cudze tylko admin (inaczej 403) |
| `GET /api/passes/types` | każdy | US-01-03 | dostępne rodzaje karnetów |
| `GET /api/passes/me` | zalogowany | US-01-05 | mój karnet albo `null` („Nie masz aktywnego karnetu”) |
| `GET /api/passes/me/check?on=YYYY-MM-DD` | zalogowany | US-01-06 | `{allowed, reason, pass}` |
| `GET /api/clients` | admin | – | lista klientów |
| `GET /api/clients/{id}` | admin | – | dane klienta |
| `GET /api/clients/{id}/passes` | admin | – | historia karnetów klienta |
| `POST /api/clients/{id}/passes` | admin | US-01-04 | `{pass_type_id, start_date, end_date?}` → 201 |

`end_date` można pominąć, wtedy wynosi `start_date + duration_days - 1`. Karnetu, który już wygasł (`end_date` przed dzisiejszą datą), nie da się przypisać.

Pole `status` karnetu: `active`, `upcoming` (zaczyna się w przyszłości), `exhausted` (0 wejść), `expired` („Wygasły”).
Dla karnetu ilościowego „5 z 8” to `entries_left` z `entries_total`; dla czasowego `unlimited: true`.

Błędy domenowe zwracają `{"detail": "<komunikat z historyjki>"}`, np. 409 „Klient ma już aktywny karnet”.

## Zmiany wymagane we frontendzie

Backend EPIC-01 jest gotowy, ale frontend jeszcze z niego nie korzysta. Poniżej wszystko, co trzeba zmienić, żeby EPIC-01 działał tak, jak opisują historyjki.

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
| 409 | „Klient ma już aktywny karnet” |
| 422 | „Niepoprawny okres ważności” (koniec przed początkiem albo karnet już wygasł) |
| 404 | „Nie znaleziono klienta” albo „Nie znaleziono rodzaju karnetu” |
| 403 | „Brak uprawnień” |

Uwaga: `client.js` dla każdego 422 dokleja „Niepoprawne dane.” i próbuje czytać listę błędów walidacji. Dla „Niepoprawny okres ważności” `detail` jest zwykłym tekstem, więc komunikat będzie poprawny, ale z tym przedrostkiem. Można go nadpisać przez `messages: { 422: ... }` albo pokazać `detail` bez przedrostka.

Konto admina tworzy backend przy starcie z `ADMIN_EMAIL` i `ADMIN_PASSWORD` w `.env` (patrz „Konfiguracja”). Admin loguje się tym samym formularzem co klient.

### Sprawdzanie karnetu przy zapisie (US-01-06, US-01-07)

Te historyjki obsługuje backend podczas rezerwacji z EPIC-02. Endpointów rezerwacji jeszcze nie ma, więc we frontendzie EPIC-01 nie trzeba tu niczego robić.

Opcjonalnie: w kalendarzu przed zapisem można wywołać `GET /api/passes/me/check?on=YYYY-MM-DD` i od razu pokazać powód z pola `reason` („Nie masz aktywnego karnetu”, „Karnet nie obejmuje tej daty”, „Brak wolnych wejść na karnecie”). Ostateczne sprawdzenie i tak robi backend przy zapisie.

## Dla programistów EPIC-02 (backend rezerwacji)

Ta sekcja opisuje, jak kod rezerwacji z EPIC-02 ma korzystać z karnetów. To ustalenia techniczne między programistami, nie decyzje dla PO.

Rezerwacje korzystają z `PassService` (`src/passes/service.py`) w tej samej sesji bazy:

| Metoda | Kiedy |
| --- | --- |
| `check_pass(user_id, class_date)` | przed zapisem; rzuca `NoActivePass`, `PassDoesNotCoverDate` lub `NoEntriesLeft` |
| `consume_entry(user_id, class_date, reservation_id)` | przy udanym zapisie |
| `refund_entry(reservation_id)` | po dozwolonym anulowaniu (zasadę 12 h sprawdza EPIC-02) |
| `refund_entries([reservation_id, ...])` | przy odwołaniu zajęć |

- `consume_entry` i `refund_entry` **nie robią commit**. Reszta zapisu w EPIC-02 robi jeden `commit()` na końcu. Jeśli zapis się nie uda, `rollback()` cofa też zużycie wejścia.
- Obie metody są idempotentne względem `reservation_id`: powtórzone żądanie nie odejmuje ani nie zwraca wejścia drugi raz (BR-01-07).
- **Każdy zapis musi mieć nowe `reservation_id`.** Rezerwacja raz rozliczona (wejście zużyte i zwrócone) jest zamknięta: ponowne `consume_entry` z tym samym ID nic nie odejmuje. Gdyby EPIC-02 przywracał anulowaną rezerwację pod tym samym ID, klient dostałby wejście za darmo. Ponowny zapis na te same zajęcia to nowa rezerwacja z nowym ID.
- `consume_entry` sama wywołuje `check_pass` i zmniejsza licznik warunkowo (`entries_left > 0`), więc dwa równoczesne zapisy nie zejdą poniżej zera.

## Konfiguracja

Zmienne w `.env`:

- `ADMIN_EMAIL`, `ADMIN_PASSWORD`: konto admina (recepcji) tworzone przy starcie.
- `TIMEZONE`: strefa czasu dla „dzisiaj” przy ważności karnetu (domyślnie `Europe/Warsaw`).

Rodzaje karnetów są wczytywane przy starcie, gdy tabela jest pusta (`DEFAULT_PASS_TYPES` w `src/passes/service.py`).

Nie ma migracji: po tej zmianie trzeba usunąć stary `test.db`, bo tabela `users` ma nowe kolumny.

## Testy

```
uv run pytest
```
