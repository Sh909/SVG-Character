# Squelettes et liaisons

Un document peut avoir plusieurs squelettes indépendants. En **mode édition**, vous dessinez et les construisez avec l'[outil Os](tool-bone.md) ; en **mode pose** (`Ctrl+Tab`), vous les posez avec l'[outil Pose](tool-pose.md). Poser ne change jamais le dessin, et Squelette ▸ Réinitialiser la pose de liaison remet tout en place.

## Liaison rigide

Pour les parties qui ne plient pas, comme un avant-bras.

Avec le Sélecteur, sélectionnez les objets ou groupes, faites Shift+clic sur l'os, puis appuyez sur `Ctrl+P` (Squelette ▸ Lier à l'os), ou utilisez le panneau [Os](panel-bones.md). Délier de l'os les libère.

Déplacez d'abord le centre de rotation sur l'articulation : voir le [Sélecteur](tool-select.md).

## Liaison souple

Pour une forme continue, comme un bras entier ou une queue.

Sélectionnez la forme et appuyez sur `Ctrl+Alt+P` (Squelette ▸ Lier en souplesse au squelette). Tous les os du squelette de l'os sélectionné, ou de l'unique squelette, la plient. Les poids sont automatiques, selon la distance aux os au repos : modifier le dessin ne les abîme donc jamais, et aucun nœud supplémentaire n'est nécessaire.

## Bon à savoir

- Les poses et les clés sont stockées par rapport à la pose de repos : déplacer ou orienter un os en mode édition après avoir animé se répercute sur toutes les clés.
- Dégrouper un groupe lié à un os lie à la place chacun de ses enfants.
- L'export SVG écrit ce que vous voyez, posé en mode pose. Le squelette lui-même est enregistré dans le projet `.chrproj`.
- Les projets enregistrés par d'anciennes versions sont convertis à l'ouverture et gardent leur aspect. Une fois réenregistrés, ils ne s'ouvrent plus dans ces anciennes versions.
