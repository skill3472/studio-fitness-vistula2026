# SFV-5 – API backendu

Pełny, aktualny opis: `http://127.0.0.1:8000/docs` (Swagger) po uruchomieniu backendu.

## Kto co czyta

| Sekcja | Dla kogo |
| --- | --- |
| [Decyzje PO](#decyzje-po) | Product Owner: decyzje z 17.12.2026 i 20.12.2026 |
| [Endpointy](#endpointy) | wszyscy |
| [Dla frontendu](#dla-frontendu) | programista frontendu |
| [Konfiguracja](#konfiguracja), [Testy](#testy) | backend, DevOps, testerzy |

## Decyzje PO

Decyzje z 17.12.2026 (Aleksander Surganow). Numery to numery pytań z listy dla PO.

| Nr | Decyzja | Co to zmienia w backendzie |
| --- | --- | --- |
| sfv-1 | Rezerwacja jest „Odbyta” od **zakończenia** zajęć. | bez zmian |
| sfv-2 | Zajęć odwołanych i takich, które już się zaczęły, nie można edytować. | bez zmian |
| sfv-3 | Odwołane zajęcia nie blokują trenera ani sali. | bez zmian |
| sfv-4 | Zapisują się tylko klienci, nie admin ani trener. | bez zmian |
| sfv-5 | Zajęcia przez północ nie w wersji 1: początek i koniec w tym samym dniu. | bez zmian |
| sfv-11 | Klient anuluje najpóźniej 12 h przed zajęciami. | bez zmian |
| sfv-12 | Zapis na mniej niż 12 h przed zajęciami jest dozwolony, z ostrzeżeniem, że potem nie da się anulować. | bez zmian |
| sfv-13 | Dwóch zajęć w tym samym czasie nie można zarezerwować. | bez zmian |
| sfv-14 | Po anulowaniu można zapisać się ponownie, bez limitu. | bez zmian |
| sfv-15 | Gdy admin anuluje rezerwację mniej niż 12 h przed zajęciami, wejście nie wraca, chyba że admin zaznaczy wyjątek. | **zmiana:** pole `refund_exception` przy anulowaniu |
| sfv-16 | E-mail do klientów tylko przy odwołaniu zajęć, innych e-maili nie ma. | **zmiana:** e-mail po odwołaniu zajęć |
| sfv-17 | Lista rezerwowa i zajęcia cykliczne w wersji 2. | bez zmian |
| sfv-18 | Grafik pokazuje 14 dni do przodu. | bez zmian |
| sfv-19 | Trening personalny jest widoczny tylko dla przypisanego klienta. | **zmiana:** pole `client_id` w terminie |
| sfv-20 | Odwołanie zajęć i lista uczestników: priorytety bez zmian. | bez zmian |

### Uprawnienia trenera (SFV-62, 20.12.2026)

Decyzja Aleksandra Surganowa z 20.12.2026 (zgłoszenie SFV-62):

| Nr | Decyzja | Co to zmienia w backendzie |
| --- | --- | --- |
| 1 | Admin nadaje i odbiera uprawnienia trenera z panelu, a konfiguracja przestaje być źródłem trenerów. | **zmiana:** `POST /api/schedule/trainers`, `DELETE /api/schedule/trainers/{id}`; usunięta zmienna `TRAINERS` |
| 2 | Odebranie uprawnień jest zablokowane, dopóki trener ma zaplanowane zajęcia. | **zmiana:** 409 „Trener ma zaplanowane zajęcia” |
| 3 | Historia zajęć zostaje z trenerem. | minione i odwołane zajęcia zachowują `trainer_id` |
| 4 | Użytkownik ma jedną rolę naraz (sfv-4). | nadanie zmienia klienta w trenera, odebranie trenera w klienta; admina nie można zrobić trenerem |

Decyzja zastępuje sfv-21 (konta trenerów z konfiguracji). Szczegóły w [US-02-08](US-02-08-uprawnienia-trenera.md).

Kod do zmiany hasła (sfv-23, SFV-4) też idzie e-mailem. To nie jest powiadomienie, tylko część odzyskiwania hasła, o które prosi sam klient.

## Endpointy

| Metoda i ścieżka | Kto | Historyjka | Opis |
| --- | --- | --- | --- |
| `GET /api/schedule/sessions?class_type_id=&trainer_id=` | każdy | US-02-01 | grafik: od teraz do końca 14. dnia (z dzisiejszym), posortowany; treningi personalne tylko dla uprawnionych (niżej) |
| `GET /api/schedule/sessions/{id}` | każdy | – | jeden termin; cudzy trening personalny → 404 |
| `GET /api/schedule/class-types` | każdy | – | rodzaje zajęć (filtr, formularz admina) |
| `GET /api/schedule/trainers` | każdy | – | trenerzy (filtr, formularz admina) |
| `GET /api/schedule/rooms` | każdy | – | sale (formularz admina) |
| `POST /api/schedule/trainers` | admin | US-02-08 | `{"user_id": 5}`: nadanie uprawnień trenera klientowi → 201 `{id, first_name, last_name}` |
| `DELETE /api/schedule/trainers/{id}` | admin | US-02-08 | odebranie uprawnień trenera, konto wraca do roli klienta → 204 |
| `POST /api/schedule/sessions/{id}/reservations` | klient | US-02-02 | zapis → 201 |
| `GET /api/reservations/me` | zalogowany | US-02-04 | moje rezerwacje, od najwcześniejszych zajęć |
| `POST /api/reservations/{id}/cancel` | klient (swoje), admin (każdą) | US-02-03 | anulowanie; opcjonalnie `{"refund_exception": true}` (admin) |
| `POST /api/schedule/sessions` | admin | US-02-05 | nowy termin → 201 |
| `PATCH /api/schedule/sessions/{id}` | admin | US-02-05 | zmiana terminu (wysyła się tylko zmieniane pola) |
| `DELETE /api/schedule/sessions/{id}` | admin | US-02-05 | usunięcie → 204 |
| `POST /api/schedule/sessions/{id}/cancel` | admin | US-02-06 | odwołanie zajęć; zapisani dostają e-mail |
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
  "client": null,
  "booked": 7,
  "free": 5,
  "cancelled": false,
  "booked_by_me": true
}
```

- „Wolne: 5 z 12” to `free` z `capacity`. Dla odwołanych zajęć `free` wynosi 0.
- `client` to `{id, first_name, last_name}` dla treningu personalnego, a `null` dla zajęć otwartych.
- `booked_by_me` wynosi `null` dla gościa, a `true`/`false` dla zalogowanego (wymaga nagłówka `Authorization`). Niepoprawny lub wygasły token nie psuje grafiku: odpowiedź jest taka jak dla gościa.

### Nowy termin (`POST /api/schedule/sessions`)

```json
{"class_type_id": 1, "trainer_id": 2, "room_id": 1,
 "date": "2026-12-16", "start_time": "18:00", "end_time": "19:00", "capacity": 12}
```

Godziny to czas lokalny studia. `PATCH` przyjmuje te same pola, wszystkie opcjonalne.

### Trening personalny (sfv-19)

Termin z `"client_id": <id klienta>` (i `"capacity": 1`) to trening personalny:

- w grafiku i pod `GET /sessions/{id}` widzą go tylko: ten klient, trener tych zajęć i admin. Pozostali (także goście) go nie widzą, a `GET /sessions/{id}` zwraca im 404 „Nie znaleziono zajęć”;
- zapisać się może tylko ten klient, normalnie, z karnetu. Innym zapis zwraca 404;
- `capacity` musi wynosić 1, inaczej 422 „Trening personalny ma 1 miejsce”. Nieznany klient albo konto, które nie jest klientem: 404 „Nie znaleziono klienta”.

W `PATCH` `client_id` działa inaczej niż reszta pól: pominięty zostawia klienta, a `"client_id": null` zmienia trening personalny w zajęcia otwarte. Zmiana klienta, gdy ktoś jest zapisany: 409 „Odwołaj zajęcia i dodaj nowy termin”.

### Anulowanie przez admina (sfv-15)

`POST /api/reservations/{id}/cancel` przyjmuje opcjonalne body `{"refund_exception": true}`. Ma znaczenie tylko dla admina, który anuluje mniej niż 12 h przed zajęciami:

| Kto i kiedy | Miejsce | Wejście |
| --- | --- | --- |
| klient, co najmniej 12 h przed | wraca | wraca |
| klient, mniej niż 12 h przed | odmowa „Za późno na anulowanie” | – |
| admin, co najmniej 12 h przed | wraca | wraca |
| admin, mniej niż 12 h przed | wraca | **nie wraca**, chyba że `refund_exception: true` |
| admin, po rozpoczęciu | odmowa „Zajęcia już się rozpoczęły” | – |

Odpowiedź to `ReservationRead` z dodatkowym polem `entry_returned` (`true`/`false`). Decyzja jest ostateczna: wejścia nie da się zwrócić później.

### E-mail o odwołaniu zajęć (sfv-16)

Po `POST /sessions/{id}/cancel` każdy klient, którego rezerwacja zmieniła się na „Odwołana”, dostaje e-mail z nazwą, datą, godziną, trenerem i salą. Dostaje go też klient treningu personalnego, jeśli jeszcze się nie zapisał. Inne akcje (zapis, anulowanie rezerwacji, zmiany w grafiku) nie wysyłają e-maili.

E-maile idą po wysłaniu odpowiedzi. Błąd wysyłki (np. Resend nie odpowiada) trafia do logu i nie cofa odwołania. Konfiguracja wysyłki jest opisana w [API SFV-4](../SFV-4-klienci-karnety/API.md#konfiguracja).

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
| 404 | „Nie znaleziono zajęć” (także cudzy trening personalny), „Nie znaleziono rezerwacji”, „Nie znaleziono rodzaju zajęć / trenera / sali / klienta”, „Nie znaleziono użytkownika” |
| 409 (zapis) | „Zajęcia zostały odwołane”, „Zapisy na te zajęcia są zamknięte”, „Masz już rezerwację na te zajęcia”, „Masz w tym czasie inne zajęcia”, „Nie masz aktywnego karnetu”, „Karnet nie obejmuje tej daty”, „Brak wolnych wejść na karnecie”, „Brak wolnych miejsc” |
| 409 (anulowanie) | „Za późno na anulowanie”, „Zajęcia już się rozpoczęły”, „Rezerwacja nie jest aktywna” |
| 409 (grafik) | „Trener jest zajęty w tym czasie”, „Sala jest zajęta w tym czasie”, „Limit miejsc nie może być mniejszy niż liczba zapisanych osób”, „Odwołaj zajęcia i dodaj nowy termin”, „Odwołaj zajęcia zamiast usuwać”, „Zajęcia są już odwołane”, „Nie można edytować zajęć, które się rozpoczęły lub zostały odwołane” |
| 409 (uprawnienia trenera) | „Użytkownik jest już trenerem”, „Uprawnienia trenera można nadać tylko klientowi”, „Klient ma zaplanowane zajęcia”, „Trener ma zaplanowane zajęcia” |
| 422 | „Nie można dodać zajęć w przeszłości”, „Koniec zajęć musi być później niż początek”, „Trening personalny ma 1 miejsce”; brak pola lub limit < 1 to standardowa lista błędów walidacji z `loc` |

Przy kilku niespełnionych warunkach zapisu backend zwraca pierwszy z nich, w kolejności z US-02-02.

## Dla frontendu

- `pages/SchedulePage.jsx`: zamiast `SESSIONS = []` pobrać `GET /api/schedule/sessions` (z tokenem, jeśli jest). `starts_at`/`ends_at` mają strefę czasową, więc `parseApiDate` z `lib/date.js` czyta je poprawnie. `ScheduleEvent` używa pól `name`, `trainer`, `booked`, `limit`, `cancelled`, które trzeba zmapować z `class_type.name`, `trainer.first_name + last_name`, `booked`, `capacity` i `cancelled`.
- Filtry: listy z `/api/schedule/class-types` i `/api/schedule/trainers`, a wybrane ID przekazać jako `class_type_id` i `trainer_id`.
- `pages/ReservationsPage.jsx`: `GET /api/reservations/me`. Wartości `status` są takie same jak w `lib/reservations.js` (`STATUS`). Backend zwraca już `completed`, a `cancellable` może zastąpić `canCancel`.
- Trener potrzebuje widoku „Moje zajęcia”: grafik z `trainer_id` = własne `id` (z `/api/auth/me`, `role: "trainer"`) i lista uczestników z `/participants`.

### Panel admina: uprawnienia trenera (US-02-08, SFV-62)

- **Nadanie:** przy kliencie na liście klientów (`GET /api/clients`) przycisk „Nadaj uprawnienia trenera”, który wysyła `POST /api/schedule/trainers` z `{"user_id": <id klienta>}`. Po 201 klient znika z `GET /api/clients` i pojawia się w `GET /api/schedule/trainers`, więc obie listy trzeba odświeżyć.
- **Odebranie:** lista trenerów z `GET /api/schedule/trainers` z przyciskiem „Odbierz uprawnienia trenera”, który wysyła `DELETE /api/schedule/trainers/{id}`. Po 204 konto wraca na listę klientów. Warto zapytać o potwierdzenie przed wysłaniem.
- **Błędy:** pokazać `detail` z odpowiedzi, bez zmian. Najczęstsze: 409 „Trener ma zaplanowane zajęcia” (trzeba najpierw przepisać jego zajęcia innemu trenerowi albo je odwołać) i 409 „Klient ma zaplanowane zajęcia”. Pełna lista w sekcji [Błędy](#błędy).
- Jeśli frontend gdzieś opisuje zmienną `TRAINERS` albo tworzenie trenerów w `.env`, ten opis jest nieaktualny.
- Osoba, której zmieniono rolę, widzi nową rolę w `GET /api/auth/me` od razu, bez ponownego logowania. Frontend, który trzyma rolę w pamięci, powinien pobrać `/me` ponownie po odświeżeniu strony.

## Konfiguracja

- Trenerów nie ustawia się już w konfiguracji (SFV-62). Zmienna `TRAINERS` została usunięta: jeśli zostanie w `.env`, backend ją pomija. Konta trenerów utworzone wcześniej z `TRAINERS` zostają trenerami.
- Rodzaje zajęć i sale są wczytywane przy starcie, gdy tabele są puste (`DEFAULT_CLASS_TYPES` i `DEFAULT_ROOMS` w `src/schedule/service.py`).
- `TIMEZONE` (domyślnie `Europe/Warsaw`) wyznacza „teraz” dla grafiku i reguły 12 h.
- Migracja `0db9cee50834` dodaje tabele i rolę `trainer`, a `1418aeb77e38` kolumnę `client_id` (trening personalny). Aplikacja wykonuje je sama przy starcie.
- E-maile o odwołanych zajęciach: zmienne `RESEND_API_KEY` i `MAIL_FROM`, opisane w [API SFV-4](../SFV-4-klienci-karnety/API.md#konfiguracja).

## Testy

```
uv run pytest tests/test_schedule.py tests/test_schedule_api.py tests/test_trainer_role.py
```
