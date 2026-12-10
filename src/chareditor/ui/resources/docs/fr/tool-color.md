# Dégradé, Pipette, Pot de peinture

## Dégradé

Raccourci : `G` ou `Ctrl+F1`.

Faites glisser sur les objets sélectionnés pour leur donner un dégradé. Sa ligne apparaît sur le canevas, avec une poignée par arrêt dans la couleur de l'arrêt.

- **Faites glisser les poignées** pour modifier. Shift aimante à 15°, et Shift+glisser sur un centre radial déplace son foyer.
- **Double-cliquez sur la ligne** pour ajouter un arrêt.
- **Cliquez sur un arrêt**, aussi ceux des extrémités, **puis sur une couleur de la palette** pour le colorer, ou **double-cliquez dessus** pour choisir une couleur.
- `Delete` retire l'arrêt sélectionné, tant qu'il en reste deux.

[Fond et contour](panel-fill-stroke.md) liste aussi les arrêts. Les dégradés plient aussi avec les [maillages](tool-mesh.md).

## Pipette

Raccourci : `D` ou `F7`.

**Cliquer** prend la couleur visible sous le pointeur comme fond de la sélection, ou des nouveaux objets si rien n'est sélectionné. **Shift+clic** définit le contour à la place. **Glisser** fait la moyenne d'un cercle, et **Alt** prend la couleur inverse.

## Pot de peinture

Raccourci : `U` ou `Shift+F7`.

**Cliquez** dans une zone fermée par des fonds ou des contours pour y créer un chemin rempli, avec le fond actuel et sans contour, au sommet du calque actuel. Cliquer sur un objet remplit sa partie visible. **Shift+clic** ajoute la zone au chemin sélectionné, et **Ctrl+clic** définit le fond de l'objet cliqué.

Il travaille sur les contours vectoriels, donc le résultat est exact. Une zone ouverte sur le bord de la page est refusée.

Contrôles de l'outil :

- **Agrandir/réduire de :** agrandit la zone, ou la réduit avec une valeur négative.
