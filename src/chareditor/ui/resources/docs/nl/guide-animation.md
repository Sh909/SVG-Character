# Animatie

Animaties horen bij het document, dus één animatie kan meerdere skeletten bewegen, zoals een personage en zijn wapen. Maak ze in de [Tijdlijn](panel-timeline.md).

## Sleutels

Met **Automatische sleutel** aan, de standaard, zet een bot poseren een sleutel in het huidige frame. Uit blijven wijzigingen hangen tot Sleutel invoegen (`K`), dat een sleutel zet op het geselecteerde bot en de gewijzigde; naar een ander frame gaan laat vallen wat geen sleutel kreeg.

Tussen sleutels wordt de pose geïnterpoleerd. Voor de eerste en na de laatste sleutel geldt de dichtstbijzijnde. Voor een lus die geen sleutel nodig heeft om terug te komen, zet je **Sluiten** aan in de Tijdlijn.

## Interpolatie

Klik met de rechtermuisknop op een sleutel om te kiezen hoe die doorgaat naar de volgende:

- **Vloeiend (begrensd):** de standaard. Een vloeiende curve door de sleutels die er nooit voorbij gaat, dus hij stuitert niet.
- **Vloeiend (TCB):** een vloeiende curve gevormd door de spanning, continuïteit en neiging van de sleutel, van -1 tot 1, in TCB-instellingen…. Met alles op 0 kan hij iets voorbij een piek gaan.
- **Lineair, Vloeiend in en uit** of **Stap (vasthouden)**.

## Wat geanimeerd kan worden

- **Botten,** met het gereedschap Pose.
- **Netten,** met de [netgereedschappen](tool-mesh.md): een verplaatsing zet een sleutel in het huidige frame.
- **Dekking en effen kleuren,** voor schadeflitsen, vervagingen en kleurwisselingen: in de pose-modus met een animatie zet het wijzigen van de dekking, een effen vulling of een effen lijn van de geselecteerde objecten een sleutel in het huidige frame, in plaats van de tekening te wijzigen. Dat geldt voor het paneel, het palet en het pipet. De dekking van een groep vermenigvuldigt die van alles erin. Verlopen en "geen verf" worden niet geanimeerd: die wijzigingen bewerken nog steeds de tekening, net als lijndikte.
- **Zichtbaarheid en sprite-wissels:** zie [Sprite-wissels en lip-sync](guide-swaps.md).

Om beweging voor je te laten uitrekenen, zie [Beweging genereren](guide-motion.md).

## Keyframes

Benoemde markeringen voor de hoofdposes van een animatie, zoals contact en passeren, zoals in Synfig. Ze verschijnen als driehoeken op de liniaal. Voeg er een toe met **+ Keyframe**, of met de rechtermuisknop op de liniaal. Een keyframe voegt uit zichzelf geen sleutels toe. `Left` en `Right` springen ertussen.

- **Sleep een keyframe om de timing te wijzigen:** de sleutels in zijn frame bewegen mee, de sleutels tussen hem en de naburige keyframes worden in de tijd uitgerekt of samengedrukt, vanaf frame 0 als er geen ervoor ligt, en na het laatste keyframe schuiven ze mee. Sleutels die op één frame samengedrukt zijn, houden er één. Inactieve keyframes, in grijs, bewegen alleen.
- **Dupliceren naar frame…** zet op elk spoor in een ander frame een sleutel met wat het keyframe toont.
- **Vergrendeling ◀ en Vergrendeling ▶,** standaard aan en onthouden: een sleutel tussen twee keyframes zet eerst een sleutel op het spoor in het vorige of volgende keyframe met wat het daar toonde, zodat de poses van de keyframes niet veranderen.

## Afspelen

Gebruik de knop Afspelen of `Space`. `Ctrl+Left` en `Ctrl+Right` gaan door de frames.
