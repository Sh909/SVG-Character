# Os

Raccourci : `J`.

Construit des squelettes. Voir [Squelettes et liaisons](guide-skeleton.md) pour leur fonctionnement avec le dessin.

## À la souris

- **Faites glisser** pour créer un os. Depuis la pointe d'un os, il crée un enfant relié ; ailleurs, un enfant de l'os sélectionné ou, sans os sélectionné, le premier os d'un nouveau squelette.
- **Faites glisser un os** pour le déplacer, et **Alt+glisser sa pointe** pour changer sa direction et sa longueur. Shift aimante à 15°, et les os s'aimantent aux pivots.
- Un os qui ne part pas de la pointe de son parent affiche une ligne pointillée jusqu'à cette pointe, comme dans Blender, pour voir à quoi il est rattaché.

## Touches

Avec un os sélectionné :

| Touche | Ce qu'elle fait |
|---|---|
| `G` | Déplace l'os avec le pointeur. Avec le magnétisme activé, sa tête se colle à la queue d'un autre os, et cliquer là en fait un enfant relié de cet os. |
| `R` | Demande s'il faut tourner autour de la tête ou de la queue, puis le tourne avec le pointeur. Shift aimante à 15°. |
| `S` | Change sa longueur. |
| `E` | Extrude un nouvel os depuis sa pointe. |
| `Shift+D` | Le duplique avec ses enfants. |
| `Alt+F` | Le fait pointer dans l'autre sens. |
| `Delete` | Le retire avec ses enfants. |

Pendant que `G`, `R`, `S` ou `E` agissent, tapez une valeur (distance, degrés, facteur ou longueur), et appuyez sur `X` ou `Y` pour verrouiller un axe ; `Backspace` corrige. Clic ou `Enter` valide ; `Esc` ou clic droit annule. Chacun est une étape d'annulation.

## Le menu du clic droit

Faites un clic droit sur un os :

- **Retirer le parent :** il devient un os racine et reste où il est.
- **Relier au parent :** déplace sa tête vers la queue du parent.
- **Définir le parent :** tout os du squelette qui n'est pas son enfant ; il reste où il est.
- **Déplacer (G), Tourner (R), Longueur (S), Extruder (E), Dupliquer (Shift+D)**.
- **Subdiviser :** une chaîne sur la même ligne. Le dessin lié et les clés restent avec la première pièce.
- **Changer de direction (Alt+F)**.
- **Symétriser (.L / .R) :** reflète un os nommé `.L` ou `.R`, et ses enfants, par rapport au premier os racine. Relancez-le après avoir modifié un côté.
- **Renommer…** et **Supprimer l'os**.
