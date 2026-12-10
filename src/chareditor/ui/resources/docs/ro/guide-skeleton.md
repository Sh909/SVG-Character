# Schelete și legare

Un document poate avea mai multe schelete independente. În **modul de editare** desenezi și le construiești cu [instrumentul Os](tool-bone.md); în **modul poză** (`Ctrl+Tab`) le pui în poză cu [instrumentul Poză](tool-pose.md). Poza nu schimbă niciodată desenul, iar Schelet ▸ Resetează poza de legare readuce totul.

## Legare rigidă

Pentru părți care nu se îndoaie, cum ar fi un antebraț.

Cu Selectorul, selectează obiectele sau grupurile, Shift+clic pe os, apoi apasă `Ctrl+P` (Schelet ▸ Leagă de os), sau folosește panoul [Oase](panel-bones.md). Dezleagă de os le eliberează.

Mută mai întâi centrul de rotație pe articulație: vezi [Selector](tool-select.md).

## Legare lină

Pentru o formă continuă, cum ar fi un braț întreg sau o coadă.

Selectează forma și apasă `Ctrl+Alt+P` (Schelet ▸ Leagă lin de schelet). Toate oasele scheletului osului selectat, sau ale singurului schelet, o îndoaie. Greutățile sunt automate, după distanța față de oasele în repaus, deci editarea desenului nu le strică niciodată și nu sunt necesare noduri în plus.

## De știut

- Pozele și cheile sunt stocate relativ la poza de repaus, deci mutarea sau orientarea unui os în modul de editare după animare se transmite la fiecare cheie.
- Degruparea unui grup legat de un os leagă în schimb fiecare copil al lui.
- Exportul SVG scrie ce vezi, în poză în modul poză. Scheletul însuși se salvează în proiectul `.chrproj`.
- Proiectele salvate de versiuni mai vechi sunt convertite la deschidere și arată la fel. Odată salvate din nou, nu se mai deschid în acele versiuni vechi.
