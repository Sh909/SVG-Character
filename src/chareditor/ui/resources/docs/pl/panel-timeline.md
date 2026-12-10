# Oś czasu

Otwórz ją za pomocą `Ctrl+Alt+T`. Znajduje się na dole okna; przeciągnij jej górną krawędź, aby zmienić wysokość. Zobacz [Animacja](guide-animation.md), jak działają klucze.

## Pierwszy rząd: animacja

- Lista wybiera animację, co włącza tryb pozy. **(brak: wolna poza)** wraca do wolnej pozy każdego szkieletu.
- **Nowa, Powiel, Zmień nazwę, Usuń**.
- **fps:** klatki na sekundę.
- **klatek:** jak długa jest.
- **Pętla:** zaczyna się od nowa na końcu.
- **Zamknij:** ostatnie klucze każdej ścieżki przechodzą w pierwsze, więc pętla nie potrzebuje klucza, aby wrócić, a krzywa płynnie biegnie przez połączenie.

## Drugi rząd: odtwarzanie i klucze

- Przyciski pierwszej, poprzedniej, następnej i ostatniej klatki, **Odtwórz** (`Space`) i **Klatka**. `Ctrl+Left` i `Ctrl+Right` przechodzą przez klatki, a `Left` i `Right` przez klatki kluczowe.
- **Pokaż kości:** ukrywa kości na płótnie, aby postać lub to, co jest animowane, było widać bez nich (`Ctrl+Shift+H`).
- **Automatyczny klucz:** ustawienie pozy kości wstawia klucz w bieżącej klatce. Wyłączony: zmiany czekają do **Klucz (K)**, a przejście do innej klatki je odrzuca.
- **Pokaż, Ukryj:** wstawiają klucz widoczności lub ukrycia zaznaczonym obiektom od tej klatki.
- **+ Klatka kluczowa:** oznacza tę klatkę jako klatkę kluczową.
- **Blokada ◀, Blokada ▶:** wstawienie klucza między dwiema klatkami kluczowymi najpierw wstawia klucz ścieżki w poprzedniej lub następnej klatce kluczowej z tym, co tam pokazywała, więc pozy klatek kluczowych się nie zmieniają.

## Rzędy

Każda animowana kość lub właściwość ma swój rząd. Rząd „⇄” to grupa przełączana, „◐” animowana właściwość, a „▦” siatka.

- **Kliknij klatkę**, aby tam przejść, i przeciągnij, aby przewijać.
- **Przeciągnij klucz**, aby go przesunąć. `Delete` usuwa zaznaczony klucz.
- **Klucze pokazują, jak przechodzą dalej:** romby są liniowe, zaokrąglone kwadraty gładkie (z kropką: TCB), koła łagodne, a kwadraty skokowe.
- **Kliknij klucz prawym przyciskiem**, aby wybrać jego interpolację, z Ustawienia TCB… dla napięcia, ciągłości i odchylenia, albo Usuń klucz.

## Linijka

Klatki kluczowe to trójkąty na linijce, z przerywaną linią przez rzędy.

- **Kliknij jedną dwukrotnie**, aby zmienić jej nazwę.
- **Przeciągnij jedną**, aby zmienić czas: zobacz [Animacja](guide-animation.md).
- **Kliknij linijkę prawym przyciskiem**, aby dodać jedną, a na jednej z nich dla Zmień nazwę…, Aktywna, Powiel do klatki…, Usuń klatkę kluczową oraz Usuń klatkę kluczową i jej klucze.
