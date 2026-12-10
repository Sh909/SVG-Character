# Cronologie

Deschide-o cu `Ctrl+Alt+T`. Stă în partea de jos a ferestrei; trage-i marginea de sus pentru a-i schimba înălțimea. Vezi [Animație](guide-animation.md) pentru cum funcționează cheile.

## Primul rând: animația

- Lista alege animația, ceea ce intră în modul poză. **(niciuna: poză liberă)** revine la poza liberă a fiecărui schelet.
- **Nouă, Duplică, Redenumește, Șterge**.
- **fps:** cadre pe secundă.
- **cadre:** cât de lungă este.
- **Buclă:** începe din nou la sfârșit.
- **Închide:** ultimele chei ale fiecărei piste continuă spre primele, deci o buclă nu are nevoie de o cheie ca să revină, iar curba trece lin prin îmbinare.

## Al doilea rând: redare și chei

- Butoanele primului, anteriorului, următorului și ultimului cadru, **Redă** (`Space`) și **Cadru**. `Ctrl+Left` și `Ctrl+Right` parcurg cadrele, iar `Left` și `Right` cadrele-cheie.
- **Arată oasele:** ascunde oasele pe pânză, ca personajul, sau ce se animă, să se vadă fără ele (`Ctrl+Shift+H`).
- **Cheie automată:** punerea unui os în poză îi pune cheie în cadrul curent. Dezactivată, schimbările rămân în așteptare până la **Cheie (K)**, iar mersul la alt cadru le renunță.
- **Arată, Ascunde:** pun cheie de vizibil sau ascuns pe obiectele selectate de la acest cadru.
- **+ Cadru-cheie:** marchează acest cadru drept cadru-cheie.
- **Blocare ◀, Blocare ▶:** punerea unei chei între două cadre-cheie pune mai întâi o cheie pe pistă la cadrul-cheie anterior sau următor cu ce arăta acolo, ca pozele cadrelor-cheie să nu se schimbe.

## Rândurile

Fiecare os sau proprietate animată are un rând. Un rând „⇄” este un grup de comutare, unul „◐” o proprietate animată și unul „▦” o plasă.

- **Fă clic pe un cadru** pentru a merge acolo, și trage pentru a parcurge.
- **Trage o cheie** pentru a o muta. `Delete` elimină cheia selectată.
- **Cheile arată cum continuă:** romburile sunt liniare, pătratele rotunjite netede (cu un punct: TCB), cercurile lin și pătratele în pas.
- **Clic dreapta pe o cheie** pentru a-i alege interpolarea, cu Setări TCB… pentru tensiune, continuitate și înclinare, sau Șterge cheia.

## Rigla

Cadrele-cheie sunt triunghiuri pe riglă, cu o linie punctată prin rânduri.

- **Dublu clic pe unul** pentru a-l redenumi.
- **Trage unul** pentru a schimba sincronizarea: vezi [Animație](guide-animation.md).
- **Clic dreapta pe riglă** pentru a adăuga unul, și clic dreapta pe unul pentru Redenumește…, Activ, Duplică în cadrul…, Șterge cadrul-cheie și Șterge cadrul-cheie și cheile lui.
