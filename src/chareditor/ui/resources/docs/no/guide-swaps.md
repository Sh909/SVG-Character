# Sprite-bytte og lip-sync

## Synlighetsnøkler

Velg objekter i [Lag og objekter](panel-layers.md), og trykk **Vis** eller **Skjul** i Tidslinje for å bytte dem fra gjeldende bilde. Før et objekts første synlighetsnøkkel vises det slik tegningen lagrer det.

## Vekslingsgrupper

Den enklere måten å bytte sprites på, som munnformer, åpne og lukkede hender eller øyne.

1. Legg variantene av delen i en gruppe.
2. Bruk Objekt ▸ Vekslingsgruppe, eller høyreklikk på den i panelet Lag. Da viser den bare ett barn; de andre er grå i panelet.
3. Velg barnet som vises med høyreklikk ▸ Vis i vekslingen i panelet Lag, eller med Objekt ▸ Neste barn i vekslingen (`Alt+.`) og Forrige barn i vekslingen (`Alt+,`), på gruppen eller et av barna.

I positur-modus med en animasjon setter hver endring nøkkel i gjeldende bilde, i en "⇄"-rad i Tidslinje; hold pekeren over en nøkkel for å se barnet den viser. Ellers endres barnet gruppen viser som standard. Bein, beskjæringer og eksport virker som med enhver gruppe.

## Lip-sync

Animasjon ▸ Importer lip-sync…:

1. Velg munnens vekslingsgruppe.
2. Åpne en Papagayo-fil `.pgo` eller en Rhubarb Lip Sync-fil (`.tsv`, `.xml`, `.json`). Rhubarb lager en automatisk fra en `.wav`.
3. En tabell viser hvert fonem med munnen det viser, fylt ut etter navn, uten forskjell på store og små bokstaver; `rest`, `X` og `closed` teller som samme form. Endre hvilken som helst, eller velg "behold forrige munn".

Nøklene starter ved det valgte bildet, gjeldende som standard, og erstatter gruppens nøkler på den strekningen. Animasjonen vokser om nødvendig. Lyden spilles ikke av.
