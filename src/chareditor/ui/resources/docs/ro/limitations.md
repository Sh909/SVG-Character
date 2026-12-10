# Limitări cunoscute

## Plase

- Decupările și măștile nu se îndoaie.
- Lățimea conturului rămâne constantă.
- Aplică refuză un gradient îndoit.
- Inversează, Simplifică și Separă renunță la plasă: aplic-o mai întâi.
- Instrumentul Nod editează nodurile în repaus.
- Punctele plasei nu pot urma încă oasele.

## Oase

- Cu legarea lină, îndoirile peste circa 120° strâng forma.
- Gradienții, decupările și măștile nu se îndoaie cu oasele netede, iar lățimea conturului rămâne constantă.
- Nu există greutăți manuale, nici încă cinematică inversă.
- Decuparea unui grup nu urmează un copil legat care se îndepărtează de grup.
- Rotirea oaselor cu părinți scalați neuniform le poate înclina.

## Animație

- Nu există onion skin, nici mânere Bézier pentru tranziții.
- Cheile se editează pe rând.
- Gradienții nu se animă.
- Opacitatea unui grup înmulțește fiecare element, deci piesele suprapuse se văd unele prin altele în timpul estompării.
- Panoul Straturi face gri copiii comutării după copilul stocat, nu cel animat.
- Sunetul lip-sync nu se redă.

## Fișiere

- Importul SVG omite textul fluid, imaginile, filtrele, modelele, marcajele și liniile întrerupte, și anunță acest lucru.
- Un GIF nu are transparență fină.
- Exportul pentru Unity creează sprite-uri tăiate, dar încă niciun AnimationClip.

## Editare

- Nu există mânere de înclinare; folosește [Transformă](panel-transform.md).
- Unește funcționează doar pe două noduri finale ale aceleiași căi.
- Vopseaua conturului se editează ca o culoare uniformă în panou.
- Lipește deplasează copia în loc să lipească la cursor.
