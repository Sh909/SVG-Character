# Meniuri

Fiecare intrare din fiecare meniu. Panourile pe care le deschide un meniu au propria pagină.

## Fișier

| Intrare | Comandă rapidă | Ce face |
|---|---|---|
| Nou | `Ctrl+N` | Începe un proiect gol. |
| Deschide… | `Ctrl+O` | Deschide un proiect `.chrproj`, sau un `.svg` ca document nou nesalvat. |
| Salvează | `Ctrl+S` | Salvează proiectul. |
| Salvează ca… | `Ctrl+Shift+S` | Salvează proiectul sub alt nume. |
| Importă… | `Ctrl+I` | Adaugă un SVG în acest document, cu un grup pe strat SVG. Vezi [Fișiere SVG](guide-svg.md). |
| Exportă… | `Ctrl+Shift+E` | Deschide panoul [Exportă](panel-export.md) pe fila Imagine. |
| Exportă animația… | `Ctrl+Shift+X` | Deschide panoul Exportă pe fila Animație. |
| Proprietățile documentului… | `Ctrl+Shift+D` | Deschide [Proprietățile documentului](panel-document.md). |
| Închide | `Ctrl+Q` | Închide aplicația, întrebând mai întâi despre modificările nesalvate. |

## Editare

| Intrare | Comandă rapidă | Ce face |
|---|---|---|
| Anulează | `Ctrl+Z` | Anulează ultimul pas. |
| Refă | `Ctrl+Shift+Z` | Îl reface (funcționează și `Ctrl+Y`). |
| Decupează | `Ctrl+X` | Copiază selecția și o șterge. |
| Copiază | `Ctrl+C` | Copiază selecția. |
| Lipește | `Ctrl+V` | Lipește, puțin mai departe de original. |
| Lipește pe loc | `Ctrl+Alt+V` | Lipește unde era originalul. |
| Duplică | `Ctrl+D` | Copiază selecția chiar deasupra ei. |
| Șterge | `Del` | Șterge selecția (funcționează și `Backspace`). |
| Selectează tot | `Ctrl+A` | Selectează toate obiectele care nu sunt ascunse sau blocate, în toate straturile. |
| Deselectează | | Nu selectează nimic (`Esc` cu Selectorul). |
| Potrivește pagina la selecție | `Ctrl+Shift+R` | Potrivește pagina la selecție, sau la desen dacă nu e nimic selectat. |
| Preferințe… | `Ctrl+Shift+P` | Deschide [Preferințe](panel-preferences.md). |
| Permite conexiunea IA | | Lasă o IA să editeze documentul deschis. Vezi [IA și linia de comandă](ai-and-cli.md). |

## Vizualizare

| Intrare | Comandă rapidă | Ce face |
|---|---|---|
| Zoom ▸ Mărește | `+` | Mărește vederea. |
| Zoom ▸ Micșorează | `-` | Micșorează vederea. |
| Zoom ▸ Zoom 1:1 | `1` | O unitate de document este un pixel de ecran. |
| Zoom ▸ Zoom la selecție | `3` | Încadrează selecția în vedere. |
| Zoom ▸ Zoom la desen | `4` | Încadrează tot desenul în vedere. |
| Zoom ▸ Zoom la pagină | `5` | Încadrează pagina în vedere. |
| Zoom ▸ Centrează pagina | `Ctrl+4` | Centrează pagina fără a schimba zoomul. |
| Arată/Ascunde ▸ Bara de comenzi | | Arată sau ascunde bara de comenzi. |
| Arată/Ascunde ▸ Bara de controale a instrumentului | | Arată sau ascunde opțiunile instrumentului. |
| Arată/Ascunde ▸ Trusă de instrumente | | Arată sau ascunde instrumentele. |
| Arată/Ascunde ▸ Rigle | `Ctrl+R` | Arată sau ascunde riglele. |
| Arată/Ascunde ▸ Paletă | | Arată sau ascunde culorile. |
| Arată/Ascunde ▸ Bara de stare | | Arată sau ascunde bara de stare. |
| Grila paginii | `#` | Arată sau ascunde grila. |
| Fixare ▸ Activează fixarea | `%` | Activează și dezactivează [fixarea](interface.md). |
| Fixare ▸ Grilă | | Fixează la grilă, cât timp se vede. |
| Fixare ▸ Noduri | | Fixează la nodurile căilor. |
| Fixare ▸ Marginile obiectelor | | Fixează la contururi. |
| Fixare ▸ Casete de încadrare | | Fixează la colțurile, mijloacele și centrele casetelor. |
| Fixare ▸ Pagină | | Fixează la pagină. |

## Strat

| Intrare | Comandă rapidă | Ce face |
|---|---|---|
| Straturi și obiecte… | `Ctrl+Shift+L` | Deschide [Straturi și obiecte](panel-layers.md). |
| Adaugă strat | `Ctrl+Shift+N` | Adaugă un strat. |
| Redenumește stratul… | | Redenumește stratul curent. |
| Duplică stratul curent | | Copiază stratul curent cu conținutul lui. |

## Obiect

