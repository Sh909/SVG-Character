# Kość

Skrót: `J`.

Buduje szkielety. Zobacz [Szkielety i wiązanie](guide-skeleton.md), jak współpracują z rysunkiem.

## Myszą

- **Przeciągnij**, aby utworzyć kość. Od czubka kości powstaje połączone dziecko; gdzie indziej dziecko zaznaczonej kości albo, bez zaznaczonej kości, pierwsza kość nowego szkieletu.
- **Przeciągnij kość**, aby ją przesunąć, a **Alt+przeciągnij jej czubek**, aby zmienić kierunek i długość. Shift przyciąga do 15°, a kości przyciągają się do osi.
- Kość, która nie zaczyna się na czubku rodzica, pokazuje przerywaną linię do tego czubka, jak w Blenderze, żeby było widać, od czego zależy.

## Klawisze

Z zaznaczoną kością:

| Klawisz | Co robi |
|---|---|
| `G` | Przesuwa kość wskaźnikiem. Przy włączonym przyciąganiu jej głowa przykleja się do ogona innej kości, a kliknięcie tam czyni ją połączonym dzieckiem tej kości. |
| `R` | Pyta, czy obracać wokół głowy, czy ogona, a potem obraca wskaźnikiem. Shift przyciąga do 15°. |
| `S` | Zmienia jej długość. |
| `E` | Wyciąga nową kość z jej czubka. |
| `Shift+D` | Powiela ją z dziećmi. |
| `Alt+F` | Kieruje ją w drugą stronę. |
| `Delete` | Usuwa ją z dziećmi. |

Gdy działają `G`, `R`, `S` lub `E`, wpisz wartość (odległość, stopnie, współczynnik lub długość) i naciśnij `X` lub `Y`, aby zablokować oś; `Backspace` poprawia. Kliknięcie lub `Enter` zatwierdza; `Esc` lub prawy przycisk anuluje. Każde to jeden krok cofania.

## Menu prawego przycisku

Kliknij kość prawym przyciskiem:

- **Usuń rodzica:** staje się kością główną i zostaje na miejscu.
- **Połącz z rodzicem:** przenosi głowę na ogon rodzica.
- **Ustaw rodzica:** dowolna kość szkieletu, która nie jest jej dzieckiem; zostaje na miejscu.
- **Przesuń (G), Obróć (R), Długość (S), Wyciągnij (E), Powiel (Shift+D)**.
- **Podziel:** łańcuch na tej samej linii. Przypięty rysunek i klucze zostają z pierwszym kawałkiem.
- **Zmień kierunek (Alt+F)**.
- **Symetryzuj (.L / .R):** odbija kość o nazwie `.L` lub `.R` i jej dzieci względem pierwszej kości głównej. Uruchom ponownie po edycji jednej strony.
- **Zmień nazwę…** i **Usuń kość**.
