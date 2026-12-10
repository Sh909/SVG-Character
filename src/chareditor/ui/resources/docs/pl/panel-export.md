# Eksportuj

Otwórz go za pomocą `Ctrl+Shift+E` dla karty Obraz lub `Ctrl+Shift+X` dla karty Animacja. Otwiera go też Eksportuj… w menu prawego przycisku. Eksportuje to, co pokazuje dokument: pozę, klatkę i siatki.

## Obszar

Jak w Inkscape, przyciski wybierają, co eksportować:

- **Strona**.
- **Rysunek:** wszystko, co widać.
- **Zaznaczenie:** zaznaczone obiekty. Nie można go wybrać bez zaznaczenia, a otwarcie panelu z zaznaczonymi obiektami zaczyna od niego.
- **Własny:** liczby **X, Y, W, H**. Wpisanie liczby przełącza na niego.

**Tylko zaznaczone obiekty** ukrywa wszystko inne, także w większym obszarze.

## Karta Obraz

- **Skala:** piksele na jednostkę dokumentu. **Rozmiar** pokazuje wynik w pikselach.
- **Format:** PNG, WebP (bezstratny) lub SVG (wektor).
- **Tło:** Przezroczyste, Biały, Czarny lub Własny…. SVG go nie ma.
- **Plik**, **Przeglądaj…** i **Eksportuj**.

## Karta Animacja

Zaznacz jedną lub kilka animacji; aktywna jest zaznaczona na początku.

- **Pierwsza klatka, Ostatnia klatka:** zakres.
- **Obrazy:** ile wziąć z zakresu, równomiernie rozłożonych; Wszystkie bierze każdą klatkę. Wiersz poniżej wymienia klatki i szybkość. Pliki animowane i arkusze odtwarzają się z szybkością zachowującą czas trwania. Animacja zapętlona pomija koniec zakresu, aby pętla się nie zacinała; odtwarzana raz zachowuje pierwszą i ostatnią klatkę.
- **Obszar**. W animacji Rysunek i Zaznaczenie obejmują grafikę w każdej klatce, aby nie skakała; tylko Własny pokazuje liczby.
- **Format:** zobacz niżej.
- **Skala**.
- **Margines wewnętrzny:** przezroczyste piksele wokół grafiki, gdy obszar jest dopasowany.
- **Odstęp, Kolumny:** przerwa między komórkami arkusza i ile ich w poziomie. Auto czyni go mniej więcej kwadratowym.
- **Tło**.
- **Folder, Nazwa pliku** i **Eksportuj**.

## Formaty

| Format | Co zapisuje |
|---|---|
| GIF (256 kolorów) | Jeden plik animowany na animację. Nie ma miękkiej przezroczystości, więc wybierz tło dla czystych krawędzi. |
| APNG (pełna alfa) | Jeden plik animowany, z pełnym kolorem i przezroczystością. Zapisuje się jako `.png`, który otwiera każda przeglądarka: APNG to PNG, który się porusza. Arkusz wyeksportowany do tego samego folderu ma tę samą nazwę, więc daj każdemu własny folder. |
| WebP (mały plik) | Jeden plik animowany, bezstratny, z pełnym kolorem i przezroczystością. |
| Klatki PNG | Jeden PNG na obraz. |
| Klatki SVG | Jeden plik wektorowy na obraz. |
| Arkusz + Godot | Jeden arkusz sprite'ów na animację i `.tres`, zasób SpriteFrames dla Godot 4 z każdą animacją, jej fps i pętlą. Trzymaj pliki PNG obok niego i użyj go w AnimatedSprite2D. |
| Arkusz + Unity | Jeden arkusz sprite'ów na animację z `.png.meta`, zaimportowany jako Sprite (Multiple) i już pocięty, z osią pośrodku. Zaznacz sprite'y i przeciągnij je na scenę, aby utworzyć klip. |
| Arkusz + JSON | Arkusz sprite'ów z danymi „JSON Hash” TexturePacker, które czytają Phaser i większość importerów silników. |

Nazwy plików i foldery podążają za projektem, dopóki ich nie zmienisz. Wynik albo przyczyna niepowodzenia pojawia się na dole karty.
