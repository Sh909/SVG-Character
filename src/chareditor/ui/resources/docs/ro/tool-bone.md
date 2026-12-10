# Os

Comandă rapidă: `J`.

Construiește schelete. Vezi [Schelete și legare](guide-skeleton.md) pentru cum lucrează cu desenul.

## Cu mouse-ul

- **Trage** pentru a crea un os. Din vârful unui os creează un copil conectat; în altă parte, un copil al osului selectat sau, fără os selectat, primul os al unui schelet nou.
- **Trage un os** pentru a-l muta, și **Alt+tragere de vârf** pentru a-i schimba direcția și lungimea. Shift fixează la 15°, iar oasele se fixează pe pivoți.
- Un os care nu începe la vârful părintelui arată o linie punctată până la acel vârf, ca în Blender, ca să vezi de ce depinde.

## Taste

Cu un os selectat:

| Tastă | Ce face |
|---|---|
| `G` | Mută osul cu indicatorul. Cu fixarea activă, capul i se lipește de coada altui os, iar un clic acolo îl face copil conectat al acelui os. |
| `R` | Întreabă dacă se rotește în jurul capului sau al cozii, apoi îl rotește cu indicatorul. Shift fixează la 15°. |
| `S` | Îi schimbă lungimea. |
| `E` | Extrudează un os nou din vârful lui. |
| `Shift+D` | Îl duplică împreună cu copiii. |
| `Alt+F` | Îl face să indice în sens opus. |
| `Delete` | Îl elimină împreună cu copiii. |

Cât timp rulează `G`, `R`, `S` sau `E`, tastează o valoare (distanță, grade, factor sau lungime) și apasă `X` sau `Y` pentru a bloca o axă; `Backspace` corectează. Clicul sau `Enter` confirmă; `Esc` sau clicul dreapta anulează. Fiecare este un pas de anulare.

## Meniul clicului dreapta

Fă clic dreapta pe un os:

- **Elimină părintele:** devine os rădăcină și rămâne unde este.
- **Conectează la părinte:** îi mută capul la coada părintelui.
- **Setează părintele:** orice os al scheletului care nu e copilul lui; rămâne unde este.
- **Mută (G), Rotește (R), Lungime (S), Extrudează (E), Duplică (Shift+D)**.
- **Subdivide:** un lanț pe aceeași linie. Desenul legat și cheile rămân cu prima bucată.
- **Schimbă direcția (Alt+F)**.
- **Simetrizează (.L / .R):** oglindește un os numit `.L` sau `.R`, și copiii lui, față de primul os rădăcină. Rulează din nou după editarea unei părți.
- **Redenumește…** și **Șterge osul**.
