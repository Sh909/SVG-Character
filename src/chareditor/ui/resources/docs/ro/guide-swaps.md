# Schimbarea sprite-urilor și lip-sync

## Chei de vizibilitate

Selectează obiecte în [Straturi și obiecte](panel-layers.md), și apasă **Arată** sau **Ascunde** în Cronologie pentru a le comuta de la cadrul curent. Înainte de prima cheie de vizibilitate a unui obiect, acesta apare cum îl stochează desenul.

## Grupuri de comutare

Calea mai ușoară de a schimba sprite-uri, cum ar fi forme de gură, mâini deschise și închise, sau ochi.

1. Pune variantele părții într-un grup.
2. Folosește Obiect ▸ Grup de comutare, sau clic dreapta pe el în panoul Straturi. Atunci arată un singur copil; ceilalți sunt gri în panou.
3. Alege copilul arătat cu clic dreapta ▸ Arată în comutare în panoul Straturi, sau cu Obiect ▸ Copilul următor al comutării (`Alt+.`) și Copilul anterior al comutării (`Alt+,`), pe grup sau pe unul dintre copiii lui.

În modul poză cu o animație, fiecare schimbare pune cheie în cadrul curent, într-un rând „⇄” al Cronologiei; ține indicatorul pe o cheie pentru a vedea copilul pe care îl arată. Altfel, schimbă copilul arătat implicit de grup. Oasele, decupările și exportul funcționează ca la orice grup.

## Lip-sync

Animație ▸ Importă lip-sync…:

1. Selectează grupul de comutare al gurii.
2. Deschide un fișier Papagayo `.pgo` sau un fișier Rhubarb Lip Sync (`.tsv`, `.xml`, `.json`). Rhubarb creează unul automat dintr-un `.wav`.
3. Un tabel arată fiecare fonem cu gura corespunzătoare, completat după nume, fără a ține cont de majuscule; `rest`, `X` și `closed` contează ca aceeași formă. Schimbă oricare, sau alege „păstrează gura anterioară”.

Cheile încep la cadrul ales, implicit cel curent, și înlocuiesc cheile grupului pe acea porțiune. Animația crește dacă e nevoie. Sunetul nu se redă.
