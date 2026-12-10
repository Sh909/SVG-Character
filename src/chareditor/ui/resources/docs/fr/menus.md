# Menus

Chaque entrée de chaque menu. Les panneaux qu'un menu ouvre ont leur propre page.

## Fichier

| Entrée | Raccourci | Ce qu'elle fait |
|---|---|---|
| Nouveau | `Ctrl+N` | Commence un projet vide. |
| Ouvrir… | `Ctrl+O` | Ouvre un projet `.chrproj`, ou un `.svg` comme nouveau document non enregistré. |
| Enregistrer | `Ctrl+S` | Enregistre le projet. |
| Enregistrer sous… | `Ctrl+Shift+S` | Enregistre le projet sous un autre nom. |
| Importer… | `Ctrl+I` | Ajoute un SVG à ce document, avec un groupe par calque du SVG. Voir [Fichiers SVG](guide-svg.md). |
| Exporter… | `Ctrl+Shift+E` | Ouvre le panneau [Exporter](panel-export.md) sur son onglet Image. |
| Exporter l'animation… | `Ctrl+Shift+X` | Ouvre le panneau Exporter sur son onglet Animation. |
| Propriétés du document… | `Ctrl+Shift+D` | Ouvre [Propriétés du document](panel-document.md). |
| Quitter | `Ctrl+Q` | Ferme l'application, en demandant d'abord pour les modifications non enregistrées. |

## Édition

| Entrée | Raccourci | Ce qu'elle fait |
|---|---|---|
| Annuler | `Ctrl+Z` | Annule la dernière étape. |
| Rétablir | `Ctrl+Shift+Z` | La rétablit (`Ctrl+Y` fonctionne aussi). |
| Couper | `Ctrl+X` | Copie la sélection et la supprime. |
| Copier | `Ctrl+C` | Copie la sélection. |
| Coller | `Ctrl+V` | Colle, un peu à l'écart de l'original. |
| Coller sur place | `Ctrl+Alt+V` | Colle là où était l'original. |
| Dupliquer | `Ctrl+D` | Copie la sélection juste au-dessus d'elle-même. |
| Supprimer | `Del` | Supprime la sélection (`Backspace` fonctionne aussi). |
| Tout sélectionner | `Ctrl+A` | Sélectionne tous les objets ni masqués ni verrouillés, dans tous les calques. |
| Désélectionner | | Ne sélectionne rien (`Esc` avec le Sélecteur). |
| Ajuster la page à la sélection | `Ctrl+Shift+R` | Ajuste la page à la sélection, ou au dessin si rien n'est sélectionné. |
| Préférences… | `Ctrl+Shift+P` | Ouvre [Préférences](panel-preferences.md). |
| Autoriser la connexion IA | | Laisse une IA modifier le document ouvert. Voir [IA et ligne de commande](ai-and-cli.md). |

## Affichage

| Entrée | Raccourci | Ce qu'elle fait |
|---|---|---|
| Zoom ▸ Zoom avant | `+` | Agrandit la vue. |
| Zoom ▸ Zoom arrière | `-` | Réduit la vue. |
| Zoom ▸ Zoom 1:1 | `1` | Une unité du document est un pixel d'écran. |
| Zoom ▸ Zoom sur la sélection | `3` | Ajuste la sélection à la vue. |
| Zoom ▸ Zoom sur le dessin | `4` | Ajuste tout le dessin à la vue. |
| Zoom ▸ Zoom sur la page | `5` | Ajuste la page à la vue. |
| Zoom ▸ Centrer la page | `Ctrl+4` | Centre la page sans changer le zoom. |
| Afficher/Masquer ▸ Barre de commandes | | Affiche ou masque la barre de commandes. |
| Afficher/Masquer ▸ Barre des contrôles de l'outil | | Affiche ou masque les options de l'outil. |
| Afficher/Masquer ▸ Boîte à outils | | Affiche ou masque les outils. |
| Afficher/Masquer ▸ Règles | `Ctrl+R` | Affiche ou masque les règles. |
| Afficher/Masquer ▸ Palette | | Affiche ou masque les couleurs. |
| Afficher/Masquer ▸ Barre d'état | | Affiche ou masque la barre d'état. |
| Grille de la page | `#` | Affiche ou masque la grille. |
| Magnétisme ▸ Activer le magnétisme | `%` | Active et désactive le [magnétisme](interface.md). |
| Magnétisme ▸ Grille | | Aimante à la grille, quand elle est affichée. |
| Magnétisme ▸ Nœuds | | Aimante aux nœuds des chemins. |
| Magnétisme ▸ Bords des objets | | Aimante aux contours. |
| Magnétisme ▸ Boîtes englobantes | | Aimante aux coins, milieux et centres des boîtes. |
| Magnétisme ▸ Page | | Aimante à la page. |

