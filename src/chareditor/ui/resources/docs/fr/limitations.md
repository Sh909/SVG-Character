# Limites connues

## Maillages

- Les découpes et les masques ne plient pas.
- L'épaisseur du contour reste constante.
- Appliquer refuse un dégradé plié.
- Inverser, Simplifier et Séparer abandonnent le maillage : appliquez-le d'abord.
- L'outil Nœud modifie les nœuds au repos.
- Les points de maillage ne peuvent pas encore suivre les os.

## Os

- Avec Lier en souplesse, les pliures au-delà d'environ 120° pincent la forme.
- Les dégradés, les découpes et les masques ne plient pas avec les os souples, et l'épaisseur du contour reste constante.
- Il n'y a pas de poids manuels, ni encore de cinématique inverse.
- La découpe d'un groupe ne suit pas un enfant lié qui s'éloigne du groupe.
- Tourner des os dont les parents ont une échelle non uniforme peut les déformer.

## Animation

- Il n'y a pas de pelure d'oignon, ni de poignées de lissage Bézier.
- Les clés se modifient une à la fois.
- Les dégradés ne sont pas animés.
- L'opacité d'un groupe multiplie chaque élément : les pièces superposées transparaissent donc les unes à travers les autres pendant un fondu.
- Le panneau Calques grise les enfants de bascule selon l'enfant stocké, non l'enfant animé.
- Le son du lip-sync n'est pas joué.

## Fichiers

- L'import SVG ignore le texte encadré, les images, les filtres, les motifs, les marqueurs et les pointillés, et le signale.
- Un GIF n'a pas de transparence douce.
- L'export Unity crée des sprites découpés, mais pas encore d'AnimationClip.

## Édition

- Il n'y a pas de poignées d'inclinaison ; utilisez [Transformer](panel-transform.md).
- Joindre ne fonctionne que sur deux nœuds d'extrémité du même chemin.
- La peinture du contour se modifie comme une couleur unie dans le panneau.
- Coller décale la copie au lieu de coller au curseur.
