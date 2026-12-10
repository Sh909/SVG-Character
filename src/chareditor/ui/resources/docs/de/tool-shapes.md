# Rechteck, Ellipse, Stern, Spirale

Ziehe auf der Leinwand, um zu zeichnen. Shift behält die Proportionen, und Ctrl zeichnet von der Mitte aus. Neue Formen übernehmen den aktuellen Stil und lassen sich später skalieren, ohne ihre Art zu verlieren.

## Rechteck

Tastenkürzel: `R` oder `F4`.

Werkzeugsteuerung:

- **Rx, Ry:** die Radien der abgerundeten Ecken.

## Ellipse / Bogen

Tastenkürzel: `E` oder `F5`.

Zeichnet eine Ellipse in den aufgezogenen Rahmen; Shift ergibt einen Kreis. Es hat keine Werkzeugsteuerung.

## Stern / Polygon

Tastenkürzel: `*` oder `Shift+F9`.

Ziehe von der Mitte aus; die erste Ecke folgt dem Zeiger, und Shift rastet ihren Winkel auf 15° ein.

Werkzeugsteuerung:

- **Stern:** ein Stern, wenn eingeschaltet, sonst ein regelmäßiges Polygon.
- **Ecken:** wie viele.
- **Radienverhältnis:** wie weit innen die inneren Punkte eines Sterns liegen.

## Spirale

Tastenkürzel: `I` oder `F9`.

Ziehe von der Mitte aus; das äußere Ende folgt dem Zeiger, und Shift rastet seinen Winkel auf 15° ein. Spiralen werden in SVG als Inkscape-Spiralen gespeichert, sodass Inkscape sie weiter bearbeiten kann.

Werkzeugsteuerung:

- **Windungen:** die Anzahl der Umdrehungen.
- **Divergenz:** wie viel dichter oder lockerer die äußeren Umdrehungen sind; 1 ist gleichmäßig.
- **Innenradius:** der Radius der innersten Umdrehung, relativ zur Größe der Spirale.
