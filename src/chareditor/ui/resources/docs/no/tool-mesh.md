# Deformer med nett og Konturnett

Begge bøyer et objekt eller en gruppe med punkter du drar. Tegningen flyter mykt gjennom dem, og streken følger kanten med sin vanlige bredde. Gradienter bøyes med formen, også over alle objektene i en gruppe.

Den tegnede grafikken forblir uendret til Bruk, så en deformasjon alltid kan endres eller fjernes. Et objekt har ett nett, av én type: Fjern det for å bruke det andre verktøyet.

Hvor en nettendring havner, avhenger av modusen:

- **I positur-modus med en animasjon** setter en flytting nøkkel på nettet i gjeldende bilde, så det animeres.
- **Ellers** blir deformasjonen værende.

Et stykke med nett kan også bindes til et bein: nettet former det og beinet bærer det. For å flytte det uten å regne ut punkter, se [Generer bevegelse](guide-motion.md).

## Deformer med nett

Hurtigtast: `Shift+M`.

Et rutenett over objektet, for brede deformasjoner som et flagg eller en sammenklemming.

Klikk på et objekt eller en gruppe for å legge et rutenett over det, og dra punktene.

Verktøykontroller:

- **Rader** og **Kolonner:** størrelsen på rutenettet. Når de endres, beholdes deformasjonen så nær som det nye rutenettet tillater.
- **Tilbakestill:** setter hvert punkt tilbake i hvile.
- **Bruk:** baker deformasjonen inn i tegningen, der formene blir stier. Nettet og nøklene forsvinner.
- **Fjern:** tar av nettet; tegningen går tilbake til slik den ble tegnet.

## Konturnett

Hurtigtast: `Shift+K`.

Punkter du plasserer selv, for å følge omrisset av en figur.

Klikk på et objekt eller en gruppe, og klikk så for å plassere punkter. Nær omrisset festes de til det, og en forhåndsvisning viser hvor; inni objektet blir de der du klikker. Formen går nøyaktig gjennom hvert punkt, og et nytt punkt endrer ikke formen, i noe bilde.

Verktøykontroller:

- **Punkter** og **Auto:** plasserer så mange punkter langs konturen, hjørner først, i stedet for de eksisterende. På en gruppe går de rundt formenes samlede omriss.
- **Tilbakestill, Bruk** og **Fjern,** som ovenfor.

## Taster, i begge

| Tast | Hva den gjør |
|---|---|
| Shift+klikk, eller dra rundt | Velger flere punkter. |
| `Ctrl+A` | Velger alle punktene. |
| Piltaster | Dytter de valgte punktene. Uten utvalg går `Left` og `Right` til keyframes. |
| `Ctrl+Left`, `Ctrl+Right` | Går gjennom bildene. |
| `Delete` | Deformer med nett setter dem tilbake i hvile; Konturnett fjerner dem. |
| `Esc` | Opphever valget av punktene, deretter av objektet. |

## Greit å vite

- **Bruk avviser en bøyd gradient,** fordi en sti ikke kan inneholde den. Behold nettet: det gjengis og eksporteres slik det vises.
- **Beskjæringer og masker bøyes ikke.**
- **Snu, Forenkle og Del opp dropper nettet,** så bruk det først.
- I SVG skrives en bøyd gradient som tynne ensfargede bånd. Se [SVG-filer](guide-svg.md).
