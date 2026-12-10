# Fichiers SVG

## Ouvrir et importer

- **Fichier ▸ Ouvrir…** ouvre un `.svg` comme nouveau document non enregistré.
- **Fichier ▸ Importer…** ajoute un groupe par calque du SVG au calque actuel.

Le texte encadré, le texte sur chemin, les images, les filtres, les motifs, les marqueurs et les pointillés ne sont pas pris en charge : ils sont ignorés et listés dans un avertissement. Un texte à plusieurs styles prend le premier.

## Exporter

Le panneau [Exporter](panel-export.md) écrit du SVG standard, avec les calques et types de nœuds d'Inkscape, pour aller et venir avec Inkscape. Il écrit ce que vous voyez, posé en mode pose. Les textes sont des éléments `<text>`, ou des contours si « Exporter le texte en chemins » est activé dans [Préférences](panel-preferences.md).

## Dégradés pliés

Aucun dégradé SVG ne peut suivre une courbe. Un dégradé plié par un [maillage](tool-mesh.md) s'écrit donc sous forme de fines bandes unies dans une découpe, environ 80 Ko par forme, ce qui peut se voir un peu en zoomant fortement. Un dégradé que le maillage laisse au repos reste un vrai dégradé.
