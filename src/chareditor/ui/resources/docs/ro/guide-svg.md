# Fișiere SVG

## Deschidere și import

- **Fișier ▸ Deschide…** deschide un `.svg` ca document nou nesalvat.
- **Fișier ▸ Importă…** adaugă un grup pe strat SVG la stratul curent.

Textul fluid, textul pe cale, imaginile, filtrele, modelele, marcajele și liniile întrerupte nu sunt acceptate: sunt omise și listate într-un avertisment. Un text cu mai multe stiluri îl ia pe primul.

## Export

Panoul [Exportă](panel-export.md) scrie SVG standard, cu straturi și tipuri de noduri Inkscape, deci poate merge și veni cu Inkscape. Scrie ce vezi, în poză în modul poză. Textele sunt elemente `<text>`, sau contururi dacă „Exportă textul ca și căi” este activat în [Preferințe](panel-preferences.md).

## Gradienți îndoiți

Niciun gradient SVG nu poate urma o curbă. Așa că un gradient îndoit de o [plasă](tool-mesh.md) se scrie ca benzi subțiri uniforme într-o decupare, cam 80 KB pe formă, ceea ce se poate vedea puțin la zoom mare. Un gradient lăsat în repaus de plasă rămâne un gradient real.
