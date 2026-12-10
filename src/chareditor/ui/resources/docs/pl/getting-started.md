# Pierwsze kroki

Character Editor tworzy zasoby SVG do gier wideo, takie jak postacie, rekwizyty i elementy interfejsu, i animuje je za pomocą kości 2D. Układ jest podobny do Inkscape'a i zachowuje jego skróty, więc użytkownicy Inkscape'a poczują się jak w domu.

## Twoja pierwsza animowana postać

1. **Narysuj części.** Naciśnij `R`, aby wybrać narzędzie [Prostokąt](tool-shapes.md), i przeciągnij po stronie, a potem `E` dla Elipsy. Kliknij kolor w palecie na dole, aby wypełnić zaznaczenie, a Shift+klik, aby ustawić kontur.
2. **Zgrupuj to, co porusza się razem.** Naciśnij `S`, aby wybrać [Selektor](tool-select.md), zaznacz kilka obiektów, kliknij je prawym przyciskiem i wybierz Grupuj.
3. **Zbuduj szkielet.** Naciśnij `J`, aby wybrać narzędzie [Kość](tool-bone.md), i przeciągnij od jednego stawu do następnego. Przeciągnięcie od czubka kości tworzy połączone dziecko.
4. **Przypnij rysunek.** Selektorem zaznacz część, Shift+klik na jej kości i naciśnij `Ctrl+P`. Zobacz [Szkielety i wiązanie](guide-skeleton.md).
5. **Animuj.** Na [Osi czasu](panel-timeline.md) naciśnij Nowa. Przejdź do klatki i narzędziem [Poza](tool-pose.md) (`O`) przeciągnij kość: przy włączonym Automatycznym kluczu powstaje tam klucz. Naciśnij Odtwórz, aby zobaczyć efekt.
6. **Albo wygeneruj ruch.** Zaznacz obiekt i użyj Animacja ▸ Generuj ruch…, aby uzyskać [falę, unoszenie, puls lub kołysanie](guide-motion.md) bez obliczania kluczy.
7. **Wyeksportuj.** Naciśnij `Ctrl+Shift+X`, aby otworzyć panel [Eksportuj](panel-export.md): GIF, klatki lub arkusz sprite'ów dla Godot albo Unity.

Zapisz pracę za pomocą `Ctrl+S`. Projekty to pliki `.chrproj`.

## Dwa tryby

- **Tryb edycji** służy do rysowania i budowania szkieletów.
- **Tryb pozy** (`Ctrl+Tab`) służy do ustawiania póz i animowania. Poza nigdy nie zmienia rysunku: zmienia tylko sposób jego wyświetlania, a Przywróć pozę wiązania cofa wszystko.

Wybranie animacji na Osi czasu włącza tryb pozy. Działają w nim narzędzia Poza, Powiększenie, Miarka, Deformacja siatką i Siatka konturu; pozostałe wracają do trybu edycji.

## Co dalej

- [Interfejs](interface.md): części okna.
- [Menu](menus.md): co robi każda pozycja menu.
- [Skróty klawiszowe](shortcuts.md): wszystkie na jednej stronie.
- Szukaj w polu w lewym górnym rogu tego okna (`Ctrl+F`).
