# Generarea mișcării

Animație ▸ Generează mișcare… pune cheile unei mișcări pe obiectele selectate sau pe osul selectat, așa că niciun punct nu trebuie calculat de mână. Alege mai întâi o animație în [Cronologie](panel-timeline.md). Este un singur pas de anulare.

Un obiect fără plasă primește una cu 16 puncte pe contur. Pentru a controla punctele, creează mai întâi [plasa](tool-mesh.md).

## Mișcările

| Mișcare | Ce face | Pe un os |
|---|---|---|
| Undă | Crestele parcurg obiectul, ca la un steag. | Indisponibil |
| Plutire | Totul se mișcă împreună. | Mută osul |
| Puls | Crește și se micșorează din centru, ca la respirație. | Scalează osul |
| Legănare | O parte rămâne nemișcată și cealaltă se leagănă, curbându-se ca iarba. | Rotește osul |

## Opțiunile

- **Cantitate:** cât de mult, în unități de pagină. Pe un os, Legănarea e în grade și Pulsul în procente.
- **Cicluri:** de câte ori se repetă în cadrele alese.
- **Unde:** câte unde încap în lățimea obiectului.
- **Direcție:** încotro se mișcă pe pagină; 0 este dreapta și 90 jos. Partea nemișcată e la un sfert de tură în sens orar față de ea: în jos e stânga, spre dreapta baza, spre stânga vârful, și în sus dreapta.
- **O parte rămâne nemișcată:** unda crește din acea parte, ca un steag pe catarg.
- **Primul cadru, Ultimul cadru:** porțiunea de umplut. Cheile existente sunt înlocuite.
- **Cheie la fiecare:** cât de des se pune o cheie. Mai puține chei sunt mai ușor de editat, iar cadrele dintre ele sunt interpolate.
- **Adaugă la cheile existente:** o pune deasupra, ca ceva să poată pluti și ondula în același timp.

## Bucle

Fiecare mișcare revine de unde a început. Peste o întreagă animație în buclă, activează **Închide** în Cronologie, deci se repetă fără salt, oricât de departe ar fi cheile.
