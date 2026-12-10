# Deformér med net og Konturnet

Begge bøjer et objekt eller en gruppe med punkter, du trækker i. Tegningen flyder blødt gennem dem, og stregen følger kanten med sin sædvanlige bredde. Gradienter bøjer med formen, også på tværs af alle objekter i en gruppe.

Den tegnede grafik forbliver uændret indtil Anvend, så en deformation altid kan ændres eller fjernes. Et objekt har ét net, af én slags: Fjern det for at bruge det andet værktøj.

Hvor en netændring havner, afhænger af tilstanden:

- **I positur-tilstand med en animation** sætter en flytning nøgle på nettet i det aktuelle billede, så det animeres.
- **Ellers** består deformationen.

Et stykke med net kan også bindes til en knogle: nettet former det, og knoglen bærer det. For at flytte det uden at regne punkter ud, se [Generér bevægelse](guide-motion.md).

## Deformér med net

Genvej: `Shift+M`.

Et gitter over objektet, til brede deformationer som et flag eller en sammentrykning.

Klik på et objekt eller en gruppe for at lægge et gitter over det, og træk i dets punkter.

Værktøjskontroller:

- **Rækker** og **Kolonner:** gitterets størrelse. Når de ændres, bevares deformationen så tæt, som det nye gitter tillader.
- **Nulstil:** sætter hvert punkt tilbage i hvile.
- **Anvend:** bager deformationen ind i tegningen, hvis former bliver til stier. Nettet og dets nøgler forsvinder.
- **Fjern:** tager nettet af; tegningen vender tilbage til, som den blev tegnet.

## Konturnet

Genvej: `Shift+K`.

Punkter, du selv placerer, til at følge en figurs omrids.

Klik på et objekt eller en gruppe, og klik så for at placere punkter. Nær omridset fastgøres de til det, og en forhåndsvisning viser hvor; inde i objektet bliver de, hvor du klikker. Formen går præcist gennem hvert punkt, og et nyt punkt ændrer ikke formen, i noget billede.

Værktøjskontroller:

- **Punkter** og **Auto:** placerer så mange punkter langs konturen, hjørner først, i stedet for de eksisterende. På en gruppe går de rundt om formernes samlede omrids.
- **Nulstil, Anvend** og **Fjern,** som ovenfor.

## Taster, i begge

| Tast | Hvad den gør |
|---|---|
| Shift+klik, eller træk rundt om | Markerer flere punkter. |
| `Ctrl+A` | Markerer alle punkterne. |
| Piletaster | Skubber de markerede punkter. Uden markering går `Left` og `Right` til keyframes. |
| `Ctrl+Left`, `Ctrl+Right` | Går gennem billederne. |
| `Delete` | Deformér med net sætter dem tilbage i hvile; Konturnet fjerner dem. |
| `Esc` | Fjerner markeringen af punkterne, derefter af objektet. |

## Godt at vide

- **Anvend afviser en bøjet gradient,** fordi en sti ikke kan rumme den. Behold nettet: det gengives og eksporteres, som det ses.
- **Beskæringer og masker bøjer ikke.**
- **Vend om, Forenkl og Del op dropper nettet,** så anvend det først.
- I SVG skrives en bøjet gradient som tynde ensfarvede bånd. Se [SVG-filer](guide-svg.md).
