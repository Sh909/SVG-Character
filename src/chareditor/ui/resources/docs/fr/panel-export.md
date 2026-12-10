# Exporter

Ouvrez-le avec `Ctrl+Shift+E` pour l'onglet Image, ou `Ctrl+Shift+X` pour l'onglet Animation. Exporter… dans le menu du clic droit l'ouvre aussi. Il exporte ce que le document montre : la pose, l'image et les maillages.

## La zone

Comme dans Inkscape, les boutons choisissent quoi exporter :

- **Page**.
- **Dessin :** tout ce qui se voit.
- **Sélection :** les objets sélectionnés. Elle ne peut pas être choisie sans sélection, et ouvrir le panneau avec des objets sélectionnés commence par elle.
- **Personnalisée :** les nombres **X, Y, W, H**. Taper un nombre y passe.

**Objets sélectionnés uniquement** masque tout le reste, même dans une zone plus grande.

## Onglet Image

- **Échelle :** pixels par unité du document. **Taille** montre le résultat en pixels.
- **Format :** PNG, WebP (sans perte) ou SVG (vectoriel).
- **Arrière-plan :** Transparent, Blanc, Noir ou Personnalisé…. Un SVG n'en a pas.
- **Fichier**, **Parcourir…** et **Exporter**.

## Onglet Animation

Cochez une ou plusieurs animations ; l'active est cochée au départ.

- **Première image, Dernière image :** l'intervalle.
- **Images :** combien en prendre dans l'intervalle, réparties régulièrement ; Toutes prend chaque image. La ligne en dessous liste les images et la vitesse. Les fichiers animés et les feuilles sont lus à la vitesse qui conserve la durée. Une animation en boucle laisse de côté la fin de l'intervalle, pour que la boucle ne saccade pas ; une animation lue une fois garde sa première et sa dernière image.
- La **zone**. Dans une animation, Dessin et Sélection englobent le dessin à toutes les images, pour qu'il ne saute pas ; seule Personnalisée montre des nombres.
- **Format :** voir ci-dessous.
- **Échelle**.
- **Marge intérieure :** pixels transparents autour du dessin, quand la zone est ajustée.
- **Espacement, Colonnes :** l'écart entre les cellules d'une feuille, et combien en largeur. Auto la rend à peu près carrée.
- **Arrière-plan**.
- **Dossier, Nom du fichier** et **Exporter**.

## Formats

| Format | Ce qu'il écrit |
|---|---|
| GIF (256 couleurs) | Un fichier animé par animation. Il n'a pas de transparence douce : choisissez un arrière-plan pour des bords nets. |
| APNG (alpha complet) | Un fichier animé, avec couleur et transparence complètes. Il est enregistré en `.png`, que toute visionneuse ouvre : un APNG est un PNG animé. Une feuille exportée dans le même dossier porte le même nom, donc donnez à chacun son dossier. |
| WebP (petit fichier) | Un fichier animé, sans perte, avec couleur et transparence complètes. |
| Images PNG | Un PNG par image. |
| Images SVG | Un fichier vectoriel par image. |
| Feuille + Godot | Une feuille de sprites par animation et un `.tres`, une ressource SpriteFrames de Godot 4 avec chaque animation, ses ips et sa boucle. Gardez les PNG à côté, et utilisez-le dans un AnimatedSprite2D. |
| Feuille + Unity | Une feuille de sprites par animation avec son `.png.meta`, importée en Sprite (Multiple) et déjà découpée, avec le pivot au centre. Sélectionnez les sprites et faites-les glisser dans la scène pour créer un clip. |
| Feuille + JSON | Une feuille de sprites avec des données « JSON Hash » de TexturePacker, que lisent Phaser et la plupart des importateurs de moteurs. |

Les noms de fichiers et les dossiers suivent le projet jusqu'à ce que vous les changiez. Le résultat, ou la raison de l'échec, s'affiche en bas de l'onglet.