| Intrare | Comandă rapidă | Ce face |
|---|---|---|
| Straturi și obiecte… | `Ctrl+Shift+L` | Deschide acel panou. |
| Umplere și contur… | `Ctrl+Shift+F` | Deschide [Umplere și contur](panel-fill-stroke.md). |
| Text și font… | `Ctrl+Shift+T` | Deschide [Text și font](panel-text.md). |
| Transformă… | `Ctrl+Shift+M` | Deschide [Transformă](panel-transform.md). |
| Aliniază și distribuie… | `Ctrl+Shift+A` | Deschide [Aliniază și distribuie](panel-align.md). |
| Grupează | `Ctrl+G` | Pune obiectele selectate într-un grup. |
| Degrupează | `Ctrl+Shift+G` | Dizolvă grupurile selectate (funcționează și `Ctrl+U`). |
| Grup de comutare | | Face un grup să arate câte un copil. Vezi [Schimbarea sprite-urilor](guide-swaps.md). |
| Copilul următor al comutării | `Alt+.` | Arată copilul următor. |
| Copilul anterior al comutării | `Alt+,` | Arată copilul anterior. |
| Decupare ▸ Setează decuparea | | Arată doar ce e în interiorul obiectului de sus. Vezi [Decupare și mască](guide-clip-mask.md). |
| Decupare ▸ Eliberează decuparea | | Pune decuparea înapoi în desen. |
| Mască ▸ Setează masca | | Folosește luminozitatea obiectului de sus ca opacitate. |
| Mască ▸ Eliberează masca | | Pune masca înapoi în desen. |
| Ridică în vârf | `Home` | Mută selecția deasupra tuturor în stratul ei. |
| Ridică | `PgUp` | O urcă un pas. |
| Coboară | `PgDown` | O coboară un pas. |
| Coboară la bază | `End` | O mută sub toate în stratul ei. |
| Rotește cu 90° orar | `Ctrl+]` | O rotește în sens orar. |
| Rotește cu 90° antiorar | `Ctrl+[` | O rotește în sens antiorar. |
| Oglindește pe orizontală | `H` | O oglindește de la stânga la dreapta. |
| Oglindește pe verticală | `V` | O oglindește de sus în jos. |

## Cale

Toate acestea sunt explicate în [Căi și operații booleene](guide-paths.md).

| Intrare | Comandă rapidă | Ce face |
|---|---|---|
| Obiect în cale | `Ctrl+Shift+C` | Transformă formele și textele în căi editabile. |
| Contur în cale | `Ctrl+Alt+C` | Transformă un contur într-o formă umplută. |
| Reuniune | `Ctrl++` | Unește obiectele într-unul. |
| Diferență | `Ctrl+-` | Taie obiectul de sus din cel de dedesubt. |
| Intersecție | `Ctrl+*` | Păstrează ce au în comun. |
| Excludere | `Ctrl+^` | Păstrează ce nu au în comun. |
| Diviziune | `Ctrl+/` | Taie obiectele de dedesubt în bucăți umplute de-a lungul celui de sus. |
| Taie calea | `Ctrl+Alt+/` | Împarte contururile lor de-a lungul celui de sus. |
| Combină | `Ctrl+K` | Adună obiectele într-o singură cale. |
| Separă | `Ctrl+Shift+K` | Pune fiecare subcale în propria cale. |
| Simplifică | `Ctrl+L` | Elimină noduri, păstrând colțurile ascuțite. |
| Inversează | | Inversează direcția căii. |

## Text

| Intrare | Comandă rapidă | Ce face |
|---|---|---|
| Text și font… | `Ctrl+Shift+T` | Deschide [Text și font](panel-text.md). |

## Schelet

| Intrare | Comandă rapidă | Ce face |
|---|---|---|
| Modul poză | `Ctrl+Tab` | Comută între editare și poză. |
| Arată oasele | `Ctrl+Shift+H` | Arată sau ascunde oasele. |
| Leagă de os | `Ctrl+P` | Face obiectele selectate să urmeze osul selectat. Vezi [Schelete și legare](guide-skeleton.md). |
| Leagă lin de schelet | `Ctrl+Alt+P` | Face oasele scheletului să îndoaie o formă. |
| Dezleagă de os | | Eliberează obiectele selectate. |
| Resetează poza de legare | | Readuce oasele în repaus. |
| Oase… | `Ctrl+Shift+J` | Deschide panoul [Oase](panel-bones.md). |

## Animație

| Intrare | Comandă rapidă | Ce face |
|---|---|---|
| Redă / Pauză | `Space` | Redă sau pune pauză animației. Ținut apăsat și tras pe pânză, deplasează vederea. |
| Cadrul anterior | `Ctrl+Left` | Merge un cadru înapoi. |
| Cadrul următor | `Ctrl+Right` | Merge un cadru înainte. |
| Inserează cheie | `K` | Pune cheie pe osul selectat și pe cele modificate. |
| Cheie automată | | Pune cheie pe fiecare poză pe măsură ce o faci. |
| Adaugă cadru-cheie | | Marchează acest cadru drept cadru-cheie. Vezi [Animație](guide-animation.md). |
| Cadrul-cheie anterior | `Left` | Merge la cadrul-cheie dinainte. Vezi [Interfața](interface.md) pentru când un instrument folosește săgețile. |
| Cadrul-cheie următor | `Right` | Merge la cadrul-cheie de după. |
| Blochează cadrul-cheie anterior | | Păstrează ce arată cadrul-cheie dinainte când pui chei după el. |
| Blochează cadrul-cheie următor | | Păstrează ce arată cadrul-cheie de după când pui chei înaintea lui. |
| Generează mișcare… | | Pune chei de undă, plutire, puls sau legănare. Vezi [Generarea mișcării](guide-motion.md). |
| Importă lip-sync… | | Pune chei pe o gură dintr-un fișier Papagayo sau Rhubarb. Vezi [Schimbarea sprite-urilor](guide-swaps.md). |
| Cronologie… | `Ctrl+Alt+T` | Deschide [Cronologie](panel-timeline.md). |

## Ajutor

| Intrare | Comandă rapidă | Ce face |
|---|---|---|
| Documentație | | Deschide această fereastră. |
| Despre | | Spune ce este programul. |
