# Kjente begrensninger

## Nett

- Beskjæringer og masker bøyes ikke.
- Strekbredden forblir konstant.
- Bruk avviser en bøyd gradient.
- Snu, Forenkle og Del opp dropper nettet: bruk det først.
- Verktøyet Node redigerer noder i hvile.
- Nettpunkter kan ennå ikke følge bein.

## Bein

- Med Bind mykt klemmer bøyninger over omtrent 120° formen.
- Gradienter, beskjæringer og masker bøyes ikke med myke bein, og strekbredden forblir konstant.
- Det finnes ikke manuelle vekter, og ennå ikke invers kinematikk.
- Beskjæringen til en gruppe følger ikke et bundet barn som beveger seg bort fra gruppen.
- Rotering av bein med ujevnt skalerte foreldre kan gjøre dem skjeve.

## Animasjon

- Det finnes ikke onion skin, og ikke Bézier-håndtak for overganger.
- Nøkler redigeres én om gangen.
- Gradienter animeres ikke.
- Dekkevnen til en gruppe multipliserer hvert element, så overlappende stykker skinner gjennom hverandre under toning.
- Panelet Lag gjør vekslingsbarn grå etter det lagrede barnet, ikke det animerte.
- Lip-sync-lyden spilles ikke av.

## Filer

- SVG-import hopper over flytende tekst, bilder, filtre, mønstre, markører og stiplinger, og sier fra.
- En GIF har ikke myk gjennomsiktighet.
- Unity-eksport lager oppdelte sprites, men ennå ikke noe AnimationClip.

## Redigering

- Det finnes ikke skjevhetshåndtak; bruk [Transformer](panel-transform.md).
- Koble sammen virker bare på to endenoder på samme sti.
- Strekmaling redigeres som en ensfarget farge i panelet.
- Lim inn forskyver kopien i stedet for å lime inn ved markøren.
