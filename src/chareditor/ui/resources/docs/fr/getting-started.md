# Premiers pas

Character Editor crée des ressources SVG pour les jeux vidéo, comme des personnages, des accessoires et des éléments d'interface, et les anime avec des os 2D. Il est organisé comme Inkscape et en garde les raccourcis : les habitués d'Inkscape s'y sentiront chez eux.

## Votre premier personnage animé

1. **Dessinez les parties.** Appuyez sur `R` pour l'outil [Rectangle](tool-shapes.md) et faites glisser sur la page, puis sur `E` pour l'Ellipse. Cliquez sur une couleur de la palette en bas pour remplir la sélection, et Shift+clic pour définir son contour.
2. **Groupez ce qui bouge ensemble.** Appuyez sur `S` pour le [Sélecteur](tool-select.md), sélectionnez quelques objets, faites un clic droit dessus et choisissez Grouper.
3. **Construisez un squelette.** Appuyez sur `J` pour l'outil [Os](tool-bone.md) et faites glisser d'une articulation à la suivante. Faire glisser depuis la pointe d'un os crée un enfant relié.
4. **Liez le dessin.** Avec le Sélecteur, sélectionnez une partie, faites Shift+clic sur son os et appuyez sur `Ctrl+P`. Voir [Squelettes et liaisons](guide-skeleton.md).
5. **Animez.** Dans la [Chronologie](panel-timeline.md), appuyez sur Nouvelle. Allez à une image et, avec l'outil [Pose](tool-pose.md) (`O`), faites glisser un os : avec Clé automatique activée, une clé est posée à cet endroit. Appuyez sur Lecture pour regarder.
6. **Ou générez le mouvement.** Sélectionnez un objet et utilisez Animation ▸ Générer un mouvement… pour une [onde, un flottement, une pulsation ou un balancement](guide-motion.md), sans clés à calculer.
7. **Exportez.** Appuyez sur `Ctrl+Shift+X` pour le panneau [Exporter](panel-export.md) : un GIF, des images ou une feuille de sprites pour Godot ou Unity.

Enregistrez votre travail avec `Ctrl+S`. Les projets sont des fichiers `.chrproj`.

## Deux modes

- Le **mode édition** sert à dessiner et à construire les squelettes.
- Le **mode pose** (`Ctrl+Tab`) sert à poser et à animer. Poser ne change jamais le dessin : seule sa présentation change, et Réinitialiser la pose de liaison remet tout en place.

Choisir une animation dans la Chronologie fait entrer en mode pose. Les outils Pose, Zoom, Mesurer, Déformer par maillage et Maillage de contour y fonctionnent ; les autres reviennent au mode édition.

## Pour continuer

- [L'interface](interface.md) : les parties de la fenêtre.
- [Menus](menus.md) : ce que fait chaque entrée de menu.
- [Raccourcis clavier](shortcuts.md) : tous sur une seule page.
- Cherchez avec la zone en haut à gauche de cette fenêtre (`Ctrl+F`).
