# Beweging genereren

Animatie ▸ Beweging genereren… zet sleutels voor een beweging op de geselecteerde objecten of het geselecteerde bot, zodat geen punt met de hand uitgerekend hoeft te worden. Kies eerst een animatie in de [Tijdlijn](panel-timeline.md). Het is één stap ongedaan maken.

Een object zonder net krijgt er een met 16 punten op de contour. Om de punten te beheersen, maak je eerst het [net](tool-mesh.md).

## De bewegingen

| Beweging | Wat het doet | Op een bot |
|---|---|---|
| Golf | Toppen reizen over het object, zoals bij een vlag. | Niet beschikbaar |
| Zweven | Alles beweegt samen. | Verplaatst het bot |
| Puls | Het groeit en krimpt vanuit het midden, zoals ademen. | Schaalt het bot |
| Zwaaien | Eén kant blijft stil en de andere zwaait, krommend als gras. | Draait het bot |

## De opties

- **Hoeveelheid:** hoe ver, in pagina-eenheden. Op een bot is Zwaaien in graden en Puls in procenten.
- **Cycli:** hoe vaak het zich herhaalt in de gekozen frames.
- **Golven:** hoeveel golven in de breedte van het object passen.
- **Richting:** waarheen het beweegt op de pagina; 0 is rechts en 90 is omlaag. De stille kant ligt een kwartslag met de klok mee daarvan: bij omlaag is dat links, bij rechts de onderkant, bij links de bovenkant, en bij omhoog rechts.
- **Eén kant blijft stil:** de golf groeit vanaf die kant, zoals een vlag aan de mast.
- **Eerste frame, Laatste frame:** het te vullen stuk. Bestaande sleutels worden vervangen.
- **Sleutel elke:** hoe vaak een sleutel gezet wordt. Minder sleutels zijn makkelijker te bewerken, en de frames ertussen worden geïnterpoleerd.
- **Toevoegen aan de bestaande sleutels:** legt het eroverheen, zodat iets tegelijk kan zweven en golven.

## Lussen

Elke beweging komt terug waar ze begon. Over een hele lusanimatie zet ze **Sluiten** aan in de Tijdlijn, zodat ze zonder sprong herhaalt, hoe ver de sleutels ook uit elkaar liggen.
