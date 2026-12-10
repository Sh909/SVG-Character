# Échange de sprites et lip-sync

## Clés de visibilité

Sélectionnez des objets dans [Calques et objets](panel-layers.md), et appuyez sur **Afficher** ou **Masquer** dans la Chronologie pour les basculer à partir de l'image actuelle. Avant la première clé de visibilité d'un objet, il apparaît tel que le dessin le stocke.

## Groupes de bascule

La façon la plus simple d'échanger des sprites, comme des formes de bouche, des mains ouvertes et fermées ou des yeux.

1. Mettez les variantes de la partie dans un groupe.
2. Utilisez Objet ▸ Groupe de bascule, ou faites un clic droit dessus dans le panneau Calques. Il n'affiche alors qu'un enfant ; les autres sont grisés dans le panneau.
3. Choisissez l'enfant affiché avec clic droit ▸ Afficher dans la bascule dans le panneau Calques, ou avec Objet ▸ Enfant suivant de la bascule (`Alt+.`) et Enfant précédent de la bascule (`Alt+,`), sur le groupe ou l'un de ses enfants.

En mode pose avec une animation, chaque changement pose une clé à l'image actuelle, dans une rangée « ⇄ » de la Chronologie ; survolez une clé pour voir l'enfant qu'elle affiche. Sinon, il change l'enfant que le groupe affiche par défaut. Les os, les découpes et l'export fonctionnent comme pour tout groupe.

## Lip-sync

Animation ▸ Importer le lip-sync… :

1. Sélectionnez le groupe de bascule de la bouche.
2. Ouvrez un fichier `.pgo` de Papagayo ou un fichier Rhubarb Lip Sync (`.tsv`, `.xml`, `.json`). Rhubarb en crée un automatiquement à partir d'un `.wav`.
3. Un tableau montre chaque phonème avec la bouche correspondante, rempli par nom, sans tenir compte de la casse ; `rest`, `X` et `closed` comptent comme la même forme. Changez-en, ou choisissez « garder la bouche précédente ».

Les clés commencent à l'image choisie, l'actuelle par défaut, et remplacent les clés du groupe sur cette portion. L'animation s'allonge si besoin. Le son n'est pas joué.
