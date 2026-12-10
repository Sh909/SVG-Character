# Szkielety i wiązanie

Dokument może mieć kilka niezależnych szkieletów. W **trybie edycji** rysujesz i budujesz je [narzędziem Kość](tool-bone.md); w **trybie pozy** (`Ctrl+Tab`) ustawiasz ich pozy [narzędziem Poza](tool-pose.md). Poza nigdy nie zmienia rysunku, a Szkielet ▸ Przywróć pozę wiązania cofa wszystko.

## Wiązanie sztywne

Do części, które się nie zginają, jak przedramię.

Selektorem zaznacz obiekty lub grupy, Shift+klik na kości, a potem naciśnij `Ctrl+P` (Szkielet ▸ Przypnij do kości) albo użyj panelu [Kości](panel-bones.md). Odepnij od kości je uwalnia.

Najpierw przesuń środek obrotu na staw: zobacz [Selektor](tool-select.md).

## Wiązanie płynne

Do jednego ciągłego kształtu, jak całe ramię lub ogon.

Zaznacz kształt i naciśnij `Ctrl+Alt+P` (Szkielet ▸ Przypnij płynnie do szkieletu). Zginają go wszystkie kości szkieletu zaznaczonej kości lub jedynego szkieletu. Wagi są automatyczne, według odległości od kości w spoczynku, więc edycja rysunku nigdy ich nie psuje, a dodatkowe węzły nie są potrzebne.

## Warto wiedzieć

- Pozy i klucze są zapisywane względem pozy spoczynkowej, więc przesunięcie lub skierowanie kości w trybie edycji po animowaniu przenosi się na każdy klucz.
- Rozgrupowanie grupy przypiętej do kości przypina zamiast niej każde jej dziecko.
- Eksport SVG zapisuje to, co widzisz, w pozie w trybie pozy. Sam szkielet zapisuje się w projekcie `.chrproj`.
- Projekty zapisane przez starsze wersje są konwertowane przy otwieraniu i wyglądają tak samo. Po ponownym zapisaniu nie otworzą się już w tych starszych wersjach.