## Calque

| Entrée | Raccourci | Ce qu'elle fait |
|---|---|---|
| Calques et objets… | `Ctrl+Shift+L` | Ouvre [Calques et objets](panel-layers.md). |
| Ajouter un calque | `Ctrl+Shift+N` | Ajoute un calque. |
| Renommer le calque… | | Renomme le calque actuel. |
| Dupliquer le calque actuel | | Copie le calque actuel avec son contenu. |

## Objet

| Entrée | Raccourci | Ce qu'elle fait |
|---|---|---|
| Calques et objets… | `Ctrl+Shift+L` | Ouvre ce panneau. |
| Fond et contour… | `Ctrl+Shift+F` | Ouvre [Fond et contour](panel-fill-stroke.md). |
| Texte et police… | `Ctrl+Shift+T` | Ouvre [Texte et police](panel-text.md). |
| Transformer… | `Ctrl+Shift+M` | Ouvre [Transformer](panel-transform.md). |
| Aligner et distribuer… | `Ctrl+Shift+A` | Ouvre [Aligner et distribuer](panel-align.md). |
| Grouper | `Ctrl+G` | Met les objets sélectionnés dans un groupe. |
| Dégrouper | `Ctrl+Shift+G` | Dissout les groupes sélectionnés (`Ctrl+U` fonctionne aussi). |
| Groupe de bascule | | Fait afficher à un groupe un enfant à la fois. Voir [Échange de sprites](guide-swaps.md). |
| Enfant suivant de la bascule | `Alt+.` | Affiche l'enfant suivant. |
| Enfant précédent de la bascule | `Alt+,` | Affiche l'enfant précédent. |
| Découpe ▸ Définir la découpe | | N'affiche que ce qui est dans l'objet du dessus. Voir [Découpe et masque](guide-clip-mask.md). |
| Découpe ▸ Libérer la découpe | | Remet la découpe dans le dessin. |
| Masque ▸ Définir le masque | | Utilise la luminosité de l'objet du dessus comme opacité. |
| Masque ▸ Libérer le masque | | Remet le masque dans le dessin. |
| Monter tout en haut | `Home` | Place la sélection au-dessus de tout dans son calque. |
| Monter | `PgUp` | La monte d'un cran. |
| Descendre | `PgDown` | La descend d'un cran. |
| Descendre tout en bas | `End` | La place sous tout dans son calque. |
| Tourner de 90° horaire | `Ctrl+]` | La tourne dans le sens horaire. |
| Tourner de 90° antihoraire | `Ctrl+[` | La tourne dans le sens antihoraire. |
| Retourner horizontalement | `H` | La retourne de gauche à droite. |
| Retourner verticalement | `V` | La retourne de haut en bas. |

## Chemin

Tout ceci est expliqué dans [Chemins et booléens](guide-paths.md).

