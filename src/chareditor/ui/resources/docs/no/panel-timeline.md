# Tidslinje

Åpne den med `Ctrl+Alt+T`. Den ligger nederst i vinduet; dra den øverste kanten for å endre høyden. Se [Animasjon](guide-animation.md) om hvordan nøkler virker.

## Første rad: animasjonen

- Listen velger animasjonen, noe som går til positur-modus. **(ingen: fri positur)** går tilbake til hvert skjeletts frie positur.
- **Ny, Dupliser, Gi nytt navn, Slett**.
- **fps:** bilder per sekund.
- **bilder:** hvor lang den er.
- **Løkke:** den starter på nytt ved slutten.
- **Lukk:** de siste nøklene i hvert spor fortsetter mot de første, så en løkke ikke trenger en nøkkel for å komme tilbake, og kurven går mykt gjennom skjøten.

## Andre rad: avspilling og nøkler

- Knappene for første, forrige, neste og siste bilde, **Spill av** (`Space`) og **Bilde**. `Ctrl+Left` og `Ctrl+Right` går gjennom bilder, og `Left` og `Right` gjennom keyframes.
- **Vis bein:** skjuler beina på lerretet, så figuren, eller det som animeres, vises uten dem (`Ctrl+Shift+H`).
- **Automatisk nøkkel:** å sette et bein i positur setter nøkkel i gjeldende bilde. Av venter endringer til **Nøkkel (K)**, og går du til et annet bilde, droppes de.
- **Vis, Skjul:** setter nøkkel for synlige eller skjulte valgte objekter fra dette bildet.
- **+ Keyframe:** markerer dette bildet som keyframe.
- **Lås ◀, Lås ▶:** en nøkkel mellom to keyframes setter først nøkkel på sporet i forrige eller neste keyframe med det det viste der, så keyframenes positurer ikke endres.

## Radene

Hvert animerte bein eller hver animerte egenskap har en rad. En "⇄"-rad er en vekslingsgruppe, en "◐"-rad en animert egenskap og en "▦"-rad et nett.

- **Klikk på et bilde** for å gå dit, og dra for å spole.
- **Dra en nøkkel** for å flytte den. `Delete` fjerner den valgte nøkkelen.
- **Nøkler viser hvordan de fortsetter:** ruter er lineære, avrundede firkanter myke (med en prikk: TCB), sirkler myk inn og ut, og firkanter steg.
- **Høyreklikk på en nøkkel** for å velge interpolasjonen, med TCB-innstillinger… for spenning, kontinuitet og helling, eller Slett nøkkel.

## Linjalen

Keyframes er trekanter på linjalen, med en stiplet linje over radene.

- **Dobbeltklikk på en** for å gi den nytt navn.
- **Dra en** for å endre timingen: se [Animasjon](guide-animation.md).
- **Høyreklikk på linjalen** for å legge til en, og høyreklikk på en for Gi nytt navn…, Aktiv, Dupliser til bilde…, Slett keyframe og Slett keyframe og nøklene dens.
