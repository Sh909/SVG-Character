# Chronologie

Ouvrez-la avec `Ctrl+Alt+T`. Elle se trouve en bas de la fenêtre ; faites glisser son bord supérieur pour changer sa hauteur. Voir [Animation](guide-animation.md) pour le fonctionnement des clés.

## Première rangée : l'animation

- La liste choisit l'animation, ce qui fait entrer en mode pose. **(aucune : pose libre)** revient à la pose libre de chaque squelette.
- **Nouvelle, Dupliquer, Renommer, Supprimer**.
- **ips :** images par seconde.
- **images :** sa durée.
- **Boucle :** elle recommence à la fin.
- **Fermer :** les dernières clés de chaque piste se poursuivent vers les premières, de sorte qu'une boucle n'a pas besoin de clé pour revenir, et la courbe passe en douceur par le raccord.

## Deuxième rangée : lire et poser des clés

- Les boutons d'image première, précédente, suivante et dernière, **Lecture** (`Space`) et **Image**. `Ctrl+Left` et `Ctrl+Right` parcourent les images, et `Left` et `Right` les images-clés.
- **Afficher les os :** masque les os sur le canevas pour voir le personnage, ou ce qui est animé, sans eux (`Ctrl+Shift+H`).
- **Clé automatique :** poser un os pose une clé à l'image actuelle. Désactivée, les changements restent en attente jusqu'à **Clé (K)**, et aller à une autre image les abandonne.
- **Afficher, Masquer :** posent une clé visible ou masquée sur les objets sélectionnés à partir de cette image.
- **+ Image-clé :** marque cette image comme image-clé.
- **Verrou ◀, Verrou ▶ :** poser une clé entre deux images-clés pose d'abord une clé sur la piste à l'image-clé précédente ou suivante avec ce qu'elle y montrait, pour que les poses des images-clés ne changent pas.

## Les rangées

Chaque os ou propriété animés a une rangée. Une rangée « ⇄ » est un groupe de bascule, une « ◐ » une propriété animée et une « ▦ » un maillage.

- **Cliquez sur une image** pour y aller, et faites glisser pour parcourir.
- **Faites glisser une clé** pour la déplacer. `Delete` retire la clé sélectionnée.
- **Les clés montrent comment elles continuent :** les losanges sont linéaires, les carrés arrondis lisses (avec un point : TCB), les cercles en lissage et les carrés en pas.
- **Faites un clic droit sur une clé** pour choisir son interpolation, avec Réglages TCB… pour la tension, la continuité et le biais, ou Supprimer la clé.

## La règle

Les images-clés sont des triangles sur la règle, avec une ligne pointillée à travers les rangées.

- **Double-cliquez sur l'une** pour la renommer.
- **Faites-en glisser une** pour recaler le temps : voir [Animation](guide-animation.md).
- **Faites un clic droit sur la règle** pour en ajouter une, et sur l'une d'elles pour Renommer…, Active, Dupliquer vers l'image…, Supprimer l'image-clé et Supprimer l'image-clé et ses clés.
