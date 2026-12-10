# L'interface

## Les parties de la fenêtre

- **Menus**, tout en haut : voir [Menus](menus.md).
- **Barre de commandes**, en dessous : les commandes les plus courantes sous forme de boutons.
- **Barre des contrôles de l'outil**, encore en dessous : les options de l'outil actuel. Elle change avec l'outil.
- **Boîte à outils**, à gauche : tous les [outils](tool-select.md).
- **Canevas**, au milieu : la page, sur un damier qui représente la transparence.
- **Panneaux ancrés**, à droite, en onglets.
- **Palette**, sous le canevas : cliquez sur une couleur pour définir le fond de la sélection, Shift+clic pour son contour. L'échantillon barré signifie aucun. Avec un arrêt de dégradé sélectionné, elle colore l'arrêt.
- **Chronologie**, en bas : voir [Chronologie](panel-timeline.md).
- **Barre d'état**, tout en bas : le fond et le contour de la sélection, le calque actuel, les messages, la position du curseur et un champ de zoom modifiable.

Affichez ou masquez les barres depuis Affichage ▸ Afficher/Masquer.

## Se déplacer sur le canevas

| Action | Comment |
|---|---|
| Déplacer la vue | Glisser avec le bouton du milieu, ou Espace + glisser |
| Zoom avant ou arrière | Molette de la souris, ou `+` et `-` |
| Zoom sur la sélection, le dessin, la page | `3`, `4`, `5` |
| Zoom 1:1, centrer la page | `1`, `Ctrl+4` |

## La barre d'espace et les flèches

**Espace** lance ou met en pause l'animation. Maintenez-la et faites glisser sur le canevas pour déplacer la vue : la relâcher après un glissement ne lance rien.

**Gauche** et **Droite** vont à l'image-clé précédente et suivante, et **Ctrl+Gauche** et **Ctrl+Droite** à l'image précédente et suivante. Mais ce sur quoi vous travaillez passe d'abord :

- Avec le [Sélecteur](tool-select.md) et des objets sélectionnés, les flèches seules les déplacent. Désélectionnez avec `Esc` pour utiliser les flèches sur la chronologie.
- Avec un [outil de maillage](tool-mesh.md) et des points sélectionnés, les flèches seules les décalent.
- Pendant la saisie d'un [texte](tool-text.md), elles déplacent le curseur, et Espace saisit une espace.
- Dans un champ numérique ou de texte, elles modifient ce champ ; appuyez sur Entrée ou cliquez sur le canevas pour terminer.
- Pendant un glissement, ou pendant que `G`, `R`, `S` ou `E` agissent sur un os, elles ne font rien : l'image ne peut pas changer en cours de route.

## Modificateurs pendant le glissement

- **Shift** conserve les proportions (formes, poignées d'échelle) ou aimante les angles à 15° (rotation, polygones, la plume).
- **Ctrl** dessine les formes depuis leur centre et limite les déplacements à un axe.

## Le menu du clic droit

Faites un clic droit sur un objet : il est sélectionné, sauf s'il fait déjà partie de la sélection, et un menu propose Couper, Copier, Coller, Coller sur place, Dupliquer, Supprimer, Grouper, Dégrouper, l'ordre dans la pile, Retourner, Tourner, Exporter…, Chemin et Découpe et masque, plus la liaison si le document a un squelette. Faites un clic droit sur le canevas vide pour obtenir le menu de la sélection, ou Coller et Tout sélectionner si rien n'est sélectionné.

Il fonctionne avec la plupart des outils, mais pas pendant la saisie d'un texte ou le dessin à la plume. L'outil Zoom fait un zoom arrière à la place, et les outils Os et Pose affichent le menu de l'os cliqué.

## Panneaux

Fermez un panneau avec le × de son onglet, ou depuis sa barre de titre s'il est seul ou flottant, et rouvrez-le depuis son menu. Faites glisser le séparateur entre les panneaux pour les redimensionner, aussi pour rendre la chronologie plus haute ou plus basse. Faites glisser un onglet pour déplacer un panneau ailleurs. L'application retient quels panneaux sont ouverts et leur taille.

## Magnétisme

Activez-le et désactivez-le avec le bouton de l'aimant à droite de la barre des contrôles de l'outil, ou avec `%`. La flèche à côté du bouton, et Affichage ▸ Magnétisme, choisissent les cibles : Grille, Nœuds, Bords des objets, Boîtes englobantes et Page.

Déplacer, mettre à l'échelle, dessiner des formes, les clics de la plume et le glissement de nœuds ou de poignées s'aimantent. Les points l'emportent sur les bords, un repère orange indique la cible et la grille ne compte que lorsqu'elle est affichée. La distance se règle dans [Préférences](panel-preferences.md).

## Annuler

Presque tout peut être annulé avec `Ctrl+Z` et rétabli avec `Ctrl+Shift+Z` ou `Ctrl+Y`. Un glissement entier est une étape, tout comme plusieurs appuis successifs sur les flèches.