| Entrée | Raccourci | Ce qu'elle fait |
|---|---|---|
| Objet en chemin | `Ctrl+Shift+C` | Change formes et textes en chemins modifiables. |
| Contour en chemin | `Ctrl+Alt+C` | Change un contour en forme remplie. |
| Union | `Ctrl++` | Réunit les objets en un seul. |
| Différence | `Ctrl+-` | Retranche l'objet du dessus de celui du dessous. |
| Intersection | `Ctrl+*` | Garde ce qu'ils ont en commun. |
| Exclusion | `Ctrl+^` | Garde ce qu'ils n'ont pas en commun. |
| Division | `Ctrl+/` | Coupe les objets du dessous en pièces remplies le long de celui du dessus. |
| Couper le chemin | `Ctrl+Alt+/` | Scinde leurs contours le long de celui du dessus. |
| Combiner | `Ctrl+K` | Rassemble des objets en un seul chemin. |
| Séparer | `Ctrl+Shift+K` | Met chaque sous-chemin dans son propre chemin. |
| Simplifier | `Ctrl+L` | Retire des nœuds en gardant les angles vifs. |
| Inverser | | Inverse le sens du chemin. |

## Texte

| Entrée | Raccourci | Ce qu'elle fait |
|---|---|---|
| Texte et police… | `Ctrl+Shift+T` | Ouvre [Texte et police](panel-text.md). |

## Squelette

| Entrée | Raccourci | Ce qu'elle fait |
|---|---|---|
| Mode pose | `Ctrl+Tab` | Passe de l'édition à la pose et inversement. |
| Afficher les os | `Ctrl+Shift+H` | Affiche ou masque les os. |
| Lier à l'os | `Ctrl+P` | Fait suivre aux objets sélectionnés l'os sélectionné. Voir [Squelettes et liaisons](guide-skeleton.md). |
| Lier en souplesse au squelette | `Ctrl+Alt+P` | Fait plier une forme par les os du squelette. |
| Délier de l'os | | Libère les objets sélectionnés. |
| Réinitialiser la pose de liaison | | Remet les os au repos. |
| Os… | `Ctrl+Shift+J` | Ouvre le panneau [Os](panel-bones.md). |

## Animation

| Entrée | Raccourci | Ce qu'elle fait |
|---|---|---|
| Lecture / Pause | `Space` | Lance ou met en pause l'animation. La maintenir et faire glisser sur le canevas déplace la vue. |
| Image précédente | `Ctrl+Left` | Recule d'une image. |
| Image suivante | `Ctrl+Right` | Avance d'une image. |
| Insérer une clé | `K` | Pose une clé sur l'os sélectionné et ceux modifiés. |
| Clé automatique | | Pose une clé pour chaque pose dès que vous la faites. |
| Ajouter une image-clé | | Marque cette image comme image-clé. Voir [Animation](guide-animation.md). |
| Image-clé précédente | `Left` | Va à l'image-clé précédente. Voir [L'interface](interface.md) pour savoir quand un outil prend les flèches. |
| Image-clé suivante | `Right` | Va à l'image-clé suivante. |
| Verrouiller l'image-clé passée | | Conserve ce que montre l'image-clé précédente quand vous posez des clés après elle. |
| Verrouiller l'image-clé future | | Conserve ce que montre l'image-clé suivante quand vous posez des clés avant elle. |
| Générer un mouvement… | | Pose des clés d'onde, de flottement, de pulsation ou de balancement. Voir [Générer un mouvement](guide-motion.md). |
| Importer le lip-sync… | | Pose des clés sur une bouche à partir d'un fichier Papagayo ou Rhubarb. Voir [Échange de sprites](guide-swaps.md). |
| Chronologie… | `Ctrl+Alt+T` | Ouvre la [Chronologie](panel-timeline.md). |

## Aide

| Entrée | Raccourci | Ce qu'elle fait |
|---|---|---|
| Documentation | | Ouvre cette fenêtre. |
| À propos | | Dit ce qu'est le programme. |
