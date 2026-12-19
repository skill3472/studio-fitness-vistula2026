# Frontend (React + Vite)

Wymagany Node.js w wersji LTS. Wszystkie komendy uruchamiamy w folderze `frontend/`.

## Pierwsze uruchomienie

```
npm install
```

## Praca nad frontendem

W jednym terminalu, w katalogu głównym repo, uruchom backend:

```
uv run uvicorn src.main:app
```

W drugim terminalu, w folderze `frontend/`:

```
npm run dev
```

Strona działa pod adresem `http://localhost:5173` i odświeża się po każdym zapisie pliku. Zapytania do `/api` są przekazywane do backendu na porcie 8000.

## Wersja produkcyjna

```
npm run build
```

Gotowa strona trafia do `public/index.html` w katalogu głównym i jest serwowana przez backend pod `http://127.0.0.1:8000`. Dzięki `vite-plugin-singlefile` cały JavaScript i CSS jest wbudowany w ten jeden plik, bo backend serwuje tylko `index.html`. Folder `public/` jest w `.gitignore`, więc po pobraniu repo trzeba go zbudować samemu.

## Konto recepcji (admin)

Panel recepcji (`#/admin/clients`) widzi tylko admin. Konto tworzy backend przy starcie, jeśli w `.env` są `ADMIN_EMAIL` i `ADMIN_PASSWORD`. Admin loguje się tym samym formularzem co klient i trafia od razu do listy klientów, gdzie może przypisywać karnety.

## Konta trenerów

Trener widzi stronę „Moje zajęcia” (`#/trainer/sessions`) ze swoimi zajęciami i listą zapisanych osób. Konta trenerów tworzy backend przy starcie z listy `TRAINERS` w `.env` (przykład w `.env.example`). Bez co najmniej jednego trenera recepcja nie doda żadnych zajęć do grafiku.

## Zdjęcie na stronie startowej

Domyślnie strona startowa pokazuje grafikę zrobioną w CSS. Żeby podmienić ją na zdjęcie, zapisz plik jako `src/assets/obiekt.jpg` (albo `.png` / `.webp`) i zbuduj stronę ponownie. Najlepiej poziome zdjęcie do około 500 KB z darmowego banku, np. Unsplash lub Pexels.

## Struktura

```
src/
  api/          wywołania endpointów backendu
  auth/         sesja, token, ochrona tras, obsługa formularzy
  components/   elementy wielokrotnego użytku
  lib/          daty, token, walidacja, localStorage
  pages/        widoki podpięte pod trasy w App.jsx
  assets/       opcjonalne zdjęcie obiektu
```

Nowy moduł (np. grafik) to plik w `api/` z wywołaniami, strona w `pages/` i trasa w `App.jsx`. Trasy dla zalogowanych chroni `RequireAuth`, a trasy jednej roli `RequireRole` z `role` z `lib/roles.js` (oba w `auth/guards.jsx`). Zapytania wymagające logowania wykonujemy przez `withAuth` z `useAuth()`, który dokłada token i wylogowuje po wygaśnięciu sesji.
