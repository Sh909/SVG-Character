# Chemins et booléens

Tout le menu Chemin agit sur les objets sélectionnés.

## Convertir

- **Objet en chemin :** change les formes en chemins, et les textes en contours de leurs lettres.
- **Contour en chemin :** change un contour en forme remplie. Un objet avec fond et contour devient un groupe de deux chemins.

## Booléens

**Union, Différence, Intersection** et **Exclusion** gardent le style de l'objet du dessous.

- **Division** coupe les objets du dessous en pièces remplies le long de celui du dessus.
- **Couper le chemin** scinde leurs contours en pièces ouvertes sans fond.

Les deux suppriment l'objet du dessus.

## Autres

- **Combiner** rassemble des objets en un seul chemin, avec le style de l'objet du dessus.
- **Séparer** met chaque sous-chemin dans son propre chemin.
- **Simplifier** retire des nœuds et garde les angles vifs. Sa tolérance est dans [Préférences](panel-preferences.md).
- **Inverser** inverse le sens du chemin.

Pour façonner les nœuds à la main, voir l'[outil Nœud](tool-node.md), et pour construire des formes à partir de leurs pièces, le [Constructeur de formes](tool-shape-builder.md).
