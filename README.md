# Strona studia fitness/siłowni (Projekt Uczelnia Vistula 2026/27)
Projekt zespołowy na Uczelnię Vistula w Warszawie, rok akademicki 2026/2027.

## Ogólne założenia
Celem projektu jest zbudowanie systemu do obsługi studia fitness i treningów personalnych. Rozwiązanie ma umożliwić prowadzenie bazy klientów wraz z ich karnetami oraz udostępnić grafik zajęć: przeglądanie oferty, sprawdzanie wolnych miejsc oraz zapisywanie się i anulowanie rezerwacji z zachowaniem limitu uczestników. Pierwsza wersja obejmuje dwa obszary: klienci i karnety (SFV-4) oraz grafik i rezerwacje (SFV-5).

## Skład zespołu projektowego
|Nr. indeksu|Rola|Rola backup|
|---|---|---|
|73059|Programista Backendu|Analityk|
|67667|Analityk|Tester manualny|
|72329|Tester manualny|Analityk|
|71634|Product Owner|Frontend|
|72523|Tester automatyczny|DevOps|
|71642|Tester manualny|Analityk|
|71553|Koordynator zespołu|Product Owner|
|72687|Programista Frontendu|-|
|73756|Analityk|-|
|78417|DevOps|-|

## Uruchomienie w Dockerze
```sh
cp .env.example .env          # jeśli nie masz jeszcze pliku .env
docker compose up --build -d
```
Przed pierwszym startem zmień w `.env` wartości `JWT_SECRET_KEY` i `ADMIN_PASSWORD`. Klucz możesz wygenerować poleceniem `openssl rand -hex 32`. Konto admina jest tworzone przy starcie, a późniejsza zmiana hasła w `.env` nie zmienia hasła istniejącego konta. Bez trenera nie da się dodać zajęć: trener zakłada zwykłe konto (rejestracja), a admin nadaje mu uprawnienia trenera w panelu.

Aplikacja działa pod adresem http://localhost:8000.
```sh
docker compose ps             # stan kontenera (healthy / unhealthy)
docker compose logs -f app    # logi
docker compose down           # zatrzymanie, dane zostają
docker compose down -v        # zatrzymanie i USUNIĘCIE bazy danych
```
Baza SQLite leży w wolumenie `studio_data`.

## Migracje bazy danych (Alembic)
Schemat bazy jest zarządzany przez [Alembic](https://alembic.sqlalchemy.org/), a migracje znajdują się w `alembic/versions/`. Aplikacja przy starcie sama wykonuje `alembic upgrade head`, więc lokalnie wystarczy ją uruchomić. Adres bazy jest brany z `DATABASE_URL` (zmienna środowiskowa lub `.env`).

Po zmianie modeli (`src/*/schema.py`):
```sh
uv run alembic revision --autogenerate -m "opis zmiany"  # wygeneruj migrację i ją przejrzyj
uv run alembic upgrade head                              # zastosuj migracje
uv run alembic downgrade -1                              # cofnij ostatnią migrację
```
Nowy moduł z tabelami trzeba zaimportować w `alembic/env.py`. Test `tests/test_migrations.py` nie przejdzie, jeśli modele i migracje się rozjadą.
