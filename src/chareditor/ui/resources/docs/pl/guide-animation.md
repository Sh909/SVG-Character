# Animacja

Animacje należą do dokumentu, więc jedna animacja może poruszać kilkoma szkieletami, jak postacią i jej bronią. Twórz je na [Osi czasu](panel-timeline.md).

## Klucze

Przy włączonym **Automatycznym kluczu**, domyślnie, ustawienie pozy kości wstawia klucz w bieżącej klatce. Wyłączony: zmiany czekają do Wstaw klucz (`K`), które wstawia klucz zaznaczonej kości i zmienionym; przejście do innej klatki odrzuca to, co nie dostało klucza.

Między kluczami poza jest interpolowana. Przed pierwszym kluczem i po ostatnim obowiązuje najbliższy. Dla pętli, która nie potrzebuje klucza, aby wrócić, włącz **Zamknij** na Osi czasu.

## Interpolacja

Kliknij klucz prawym przyciskiem, aby wybrać, jak przechodzi do następnego:

- **Gładki (ograniczony):** domyślnie. Gładka krzywa przez klucze, która nigdy ich nie przekracza, więc nie odbija.
- **Gładki (TCB):** gładka krzywa kształtowana przez napięcie, ciągłość i odchylenie klucza, od -1 do 1, w Ustawienia TCB…. Przy wszystkich na 0 może nieco przekroczyć szczyt.
- **Liniowy, Łagodne wejście i wyjście** lub **Krok (trzymaj)**.

## Co można animować

- **Kości,** narzędziem Poza.
- **Siatki,** [narzędziami siatki](tool-mesh.md): przesunięcie wstawia klucz w bieżącej klatce.
- **Krycie i jednolite kolory,** do błysków obrażeń, zanikania i zmian koloru: w trybie pozy z animacją zmiana krycia, jednolitego wypełnienia lub jednolitego konturu zaznaczonych obiektów wstawia klucz w bieżącej klatce zamiast zmieniać rysunek. Dotyczy to panelu, palety i pipety. Krycie grupy mnoży krycie wszystkiego w niej. Gradienty i „brak farby” nie są animowane: te zmiany nadal edytują rysunek, jak szerokość konturu.
- **Widoczność i zamiana sprite'ów:** zobacz [Zamiana sprite'ów i lip-sync](guide-swaps.md).

Aby ruch został obliczony za Ciebie, zobacz [Generowanie ruchu](guide-motion.md).

## Klatki kluczowe

Nazwane znaczniki głównych póz animacji, jak kontakt i przejście, jak w Synfig. Widać je jako trójkąty na linijce. Dodaj jedną za pomocą **+ Klatka kluczowa** lub prawym przyciskiem na linijce. Klatka kluczowa sama nie dodaje kluczy. `Left` i `Right` skaczą między nimi.

- **Przeciągnij klatkę kluczową, aby zmienić czas:** klucze w jej klatce przesuwają się z nią, klucze między nią a sąsiednimi klatkami kluczowymi rozciągają się lub ściskają w czasie, od klatki 0, gdy nie ma żadnej przed nią, a po ostatniej klatce kluczowej przesuwają się z nią. Klucze ściśnięte w jedną klatkę zachowują jeden. Nieaktywne klatki kluczowe, szare, przesuwają się same.
- **Powiel do klatki…** wstawia klucz każdej ścieżki w innej klatce z tym, co pokazuje klatka kluczowa.
- **Blokada ◀ i Blokada ▶,** domyślnie włączone i zapamiętywane: wstawienie klucza między dwiema klatkami kluczowymi najpierw wstawia klucz ścieżki w poprzedniej lub następnej klatce kluczowej z tym, co tam pokazywała, więc pozy klatek kluczowych się nie zmieniają.

## Odtwarzanie

Użyj przycisku Odtwórz lub `Space`. `Ctrl+Left` i `Ctrl+Right` przechodzą przez klatki.
