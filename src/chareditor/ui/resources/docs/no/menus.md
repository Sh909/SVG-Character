# Menyer

Hvert punkt i hver meny. Paneler som en meny åpner, har egen side.

## Fil

| Punkt | Hurtigtast | Hva det gjør |
|---|---|---|
| Ny | `Ctrl+N` | Starter et tomt prosjekt. |
| Åpne… | `Ctrl+O` | Åpner et `.chrproj`-prosjekt, eller en `.svg` som et nytt, ulagret dokument. |
| Lagre | `Ctrl+S` | Lagrer prosjektet. |
| Lagre som… | `Ctrl+Shift+S` | Lagrer prosjektet med et annet navn. |
| Importer… | `Ctrl+I` | Legger en SVG til dette dokumentet, med én gruppe per SVG-lag. Se [SVG-filer](guide-svg.md). |
| Eksporter… | `Ctrl+Shift+E` | Åpner panelet [Eksporter](panel-export.md) på fanen Bilde. |
| Eksporter animasjon… | `Ctrl+Shift+X` | Åpner panelet Eksporter på fanen Animasjon. |
| Dokumentegenskaper… | `Ctrl+Shift+D` | Åpner [Dokumentegenskaper](panel-document.md). |
| Avslutt | `Ctrl+Q` | Lukker appen og spør først om ulagrede endringer. |

## Rediger

| Punkt | Hurtigtast | Hva det gjør |
|---|---|---|
| Angre | `Ctrl+Z` | Angrer siste steg. |
| Gjør om | `Ctrl+Shift+Z` | Gjør det om (`Ctrl+Y` virker også). |
| Klipp ut | `Ctrl+X` | Kopierer utvalget og sletter det. |
| Kopier | `Ctrl+C` | Kopierer utvalget. |
| Lim inn | `Ctrl+V` | Limer inn, litt unna originalen. |
| Lim inn på plass | `Ctrl+Alt+V` | Limer inn der originalen var. |
| Dupliser | `Ctrl+D` | Kopierer utvalget rett over seg selv. |
| Slett | `Del` | Sletter utvalget (`Backspace` virker også). |
| Velg alt | `Ctrl+A` | Velger alle objekter som verken er skjult eller låst, i alle lag. |
| Opphev valg | | Velger ingenting (`Esc` med Velger). |
| Tilpass side til utvalg | `Ctrl+Shift+R` | Tilpasser siden til utvalget, eller til tegningen hvis ingenting er valgt. |
| Innstillinger… | `Ctrl+Shift+P` | Åpner [Innstillinger](panel-preferences.md). |
| Tillat KI-tilkobling | | Lar en KI redigere det åpne dokumentet. Se [KI og kommandolinje](ai-and-cli.md). |

## Vis

| Punkt | Hurtigtast | Hva det gjør |
|---|---|---|
| Zoom ▸ Zoom inn | `+` | Zoomer inn. |
| Zoom ▸ Zoom ut | `-` | Zoomer ut. |
| Zoom ▸ Zoom 1:1 | `1` | Én dokumentenhet er én skjermpiksel. |
| Zoom ▸ Zoom til utvalg | `3` | Får utvalget til å passe i visningen. |
| Zoom ▸ Zoom til tegning | `4` | Får hele tegningen til å passe i visningen. |
| Zoom ▸ Zoom til side | `5` | Får siden til å passe i visningen. |
| Zoom ▸ Midtstill side | `Ctrl+4` | Midtstiller siden uten å zoome. |
| Vis/Skjul ▸ Kommandolinje | | Viser eller skjuler kommandolinjen. |
| Vis/Skjul ▸ Verktøykontroll-linje | | Viser eller skjuler verktøyets alternativer. |
| Vis/Skjul ▸ Verktøykasse | | Viser eller skjuler verktøyene. |
| Vis/Skjul ▸ Linjaler | `Ctrl+R` | Viser eller skjuler linjalene. |
| Vis/Skjul ▸ Palett | | Viser eller skjuler fargene. |
| Vis/Skjul ▸ Statuslinje | | Viser eller skjuler statuslinjen. |
| Siderutenett | `#` | Viser eller skjuler rutenettet. |
| Festing ▸ Slå på festing | `%` | Slår [festing](interface.md) på og av. |
| Festing ▸ Rutenett | | Fester til rutenettet, mens det vises. |
| Festing ▸ Noder | | Fester til nodene på stier. |
| Festing ▸ Objektkanter | | Fester til omriss. |
| Festing ▸ Avgrensningsbokser | | Fester til hjørner, midtpunkter og sentre på bokser. |
| Festing ▸ Side | | Fester til siden. |

## Lag

| Punkt | Hurtigtast | Hva det gjør |
|---|---|---|
| Lag og objekter… | `Ctrl+Shift+L` | Åpner [Lag og objekter](panel-layers.md). |
| Legg til lag | `Ctrl+Shift+N` | Legger til et lag. |
| Gi nytt navn til lag… | | Gir gjeldende lag nytt navn. |
| Dupliser gjeldende lag | | Kopierer gjeldende lag med innholdet. |

## Objekt

