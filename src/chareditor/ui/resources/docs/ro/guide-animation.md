# Animație

Animațiile aparțin documentului, deci o animație poate mișca mai multe schelete, cum ar fi un personaj și arma lui. Creează-le în [Cronologie](panel-timeline.md).

## Chei

Cu **Cheie automată** activată, implicit, punerea unui os în poză îi pune cheie în cadrul curent. Dezactivată, schimbările rămân în așteptare până la Inserează cheie (`K`), care pune cheie pe osul selectat și pe cele modificate; mersul la alt cadru renunță la ce nu a primit cheie.

Între chei, poza este interpolată. Înainte de prima cheie și după ultima, se menține cea mai apropiată. Pentru o buclă care nu are nevoie de o cheie ca să revină, activează **Închide** în Cronologie.

## Interpolare

Fă clic dreapta pe o cheie pentru a alege cum continuă spre următoarea:

- **Neted (limitat):** implicit. O curbă netedă prin chei care nu le depășește niciodată, deci nu sare.
- **Neted (TCB):** o curbă netedă modelată de tensiunea, continuitatea și înclinarea cheii, de la -1 la 1, în Setări TCB…. Cu toate la 0 poate depăși puțin un vârf.
- **Liniar, Intrare și ieșire lină** sau **Pas (menține)**.

## Ce se poate anima

- **Oase,** cu instrumentul Poză.
- **Plase,** cu [instrumentele de plasă](tool-mesh.md): o mutare pune cheie în cadrul curent.
- **Opacitate și culori uniforme,** pentru sclipiri de daune, estompări și schimbări de culoare: în modul poză cu o animație, schimbarea opacității, a unei umpleri uniforme sau a unui contur uniform al obiectelor selectate pune cheie în cadrul curent, în loc să schimbe desenul. Se aplică panoului, paletei și pipetei. Opacitatea unui grup o înmulțește pe cea a tot ce conține. Gradienții și „fără vopsea” nu se animă: acele schimbări editează în continuare desenul, ca lățimea conturului.
- **Vizibilitate și schimbarea sprite-urilor:** vezi [Schimbarea sprite-urilor și lip-sync](guide-swaps.md).

Pentru ca mișcarea să fie calculată pentru tine, vezi [Generarea mișcării](guide-motion.md).

## Cadre-cheie

Marcaje cu nume pentru pozele principale ale unei animații, cum ar fi contact și trecere, ca în Synfig. Apar ca triunghiuri pe riglă. Adaugă unul cu **+ Cadru-cheie**, sau cu clic dreapta pe riglă. Un cadru-cheie nu adaugă chei de la sine. `Left` și `Right` sar între ele.

- **Trage un cadru-cheie pentru a schimba sincronizarea:** cheile din cadrul lui se mută odată cu el, cheile dintre el și cadrele-cheie vecine se întind sau se comprimă în timp, de la cadrul 0 când nu există unul înainte, iar după ultimul cadru-cheie se deplasează cu el. Cheile comprimate pe un cadru păstrează una. Cadrele-cheie inactive, gri, se mută singure.
- **Duplică în cadrul…** pune cheie pe fiecare pistă în alt cadru cu ce arată cadrul-cheie.
- **Blocare ◀ și Blocare ▶,** active implicit și reținute: punerea unei chei între două cadre-cheie pune mai întâi o cheie pe pistă la cadrul-cheie anterior sau următor cu ce arăta acolo, ca pozele cadrelor-cheie să nu se schimbe.

## Redare

Folosește butonul Redă sau `Space`. `Ctrl+Left` și `Ctrl+Right` parcurg cadrele.
