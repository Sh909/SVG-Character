# Interfejs

## Części okna

- **Menu**, na samej górze: zobacz [Menu](menus.md).
- **Pasek poleceń**, pod nimi: najczęstsze polecenia jako przyciski.
- **Pasek kontrolek narzędzia**, pod nim: opcje bieżącego narzędzia. Zmienia się wraz z narzędziem.
- **Przybornik**, po lewej: wszystkie [narzędzia](tool-select.md).
- **Płótno**, pośrodku: strona na szachownicy oznaczającej przezroczystość.
- **Zadokowane panele**, po prawej, jako karty.
- **Paleta**, pod płótnem: kliknij kolor, aby ustawić wypełnienie zaznaczenia, Shift+klik, aby ustawić kontur. Przekreślona próbka oznacza brak. Gdy zaznaczony jest punkt gradientu, koloruje ten punkt.
- **Oś czasu**, na dole: zobacz [Oś czasu](panel-timeline.md).
- **Pasek stanu**, na samym dole: wypełnienie i kontur zaznaczenia, bieżąca warstwa, komunikaty, pozycja kursora i edytowalne pole powiększenia.

Pokazuj lub ukrywaj paski w Widok ▸ Pokaż/Ukryj.

## Poruszanie się po płótnie

| Działanie | Jak |
|---|---|
| Przesuwanie widoku | Przeciąganie środkowym przyciskiem albo Spacja + przeciąganie |
| Powiększanie i pomniejszanie | Kółko myszy albo `+` i `-` |
| Powiększenie do zaznaczenia, rysunku, strony | `3`, `4`, `5` |
| Powiększenie 1:1, wyśrodkowanie strony | `1`, `Ctrl+4` |

## Spacja i klawisze strzałek

**Spacja** odtwarza lub wstrzymuje animację. Przytrzymaj ją i przeciągnij po płótnie, aby przesunąć widok: puszczenie po przeciągnięciu niczego nie odtwarza.

**Lewo** i **Prawo** przechodzą do poprzedniej i następnej klatki kluczowej, a **Ctrl+Lewo** i **Ctrl+Prawo** do poprzedniej i następnej klatki. Ale to, nad czym pracujesz, ma pierwszeństwo:

- Z [Selektorem](tool-select.md) i zaznaczonymi obiektami same strzałki je przesuwają. Odznacz za pomocą `Esc`, aby używać strzałek na osi czasu.
- Z [narzędziem siatki](tool-mesh.md) i zaznaczonymi punktami same strzałki je przesuwają.
- Podczas pisania [tekstu](tool-text.md) przesuwają kursor, a Spacja wpisuje spację.
- W polu liczbowym lub tekstowym edytują to pole; naciśnij Enter lub kliknij płótno, aby zakończyć.
- Podczas przeciągania albo gdy `G`, `R`, `S` lub `E` działają na kości, nie robią nic, aby klatka nie zmieniła się w połowie.

## Modyfikatory podczas przeciągania

- **Shift** zachowuje proporcje (kształty, uchwyty skali) lub przyciąga kąty do 15° (obrót, wielokąty, pióro).
- **Ctrl** rysuje kształty od środka i ogranicza ruch do jednej osi.

## Menu prawego przycisku

Kliknij obiekt prawym przyciskiem: zostaje zaznaczony, chyba że już należy do zaznaczenia, a menu oferuje Wytnij, Kopiuj, Wklej, Wklej w miejscu, Powiel, Usuń, Grupuj, Rozgrupuj, kolejność w stosie, Odbij, Obróć, Eksportuj…, Ścieżka oraz Przycięcie i maska, a także wiązanie, gdy dokument ma szkielet. Kliknij prawym przyciskiem puste płótno, aby otworzyć menu zaznaczenia, albo Wklej i Zaznacz wszystko, gdy nic nie jest zaznaczone.

Działa z większością narzędzi, ale nie podczas pisania tekstu ani rysowania piórem. Narzędzie Powiększenie zamiast tego pomniejsza, a narzędzia Kość i Poza pokazują menu klikniętej kości.

## Panele

Zamknij panel przyciskiem × na jego karcie lub na pasku tytułu, gdy jest sam albo unosi się, i otwórz go ponownie z jego menu. Przeciągnij separator między panelami, aby zmienić ich rozmiar, także aby powiększyć lub zmniejszyć wysokość osi czasu. Przeciągnij kartę, aby przenieść panel gdzie indziej. Aplikacja pamięta, które panele są otwarte, i ich rozmiary.

## Przyciąganie

Włączaj i wyłączaj je przyciskiem magnesu po prawej stronie paska kontrolek narzędzia albo za pomocą `%`. Strzałka obok przycisku oraz Widok ▸ Przyciąganie wybierają, do czego przyciągać: Siatka, Węzły, Krawędzie obiektów, Ramki ograniczające i Strona.

Przyciągają się przesuwanie, skalowanie, rysowanie kształtów, kliknięcia piórem oraz przeciąganie węzłów i uchwytów. Punkty mają pierwszeństwo przed krawędziami, pomarańczowy znacznik pokazuje cel, a siatka liczy się tylko, gdy jest widoczna. Odległość ustawia się w [Preferencjach](panel-preferences.md).

## Cofanie

Prawie wszystko można cofnąć za pomocą `Ctrl+Z` i ponowić za pomocą `Ctrl+Shift+Z` lub `Ctrl+Y`. Całe przeciągnięcie to jeden krok, podobnie jak kilka kolejnych naciśnięć strzałek.
