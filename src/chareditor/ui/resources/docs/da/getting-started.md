# Kom i gang

Character Editor laver SVG-aktiver til videospil, såsom figurer, rekvisitter og brugerfladeelementer, og animerer dem med 2D-knogler. Den er bygget op som Inkscape og beholder dens genveje, så Inkscape-brugere vil føle sig hjemme.

## Din første animerede figur

1. **Tegn delene.** Tryk på `R` for værktøjet [Rektangel](tool-shapes.md) og træk på siden, derefter `E` for Ellipse. Klik på en farve i paletten nederst for at fylde det markerede, og Shift+klik for at angive stregen.
2. **Gruppér det, der bevæger sig sammen.** Tryk på `S` for [Markeringsværktøj](tool-select.md), markér nogle objekter, højreklik på dem og vælg Gruppér.
3. **Byg et skelet.** Tryk på `J` for værktøjet [Knogle](tool-bone.md) og træk fra et led til det næste. At trække fra spidsen af en knogle laver et forbundet barn.
4. **Bind tegningen.** Markér en del med Markeringsværktøj, Shift+klik på dens knogle og tryk på `Ctrl+P`. Se [Skeletter og binding](guide-skeleton.md).
5. **Animér.** Tryk på Ny i [Tidslinje](panel-timeline.md). Gå til et billede og træk en knogle med værktøjet [Positur](tool-pose.md) (`O`): med Automatisk nøgle slået til sættes der en nøgle dér. Tryk på Afspil for at se det.
6. **Eller generér bevægelsen.** Markér et objekt og brug Animation ▸ Generér bevægelse… til en [bølge, svæven, puls eller svingning](guide-motion.md), uden at regne nøgler ud.
7. **Eksportér.** Tryk på `Ctrl+Shift+X` for panelet [Eksportér](panel-export.md): en GIF, billeder eller et sprite-ark til Godot eller Unity.

Gem dit arbejde med `Ctrl+S`. Projekter er `.chrproj`-filer.

## To tilstande

- **Redigeringstilstand** er hvor du tegner og bygger skeletter.
- **Positur-tilstand** (`Ctrl+Tab`) er hvor du sætter positurer og animerer. En positur ændrer aldrig tegningen: den ændrer kun, hvordan den vises, og Nulstil bindeposition bringer alt tilbage.

Vælger du en animation i Tidslinje, skifter du til positur-tilstand. Værktøjerne Positur, Zoom, Mål, Deformér med net og Konturnet virker dér; de andre går tilbage til redigeringstilstand.

## Hvor du kan gå videre

- [Brugerfladen](interface.md): vinduets dele.
- [Menuer](menus.md): hvad hvert menupunkt gør.
- [Tastaturgenveje](shortcuts.md): alle på én side.
- Søg med feltet øverst til venstre i dette vindue (`Ctrl+F`).
