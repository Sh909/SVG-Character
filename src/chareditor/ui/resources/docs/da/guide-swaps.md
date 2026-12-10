# Sprite-skift og lip-sync

## Synlighedsnøgler

Markér objekter i [Lag og objekter](panel-layers.md), og tryk på **Vis** eller **Skjul** i Tidslinje for at skifte dem fra det aktuelle billede. Før et objekts første synlighedsnøgle vises det, som tegningen gemmer det.

## Skiftegrupper

Den nemmere måde at skifte sprites på, såsom mundformer, åbne og lukkede hænder eller øjne.

1. Læg delens varianter i en gruppe.
2. Brug Objekt ▸ Skiftegruppe, eller højreklik på den i panelet Lag. Den viser så kun ét barn; de andre er grå i panelet.
3. Vælg det viste barn med højreklik ▸ Vis i skiftet i panelet Lag, eller med Objekt ▸ Næste barn i skiftet (`Alt+.`) og Forrige barn i skiftet (`Alt+,`), på gruppen eller et af dens børn.

I positur-tilstand med en animation sætter hver ændring nøgle i det aktuelle billede, i en "⇄"-række i Tidslinje; hold markøren over en nøgle for at se det barn, den viser. Ellers ændres det barn, gruppen viser som standard. Knogler, beskæringer og eksport virker som med enhver gruppe.

## Lip-sync

Animation ▸ Importér lip-sync…:

1. Markér mundens skiftegruppe.
2. Åbn en Papagayo-fil `.pgo` eller en Rhubarb Lip Sync-fil (`.tsv`, `.xml`, `.json`). Rhubarb laver en automatisk fra en `.wav`.
3. En tabel viser hvert fonem med den mund, det viser, udfyldt efter navn, uden forskel på store og små bogstaver; `rest`, `X` og `closed` tæller som samme form. Skift hvilken som helst, eller vælg "behold forrige mund".

Nøglerne starter ved det valgte billede, det aktuelle som standard, og erstatter gruppens nøgler i det stykke. Animationen vokser om nødvendigt. Lyden afspilles ikke.
