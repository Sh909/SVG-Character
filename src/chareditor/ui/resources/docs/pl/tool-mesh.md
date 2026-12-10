# Deformacja siatką i Siatka konturu

Oba zginają obiekt lub grupę punktami, które przeciągasz. Rysunek płynnie przez nie przechodzi, a kontur podąża za krawędzią ze swoją zwykłą szerokością. Gradienty zginają się z kształtem, także we wszystkich obiektach grupy.

Narysowana grafika pozostaje bez zmian aż do Zastosuj, więc deformację zawsze można zmienić lub usunąć. Obiekt ma jedną siatkę, jednego rodzaju: Usuń ją, aby użyć drugiego narzędzia.

To, dokąd trafia zmiana siatki, zależy od trybu:

- **W trybie pozy z animacją** przesunięcie wstawia klucz siatki w bieżącej klatce, więc jest animowana.
- **W przeciwnym razie** deformacja pozostaje.

Element z siatką można też przypiąć do kości: siatka nadaje mu kształt, a kość go niesie. Aby go poruszać bez obliczania punktów, zobacz [Generowanie ruchu](guide-motion.md).

## Deformacja siatką

Skrót: `Shift+M`.

Siatka na obiekcie, do szerokich deformacji jak flaga lub zgniecenie.

Kliknij obiekt lub grupę, aby nałożyć siatkę, i przeciągaj jej punkty.

Kontrolki narzędzia:

- **Wiersze** i **Kolumny:** rozmiar siatki. Ich zmiana zachowuje deformację tak dokładnie, jak pozwala nowa siatka.
- **Resetuj:** przywraca każdy punkt do spoczynku.
- **Zastosuj:** wbudowuje deformację w rysunek, którego kształty stają się ścieżkami. Siatka i jej klucze znikają.
- **Usuń:** zdejmuje siatkę; rysunek wraca do pierwotnej postaci.

## Siatka konturu

Skrót: `Shift+K`.

Punkty, które umieszczasz, aby podążać za konturem figury.

Kliknij obiekt lub grupę, a potem klikaj, aby umieszczać punkty. Blisko konturu przyciągają się do niego, a podgląd pokazuje gdzie; wewnątrz obiektu zostają tam, gdzie klikniesz. Kształt przechodzi dokładnie przez każdy punkt, a dodanie punktu nie zmienia kształtu w żadnej klatce.

Kontrolki narzędzia:

- **Punkty** i **Auto:** umieszcza tyle punktów wzdłuż konturu, najpierw narożniki, zamiast istniejących. Na grupie idą wokół połączonego konturu jej kształtów.
- **Resetuj, Zastosuj** i **Usuń,** jak wyżej.

## Klawisze, w obu

| Klawisz | Co robi |
|---|---|
| Shift+klik lub przeciągnięcie wokół | Zaznacza kilka punktów. |
| `Ctrl+A` | Zaznacza wszystkie punkty. |
| Klawisze strzałek | Przesuwają zaznaczone punkty. Bez zaznaczenia `Left` i `Right` przechodzą do klatek kluczowych. |
| `Ctrl+Left`, `Ctrl+Right` | Przechodzą przez klatki. |
| `Delete` | Deformacja siatką przywraca je do spoczynku; Siatka konturu je usuwa. |
| `Esc` | Odznacza punkty, potem obiekt. |

## Warto wiedzieć

- **Zastosuj odrzuca zgięty gradient,** bo ścieżka nie może go zawierać. Zachowaj siatkę: renderuje się i eksportuje tak, jak wygląda.
- **Przycięcia i maski się nie zginają.**
- **Odwróć, Uprość i Rozdziel usuwają siatkę,** więc najpierw ją zastosuj.
- W SVG zgięty gradient zapisuje się jako cienkie jednolite pasy. Zobacz [Pliki SVG](guide-svg.md).
