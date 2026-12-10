# Kendte begrænsninger

## Net

- Beskæringer og masker bøjer ikke.
- Stregbredden forbliver konstant.
- Anvend afviser en bøjet gradient.
- Vend om, Forenkl og Del op dropper nettet: anvend det først.
- Værktøjet Knude redigerer knuder i hvile.
- Netpunkter kan endnu ikke følge knogler.

## Knogler

- Med Bind blødt kniber bøjninger over cirka 120° formen.
- Gradienter, beskæringer og masker bøjer ikke med bløde knogler, og stregbredden forbliver konstant.
- Der er ingen manuelle vægte, og endnu ingen invers kinematik.
- En gruppes beskæring følger ikke et bundet barn, der bevæger sig væk fra gruppen.
- Drejning af knogler med uensartet skalerede forældre kan gøre dem skæve.

## Animation

- Der er intet onion skin, og ingen Bézier-håndtag til overgange.
- Nøgler redigeres én ad gangen.
- Gradienter animeres ikke.
- En gruppes dækkevne multiplicerer hvert element, så overlappende stykker skinner igennem hinanden under toning.
- Panelet Lag gør skiftebørn grå efter det gemte barn, ikke det animerede.
- Lip-sync-lyden afspilles ikke.

## Filer

- SVG-import springer flydende tekst, billeder, filtre, mønstre, markører og stiplinger over og siger det.
- En GIF har ingen blød gennemsigtighed.
- Unity-eksport laver opskårne sprites, men endnu intet AnimationClip.

## Redigering

- Der er ingen skævhedshåndtag; brug [Transformér](panel-transform.md).
- Forbind virker kun på to endeknuder på samme sti.
- Stregmaling redigeres som en ensfarvet farve i panelet.
- Sæt ind forskyder kopien i stedet for at indsætte ved markøren.
