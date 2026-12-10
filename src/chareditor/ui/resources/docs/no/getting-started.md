# Kom i gang

Character Editor lager SVG-ressurser til dataspill, som figurer, rekvisitter og grensesnittelementer, og animerer dem med 2D-bein. Oppsettet ligner Inkscape og beholder hurtigtastene, så Inkscape-brukere vil føle seg hjemme.

## Din første animerte figur

1. **Tegn delene.** Trykk `R` for verktøyet [Rektangel](tool-shapes.md) og dra på siden, deretter `E` for Ellipse. Klikk på en farge i paletten nederst for å fylle det valgte, og Shift+klikk for å angi streken.
2. **Grupper det som beveger seg sammen.** Trykk `S` for [Velger](tool-select.md), velg noen objekter, høyreklikk på dem og velg Grupper.
3. **Bygg et skjelett.** Trykk `J` for verktøyet [Bein](tool-bone.md) og dra fra et ledd til det neste. Å dra fra spissen av et bein lager et tilkoblet barn.
4. **Bind tegningen.** Med Velger velger du en del, Shift+klikker på beinet og trykker `Ctrl+P`. Se [Skjeletter og binding](guide-skeleton.md).
5. **Animer.** Trykk Ny i [Tidslinje](panel-timeline.md). Gå til et bilde og dra et bein med verktøyet [Positur](tool-pose.md) (`O`): med Automatisk nøkkel på settes en nøkkel der. Trykk Spill av for å se.
6. **Eller generer bevegelsen.** Velg et objekt og bruk Animasjon ▸ Generer bevegelse… for en [bølge, sveving, puls eller svingning](guide-motion.md), uten å regne ut nøkler.
7. **Eksporter.** Trykk `Ctrl+Shift+X` for panelet [Eksporter](panel-export.md): en GIF, bilder eller et sprite-ark for Godot eller Unity.

Lagre arbeidet med `Ctrl+S`. Prosjekter er `.chrproj`-filer.

## To moduser

- **Redigeringsmodus** er der du tegner og bygger skjeletter.
- **Positur-modus** (`Ctrl+Tab`) er der du setter positurer og animerer. En positur endrer aldri tegningen: bare hvordan den vises, og Tilbakestill bindeposisjon bringer alt tilbake.

Velger du en animasjon i Tidslinje, går du til positur-modus. Verktøyene Positur, Zoom, Mål, Deformer med nett og Konturnett virker der; de andre går tilbake til redigeringsmodus.

## Hvor du kan gå videre

- [Grensesnittet](interface.md): delene av vinduet.
- [Menyer](menus.md): hva hvert menypunkt gjør.
- [Hurtigtaster](shortcuts.md): alle på én side.
- Søk med feltet øverst til venstre i dette vinduet (`Ctrl+F`).
