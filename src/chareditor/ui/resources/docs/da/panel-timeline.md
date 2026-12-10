# Tidslinje

Åbn den med `Ctrl+Alt+T`. Den ligger nederst i vinduet; træk i dens øverste kant for at ændre højden. Se [Animation](guide-animation.md) om, hvordan nøgler virker.

## Første række: animationen

- Listen vælger animationen, hvilket skifter til positur-tilstand. **(ingen: fri positur)** går tilbage til hvert skelets frie positur.
- **Ny, Duplikér, Omdøb, Slet**.
- **fps:** billeder pr. sekund.
- **billeder:** hvor lang den er.
- **Løkke:** den starter forfra ved slutningen.
- **Luk:** hvert spors sidste nøgler fortsætter mod de første, så en løkke ikke behøver en nøgle for at komme tilbage, og kurven løber blødt gennem samlingen.

## Anden række: afspilning og nøgler

- Knapperne for første, forrige, næste og sidste billede, **Afspil** (`Space`) og **Billede**. `Ctrl+Left` og `Ctrl+Right` går gennem billeder, og `Left` og `Right` gennem keyframes.
- **Vis knogler:** skjuler knoglerne på lærredet, så figuren, eller det der animeres, ses uden dem (`Ctrl+Shift+H`).
- **Automatisk nøgle:** en knogle i positur får nøgle i det aktuelle billede. Slået fra afventer ændringer indtil **Nøgle (K)**, og går du til et andet billede, droppes de.
- **Vis, Skjul:** sætter nøgle for synlige eller skjulte markerede objekter fra dette billede.
- **+ Keyframe:** markerer dette billede som keyframe.
- **Lås ◀, Lås ▶:** en nøgle mellem to keyframes sætter først nøgle på sporet i forrige eller næste keyframe med det, det viste dér, så keyframes' positurer ikke ændres.

## Rækkerne

Hver animeret knogle eller egenskab har en række. En "⇄"-række er en skiftegruppe, en "◐"-række en animeret egenskab og en "▦"-række et net.

- **Klik på et billede** for at gå dertil, og træk for at spole.
- **Træk i en nøgle** for at flytte den. `Delete` fjerner den markerede nøgle.
- **Nøgler viser, hvordan de fortsætter:** ruder er lineære, afrundede firkanter bløde (med en prik: TCB), cirkler blød ind og ud, og firkanter trin.
- **Højreklik på en nøgle** for at vælge dens interpolation, med TCB-indstillinger… for spænding, kontinuitet og hældning, eller Slet nøgle.

## Linealen

Keyframes er trekanter på linealen, med en stiplet linje tværs over rækkerne.

- **Dobbeltklik på en** for at omdøbe den.
- **Træk i en** for at ændre timingen: se [Animation](guide-animation.md).
- **Højreklik på linealen** for at tilføje en, og højreklik på en for Omdøb…, Aktiv, Duplikér til billede…, Slet keyframe og Slet keyframe og dens nøgler.