| Punkt | Hurtigtast | Hva det gjør |
|---|---|---|
| Lag og objekter… | `Ctrl+Shift+L` | Åpner det panelet. |
| Fyll og strek… | `Ctrl+Shift+F` | Åpner [Fyll og strek](panel-fill-stroke.md). |
| Tekst og skrift… | `Ctrl+Shift+T` | Åpner [Tekst og skrift](panel-text.md). |
| Transformer… | `Ctrl+Shift+M` | Åpner [Transformer](panel-transform.md). |
| Juster og fordel… | `Ctrl+Shift+A` | Åpner [Juster og fordel](panel-align.md). |
| Grupper | `Ctrl+G` | Legger de valgte objektene i en gruppe. |
| Opphev gruppe | `Ctrl+Shift+G` | Oppløser de valgte gruppene (`Ctrl+U` virker også). |
| Vekslingsgruppe | | Får en gruppe til å vise ett barn om gangen. Se [Sprite-bytte](guide-swaps.md). |
| Neste barn i vekslingen | `Alt+.` | Viser neste barn. |
| Forrige barn i vekslingen | `Alt+,` | Viser forrige barn. |
| Beskjæring ▸ Angi beskjæring | | Viser bare det som er inni det øverste objektet. Se [Beskjæring og maske](guide-clip-mask.md). |
| Beskjæring ▸ Frigjør beskjæring | | Legger beskjæringen tilbake i tegningen. |
| Maske ▸ Angi maske | | Bruker lysstyrken til det øverste objektet som dekkevne. |
| Maske ▸ Frigjør maske | | Legger masken tilbake i tegningen. |
| Hev til toppen | `Home` | Legger utvalget over alt i laget. |
| Hev | `PgUp` | Hever det ett steg. |
| Senk | `PgDown` | Senker det ett steg. |
| Senk til bunnen | `End` | Legger det under alt i laget. |
| Roter 90° med klokken | `Ctrl+]` | Roterer det med klokken. |
| Roter 90° mot klokken | `Ctrl+[` | Roterer det mot klokken. |
| Speilvend vannrett | `H` | Speiler det fra venstre til høyre. |
| Speilvend loddrett | `V` | Speiler det fra topp til bunn. |

## Sti

Alt dette forklares i [Stier og boolske operasjoner](guide-paths.md).

| Punkt | Hurtigtast | Hva det gjør |
|---|---|---|
| Objekt til sti | `Ctrl+Shift+C` | Gjør former og tekster til redigerbare stier. |
| Strek til sti | `Ctrl+Alt+C` | Gjør en strek til en fylt form. |
| Union | `Ctrl++` | Forener objektene til ett. |
| Differanse | `Ctrl+-` | Skjærer det øverste objektet ut av det under. |
| Snitt | `Ctrl+*` | Beholder det de har felles. |
| Eksklusjon | `Ctrl+^` | Beholder det de ikke har felles. |
| Divisjon | `Ctrl+/` | Skjærer objektene under i fylte stykker langs det øverste. |
| Klipp sti | `Ctrl+Alt+/` | Deler omrissene deres langs det øverste. |
| Kombiner | `Ctrl+K` | Samler objekter i én sti. |
| Del opp | `Ctrl+Shift+K` | Legger hver delsti i sin egen sti. |
| Forenkle | `Ctrl+L` | Fjerner noder og beholder skarpe hjørner. |
| Snu | | Snur retningen på stien. |

## Tekst

| Punkt | Hurtigtast | Hva det gjør |
|---|---|---|
| Tekst og skrift… | `Ctrl+Shift+T` | Åpner [Tekst og skrift](panel-text.md). |

## Skjelett

| Punkt | Hurtigtast | Hva det gjør |
|---|---|---|
| Positur-modus | `Ctrl+Tab` | Bytter mellom redigering og positur. |
| Vis bein | `Ctrl+Shift+H` | Viser eller skjuler beina. |
| Bind til bein | `Ctrl+P` | Får de valgte objektene til å følge det valgte beinet. Se [Skjeletter og binding](guide-skeleton.md). |
| Bind mykt til skjelett | `Ctrl+Alt+P` | Får skjelettets bein til å bøye en form. |
| Løsne fra bein | | Frigjør de valgte objektene. |
| Tilbakestill bindeposisjon | | Setter beina tilbake i hvile. |
| Bein… | `Ctrl+Shift+J` | Åpner panelet [Bein](panel-bones.md). |

## Animasjon

| Punkt | Hurtigtast | Hva det gjør |
|---|---|---|
| Spill av / Pause | `Space` | Spiller av eller setter animasjonen på pause. Holdes den nede og dras på lerretet, panoreres det. |
| Forrige bilde | `Ctrl+Left` | Går ett bilde tilbake. |
| Neste bilde | `Ctrl+Right` | Går ett bilde frem. |
| Sett inn nøkkel | `K` | Setter nøkkel på det valgte beinet og de endrede. |
| Automatisk nøkkel | | Setter nøkkel på hver positur mens du lager den. |
| Legg til keyframe | | Markerer dette bildet som keyframe. Se [Animasjon](guide-animation.md). |
| Forrige keyframe | `Left` | Går til keyframen før. Se [Grensesnittet](interface.md) om når et verktøy bruker piltastene. |
| Neste keyframe | `Right` | Går til keyframen etter. |
| Lås forrige keyframe | | Beholder det keyframen før viser når du setter nøkler etter den. |
| Lås neste keyframe | | Beholder det keyframen etter viser når du setter nøkler før den. |
| Generer bevegelse… | | Setter nøkler for bølge, sveving, puls eller svingning. Se [Generer bevegelse](guide-motion.md). |
| Importer lip-sync… | | Setter nøkler på en munn fra en Papagayo- eller Rhubarb-fil. Se [Sprite-bytte](guide-swaps.md). |
| Tidslinje… | `Ctrl+Alt+T` | Åpner [Tidslinje](panel-timeline.md). |

## Hjelp

| Punkt | Hurtigtast | Hva det gjør |
|---|---|---|
| Dokumentasjon | | Åpner dette vinduet. |
| Om | | Forteller hva programmet er. |
