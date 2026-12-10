# Déformer par maillage et Maillage de contour

Les deux plient un objet ou un groupe avec des points que vous faites glisser. Le dessin y passe en douceur, et le contour suit le bord avec son épaisseur habituelle. Les dégradés plient avec la forme, y compris à travers tous les objets d'un groupe.

Le dessin d'origine reste tel quel jusqu'à Appliquer : une déformation peut donc toujours être changée ou retirée. Un objet a un seul maillage, d'un seul type : Retirez-le pour utiliser l'autre outil.

L'effet d'un changement de maillage dépend du mode :

- **En mode pose avec une animation,** un déplacement pose une clé de maillage à l'image actuelle, qui s'anime donc.
- **Sinon,** la déformation reste.

Une pièce avec maillage peut aussi être liée à un os : le maillage la façonne et l'os la porte. Pour la déplacer sans calculer de points, voir [Générer un mouvement](guide-motion.md).

## Déformer par maillage

Raccourci : `Shift+M`.

Une grille sur l'objet, pour des déformations amples comme un drapeau ou un écrasement.

Cliquez sur un objet ou un groupe pour y placer une grille, et faites glisser ses points.

Contrôles de l'outil :

- **Lignes** et **Colonnes :** la taille de la grille. Les changer garde la déformation aussi proche que la nouvelle grille le permet.
- **Réinitialiser :** remet chaque point au repos.
- **Appliquer :** intègre la déformation au dessin, dont les formes deviennent des chemins. Le maillage et ses clés disparaissent.
- **Retirer :** enlève le maillage ; le dessin redevient tel qu'il a été dessiné.

## Maillage de contour

Raccourci : `Shift+K`.

Des points que vous placez, pour suivre le contour d'une figure.

Cliquez sur un objet ou un groupe, puis cliquez pour placer des points. Près du contour ils s'y aimantent, et un aperçu montre où ; à l'intérieur de l'objet ils restent où vous cliquez. La forme passe exactement par chaque point, et ajouter un point ne change pas la forme, à aucune image.

Contrôles de l'outil :

- **Points** et **Auto :** place ce nombre de points le long du contour, coins d'abord, à la place de ceux présents. Sur un groupe, ils suivent le contour réuni de ses formes.
- **Réinitialiser, Appliquer** et **Retirer,** comme ci-dessus.

## Touches, dans les deux

| Touche | Ce qu'elle fait |
|---|---|
| Shift+clic, ou glisser autour | Sélectionne plusieurs points. |
| `Ctrl+A` | Sélectionne tous les points. |
| Flèches | Décalent les points sélectionnés. Sans point sélectionné, `Left` et `Right` vont aux images-clés. |
| `Ctrl+Left`, `Ctrl+Right` | Parcourent les images. |
| `Delete` | Déformer par maillage les remet au repos ; Maillage de contour les retire. |
| `Esc` | Désélectionne les points, puis l'objet. |

## À savoir

- **Appliquer refuse un dégradé plié,** car un chemin ne peut pas le contenir. Gardez le maillage : il s'affiche et s'exporte tel qu'il est.
- **Les découpes et les masques ne plient pas.**
- **Inverser, Simplifier et Séparer abandonnent le maillage,** alors appliquez-le d'abord.
- En SVG, un dégradé plié s'écrit sous forme de fines bandes unies. Voir [Fichiers SVG](guide-svg.md).
