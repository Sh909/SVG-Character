# Znane ograniczenia

## Siatki

- Przycięcia i maski się nie zginają.
- Szerokość konturu pozostaje stała.
- Zastosuj odrzuca zgięty gradient.
- Odwróć, Uprość i Rozdziel usuwają siatkę: najpierw ją zastosuj.
- Narzędzie Węzeł edytuje węzły w spoczynku.
- Punkty siatki nie mogą jeszcze podążać za kośćmi.

## Kości

- Przy wiązaniu płynnym zgięcia ponad około 120° ściskają kształt.
- Gradienty, przycięcia i maski nie zginają się z kośćmi płynnymi, a szerokość konturu pozostaje stała.
- Nie ma ręcznych wag ani jeszcze kinematyki odwrotnej.
- Przycięcie grupy nie podąża za przypiętym dzieckiem oddalającym się od grupy.
- Obracanie kości z nierównomiernie skalowanymi rodzicami może je przekrzywić.

## Animacja

- Nie ma skórki cebuli ani uchwytów łagodzenia Béziera.
- Klucze edytuje się pojedynczo.
- Gradienty nie są animowane.
- Krycie grupy mnoży każdy element, więc nakładające się elementy prześwitują przez siebie podczas zanikania.
- Panel Warstwy wyszarza dzieci przełącznika według zapisanego dziecka, nie animowanego.
- Dźwięk lip-sync nie jest odtwarzany.

## Pliki

- Import SVG pomija tekst płynny, obrazy, filtry, wzorki, znaczniki i kreski, i o tym informuje.
- GIF nie ma miękkiej przezroczystości.
- Eksport do Unity tworzy pocięte sprite'y, ale jeszcze nie AnimationClip.

## Edycja

- Nie ma uchwytów pochylenia; użyj [Przekształć](panel-transform.md).
- Połącz działa tylko na dwóch węzłach końcowych tej samej ścieżki.
- Farbę konturu edytuje się w panelu jako kolor jednolity.
- Wklej przesuwa kopię zamiast wklejać przy kursorze.
