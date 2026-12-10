# Générer un mouvement

Animation ▸ Générer un mouvement… pose les clés d'un mouvement sur les objets sélectionnés ou l'os sélectionné, sans aucun point à calculer à la main. Choisissez d'abord une animation dans la [Chronologie](panel-timeline.md). C'est une seule étape d'annulation.

Un objet sans maillage en reçoit un de 16 points sur son contour. Pour contrôler les points, créez d'abord le [maillage](tool-mesh.md).

## Les mouvements

| Mouvement | Ce qu'il fait | Sur un os |
|---|---|---|
| Onde | Des crêtes parcourent l'objet, comme un drapeau. | Non disponible |
| Flotter | Tout bouge ensemble. | Déplace l'os |
| Pulsation | Il grandit et rétrécit depuis son centre, comme une respiration. | Met l'os à l'échelle |
| Balancement | Un côté reste immobile et l'autre oscille, en se courbant comme l'herbe. | Tourne l'os |

## Les options

- **Quantité :** de combien, en unités de page. Sur un os, un Balancement est en degrés et une Pulsation en pourcentage.
- **Cycles :** combien de fois il se répète dans les images choisies.
- **Ondes :** combien d'ondes tiennent dans la largeur de l'objet.
- **Direction :** où il va sur la page ; 0 est la droite et 90 le bas. Le côté immobile est à un quart de tour dans le sens horaire : en allant vers le bas c'est la gauche, vers la droite le bas, vers la gauche le haut, et vers le haut la droite.
- **Un côté reste immobile :** l'onde grandit depuis ce côté, comme un drapeau sur son mât.
- **Première image, Dernière image :** la portion à remplir. Les clés déjà présentes sont remplacées.
- **Clé toutes les :** à quelle fréquence poser une clé. Moins de clés sont plus faciles à modifier, et les images intermédiaires sont interpolées.
- **Ajouter aux clés déjà présentes :** le superpose, pour que quelque chose puisse flotter et onduler à la fois.

## Boucles

Chaque mouvement revient à son point de départ. Sur toute une animation en boucle, il active **Fermer** dans la Chronologie : elle boucle donc sans saut, quel que soit l'écart entre les clés.
