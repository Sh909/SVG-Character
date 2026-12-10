# Primii pași

Character Editor creează resurse SVG pentru jocuri video, cum ar fi personaje, recuzită și elemente de interfață, și le animă cu oase 2D. Este organizat ca Inkscape și îi păstrează comenzile rapide, așa că utilizatorii Inkscape se vor simți ca acasă.

## Primul tău personaj animat

1. **Desenează părțile.** Apasă `R` pentru instrumentul [Dreptunghi](tool-shapes.md) și trage pe pagină, apoi `E` pentru Elipsă. Fă clic pe o culoare din paleta de jos pentru a umple selecția, și Shift+clic pentru a-i seta conturul.
2. **Grupează ce se mișcă împreună.** Apasă `S` pentru [Selector](tool-select.md), selectează câteva obiecte, fă clic dreapta pe ele și alege Grupează.
3. **Construiește un schelet.** Apasă `J` pentru instrumentul [Os](tool-bone.md) și trage de la o articulație la următoarea. Tragerea din vârful unui os creează un copil conectat.
4. **Leagă desenul.** Cu Selectorul, selectează o parte, Shift+clic pe osul ei și apasă `Ctrl+P`. Vezi [Schelete și legare](guide-skeleton.md).
5. **Animă.** În [Cronologie](panel-timeline.md) apasă Nouă. Mergi la un cadru și, cu instrumentul [Poză](tool-pose.md) (`O`), trage un os: cu Cheie automată activată, acolo se pune o cheie. Apasă Redă pentru a privi.
6. **Sau generează mișcarea.** Selectează un obiect și folosește Animație ▸ Generează mișcare… pentru o [undă, plutire, puls sau legănare](guide-motion.md), fără chei de calculat.
7. **Exportă.** Apasă `Ctrl+Shift+X` pentru panoul [Exportă](panel-export.md): un GIF, cadre sau o foaie de sprite-uri pentru Godot sau Unity.

Salvează-ți munca cu `Ctrl+S`. Proiectele sunt fișiere `.chrproj`.

## Două moduri

- **Modul de editare** este locul unde desenezi și construiești schelete.
- **Modul poză** (`Ctrl+Tab`) este locul unde pui în poză și animezi. Poza nu schimbă niciodată desenul: schimbă doar felul în care e afișat, iar Resetează poza de legare readuce totul.

Alegerea unei animații în Cronologie intră în modul poză. Instrumentele Poză, Zoom, Măsoară, Deformare cu plasă și Plasă de contur funcționează acolo; celelalte revin la modul de editare.

## Unde să mergi mai departe

- [Interfața](interface.md): părțile ferestrei.
- [Meniuri](menus.md): ce face fiecare intrare de meniu.
- [Comenzi rapide de la tastatură](shortcuts.md): toate pe o singură pagină.
- Caută cu caseta din stânga sus a acestei ferestre (`Ctrl+F`).
