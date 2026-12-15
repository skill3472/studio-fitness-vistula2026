# SFV-5 – API backendu

Pełny, aktualny opis: `http://127.0.0.1:8000/docs` (Swagger) po uruchomieniu backendu.

## Kto co czyta

| Sekcja | Dla kogo |
| --- | --- |
| [Do decyzji PO](#do-decyzji-po) | Product Owner: przypadki, których historyjki nie rozstrzygają |
| [Endpointy](#endpointy) | wszyscy |
| [Dla frontendu](#dla-frontendu) | programista frontendu |
| [Konfiguracja](#konfiguracja), [Testy](#testy) | backend, DevOps, testerzy |

## Do decyzji PO

Backend działa tak, jak opisano w kolumnie „Teraz”. Każdą z tych decyzji łatwo zmienić.

| # | Pytanie | Teraz |
| --- | --- | --- |
| 1 | Od kiedy rezerwacja jest „Odbyta”: od rozpoczęcia czy od zakończenia zajęć? | Od **zakończenia**. W trakcie zajęć rezerwacja jest jeszcze „Aktywna”, ale nie da się jej anulować. |
| 2 | Czy można edytować zajęcia odwołane albo takie, które już się zaczęły? | **Nie.** Komunikat „Nie można edytować zajęć, które się rozpoczęły lub zostały odwołane”. |
| 3 | Czy odwołane zajęcia blokują trenera i salę? | **Nie.** W tym samym czasie można dodać nowe zajęcia z tym trenerem i w tej sali. |
| 4 | Czy admin albo trener może się zapisać na zajęcia? | **Nie**, zapisują się tylko klienci (403 „Brak uprawnień”). |
| 5 | Zajęcia przez północ | Nieobsługiwane: początek i koniec są w tym samym dniu. |

## Endpointy

| Metoda i ścieżka | Kto | Historyjka | Opis |
| --- | --- | --- | --- |
| `GET /api/schedule/sessions?class_type_id=&trainer_id=` | każdy | US-02-01 | grafik: od teraz do końca 14. dnia (z dzisiejszym), posortowany |
| `GET /api/schedule/sessions/{id}` | każdy | – | jeden termin |
| `GET /api/schedule/class-types` | każdy | – | rodzaje zajęć (filtr, formularz admina) |
| `GET /api/schedule/trainers` | każdy | – | trenerzy (filtr, formularz admina) |
| `GET /api/schedule/rooms` | każdy | – | sale (formularz admina) |
| `POST /api/schedule/sessions/{id}/reservations` | klient | US-02-02 | zapis → 201 |
| `GET /api/reservations/me` | zalogowany | US-02-04 | moje rezerwacje, od najwcześniejszych zajęć |
| `POST /api/reservations/{id}/cancel` | klient (swoje), admin (każdą) | US-02-03 | anulowanie |
| `POST /api/schedule/sessions` | admin | US-02-05 | nowy termin → 201 |
| `PATCH /api/schedule/sessions/{id}` | admin | US-02-05 | zmiana terminu (wysyła się tylko zmieniane pola) |
| `DELETE /api/schedule/sessions/{id}` | admin | US-02-05 | usunięcie → 204 |
| `POST /api/schedule/sessions/{id}/cancel` | admin | US-02-06 | odwołanie zajęć |
| `GET /api/schedule/sessions/{id}/participants` | trener (swoje), admin | US-02-07 | lista uczestników |

### Termin (`SessionRead`)

```json
{
  "id": 1,
  "class_type": {"id": 1, "name": "Joga"},
  "trainer": {"id": 2, "first_name": "Anna", "last_name": "Nowak"},
  "room": {"id": 1, "name": "Sala 1"},
  "starts_at": "2026-12-16T18:00:00+01:00",
  "ends_at": "2026-12-16T19:00:00+01:00",
  "capacity": 12,
  "booked": 7,
  "free": 5,
  "cancelled": false,
  "booked_by_me": true
}
```

- „Wolne: 5 z 12” to `free` z `capacity`. Dla odwołanych zajęć `free` wynosi 0.
- `booked_by_me` wynosi `null` dla gościa, a `true`/`false` dla zalogowanego (wymaga nagłówka `Authorization`). Niepoprawny lub wygasły token nie psuje grafiku: odpowiedź jest taka jak dla gościa.

### Nowy termin (`POST /api/schedule/sessions`)

```json
{"class_type_id": 1, "trainer_id": 2, "room_id": 1,
 "date": "2026-12-16", "start_time": "18:00", "end_time": "19:00", "capacity": 12}
```

Godziny to czas lokalny studia. `PATCH` przyjmuje te same pola, wszystkie opcjonalne.

### Rezerwacja (`ReservationRead`)

```json
{"id": 5, "status": "active", "session": { "...": "SessionRead" },
 "created_at": "...", "cancelled_at": null, "cancellable": true}
```

| `status` | Etykieta |
| --- | --- |
| `active` | Aktywna |
| `cancelled` | Anulowana |
| `class_cancelled` | Odwołana (studio odwołało zajęcia) |
| `completed` | Odbyta (wyliczana: aktywna, a zajęcia się skończyły) |

`cancellable` mówi, czy klient może jeszcze anulować rezerwację (aktywna i co najmniej 12 h przed zajęciami). Odpowiedź na zapis ma dodatkowo pole `warning`: przy zapisie mniej niż 12 h przed zajęciami zawiera ostrzeżenie, że tej rezerwacji nie da się już anulować (US-02-02 #13). W pozostałych przypadkach wynosi `null`.

### Błędy

Błędy domenowe zwracają `{"detail": "<komunikat z historyjki>"}`.

| Status | `detail` |
| --- | --- |
| 401 | brak logowania (frontend przekierowuje do logowania) |
| 403 | „Brak uprawnień” |
| 404 | „Nie znaleziono zajęć”, „Nie znaleziono rezerwacji”, „Nie znaleziono rodzaju zajęć / trenera / sali” |
| 409 (zapis) | „Zajęcia zostały odwołane”, „Zapisy na te zajęcia są zamknięte”, „Masz już rezerwację na te zajęcia”, „Masz w tym czasie inne zajęcia”, „Nie masz aktywnego karnetu”, „Karnet nie obejmuje tej daty”, „Brak wolnych wejść na karnecie”, „Brak wolnych miejsc” |
| 409 (anulowanie) | „Za późno na anulowanie”, „Zajęcia już się rozpoczęły”, „Rezerwacja nie jest aktywna” |
| 409 (grafik) | „Trener jest zajęty w tym czasie”, „Sala jest zajęta w tym czasie”, „Limit miejsc nie może być mniejszy niż liczba zapisanych osób”, „Odwołaj zajęcia i dodaj nowy termin”, „Odwołaj zajęcia zamiast usuwać”, „Zajęcia są już odwołane”, „Nie można edytować zajęć, które się rozpoczęły lub zostały odwołane” |
| 422 | „Nie można dodać zajęć w przeszłości”, „Koniec zajęć musi być później niż początek”; brak pola lub limit < 1 to standardowa lista błędów walidacji z `loc` |

Przy kilku niespełnionych warunkach zapisu backend zwraca pierwszy z nich, w kolejności z US-02-02.

## Dla frontendu

- `pages/SchedulePage.jsx`: zamiast `SESSIONS = []` pobrać `GET /api/schedule/sessions` (z tokenem, jeśli jest). `starts_at`/`ends_at` mają strefę czasową, więc `parseApiDate` z `lib/date.js` czyta je poprawnie. `ScheduleEvent` używa pól `name`, `trainer`, `booked`, `limit`, `cancelled`, które trzeba zmapować z `class_type.name`, `trainer.first_name + last_name`, `booked`, `capacity` i `cancelled`.
- Filtry: listy z `/api/schedule/class-types` i `/api/schedule/trainers`, a wybrane ID przekazać jako `class_type_id` i `trainer_id`.
- `pages/ReservationsPage.jsx`: `GET /api/reservations/me`. Wartości `status` są takie same jak w `lib/reservations.js` (`STATUS`). Backend zwraca już `completed`, a `cancellable` może zastąpić `canCancel`.
- Trener potrzebuje widoku „Moje zajęcia”: grafik z `trainer_id` = własne `id` (z `/api/auth/me`, `role: "trainer"`) i lista uczestników z `/participants`.

## Konfiguracja

- `TRAINERS`: konta trenerów tworzone przy starcie (Z7), jako lista JSON:
  `TRAINERS='[{"email": "anna@studio.pl", "password": "...", "first_name": "Anna", "last_name": "Nowak"}]'`.
  Istniejących kont backend nie zmienia.
- Rodzaje zajęć i sale są wczytywane przy starcie, gdy tabele są puste (`DEFAULT_CLASS_TYPES` i `DEFAULT_ROOMS` w `src/schedule/service.py`).
- `TIMEZONE` (domyślnie `Europe/Warsaw`) wyznacza „teraz” dla grafiku i reguły 12 h.
- Migracja `0db9cee50834` dodaje tabele i rolę `trainer`. Aplikacja wykonuje ją sama przy starcie.

## Testy

```
uv run pytest tests/test_schedule.py tests/test_schedule_api.py
```
