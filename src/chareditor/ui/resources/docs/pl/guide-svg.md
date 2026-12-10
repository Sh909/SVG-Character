# Pliki SVG

## Otwieranie i import

- **Plik ▸ Otwórz…** otwiera `.svg` jako nowy, niezapisany dokument.
- **Plik ▸ Importuj…** dodaje jedną grupę na warstwę SVG do bieżącej warstwy.

Tekst płynny, tekst na ścieżce, obrazy, filtry, wzorki, znaczniki i kreski nie są obsługiwane: są pomijane i wymieniane w ostrzeżeniu. Tekst z kilkoma stylami przyjmuje pierwszy.

## Eksport

Panel [Eksportuj](panel-export.md) zapisuje standardowy SVG, z warstwami i typami węzłów Inkscape'a, więc może krążyć między aplikacjami. Zapisuje to, co widzisz, w pozie w trybie pozy. Teksty to elementy `<text>` lub kontury, jeśli „Eksportuj tekst jako ścieżki” jest włączone w [Preferencjach](panel-preferences.md).

## Zgięte gradienty

Żaden gradient SVG nie może podążać za krzywą. Dlatego gradient zginany przez [siatkę](tool-mesh.md) zapisuje się jako cienkie jednolite pasy w przycięciu, około 80 KB na kształt, co może być nieco widoczne przy dużym powiększeniu. Gradient, którego siatka nie zmienia, pozostaje prawdziwym gradientem.
