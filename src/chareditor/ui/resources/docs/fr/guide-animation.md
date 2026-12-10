# Animation

Les animations appartiennent au document : une animation peut donc déplacer plusieurs squelettes, comme un personnage et son arme. Créez-les dans la [Chronologie](panel-timeline.md).

## Clés

Avec **Clé automatique** activée, par défaut, poser un os lui pose une clé à l'image actuelle. Désactivée, les changements restent en attente jusqu'à Insérer une clé (`K`), qui pose une clé sur l'os sélectionné et ceux modifiés ; aller à une autre image abandonne ce qui n'a pas reçu de clé.

Entre les clés, la pose est interpolée. Avant la première clé et après la dernière, la plus proche s'applique. Pour une boucle qui n'a pas besoin de clé pour revenir, activez **Fermer** dans la Chronologie.

## Interpolation

Faites un clic droit sur une clé pour choisir comment elle continue vers la suivante :

- **Lisse (limité) :** par défaut. Une courbe lisse par les clés qui ne les dépasse jamais, donc sans rebond.
- **Lisse (TCB) :** une courbe lisse façonnée par la tension, la continuité et le biais de la clé, de -1 à 1, dans Réglages TCB…. Avec tout à 0, elle peut dépasser un peu un sommet.
- **Linéaire, Lissage entrée-sortie** ou **Pas (maintenir)**.

## Ce qui peut être animé

- **Os,** avec l'outil Pose.
- **Maillages,** avec les [outils de maillage](tool-mesh.md) : un déplacement pose une clé à l'image actuelle.
- **Opacité et couleurs unies,** pour les éclairs de dégâts, les fondus et les changements de couleur : en mode pose avec une animation, changer l'opacité, un fond uni ou un contour uni des objets sélectionnés pose une clé à l'image actuelle, au lieu de changer le dessin. Cela vaut pour le panneau, la palette et la pipette. L'opacité d'un groupe multiplie celle de tout ce qu'il contient. Les dégradés et l'absence de peinture ne sont pas animés : ces changements modifient toujours le dessin, comme l'épaisseur du contour.
- **Visibilité et échange de sprites :** voir [Échange de sprites et lip-sync](guide-swaps.md).

Pour que le mouvement soit calculé à votre place, voir [Générer un mouvement](guide-motion.md).

## Images-clés

Des repères nommés pour les poses principales d'une animation, comme contact et passage, comme dans Synfig. Ils apparaissent comme des triangles sur la règle. Ajoutez-en un avec **+ Image-clé**, ou par un clic droit sur la règle. Une image-clé n'ajoute aucune clé par elle-même. `Left` et `Right` sautent de l'une à l'autre.

- **Faites glisser une image-clé pour recaler le temps :** les clés à son image se déplacent avec elle, les clés entre elle et les images-clés voisines sont étirées ou comprimées dans le temps, depuis l'image 0 s'il n'y en a pas avant, et après la dernière image-clé elles se décalent avec elle. Des clés comprimées sur une même image n'en gardent qu'une. Les images-clés inactives, en gris, se déplacent seules.
- **Dupliquer vers l'image…** pose une clé sur chaque piste à une autre image avec ce que montre l'image-clé.
- **Verrou ◀ et Verrou ▶,** activés par défaut et retenus : poser une clé entre deux images-clés pose d'abord une clé sur la piste à l'image-clé précédente ou suivante avec ce qu'elle y montrait, pour que les poses des images-clés ne changent pas.

## Lecture

Utilisez le bouton Lecture ou `Space`. `Ctrl+Left` et `Ctrl+Right` parcourent les images.
