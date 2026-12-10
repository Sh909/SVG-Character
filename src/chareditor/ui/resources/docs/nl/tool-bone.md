# Bot

Sneltoets: `J`.

Bouwt skeletten. Zie [Skeletten en binding](guide-skeleton.md) voor hoe ze met de tekening werken.

## Met de muis

- **Sleep** om een bot te maken. Vanaf de punt van een bot ontstaat een verbonden kind; elders een kind van het geselecteerde bot of, zonder geselecteerd bot, het eerste bot van een nieuw skelet.
- **Sleep een bot** om het te verplaatsen, en **Alt+slepen aan de punt** wijzigt richting en lengte. Shift lijnt uit op 15°, en botten lijnen uit op draaipunten.
- Een bot dat niet bij de punt van zijn ouder begint, toont een stippellijn naar die punt, zoals in Blender, zodat je ziet waaraan het hangt.

## Toetsen

Met een geselecteerd bot:

| Toets | Wat het doet |
|---|---|
| `G` | Verplaatst het bot met de aanwijzer. Met uitlijnhulp aan hecht de kop zich aan de staart van een ander bot, en klikken daar maakt het een verbonden kind van dat bot. |
| `R` | Vraagt of er rond de kop of de staart gedraaid moet worden, en draait het dan met de aanwijzer. Shift lijnt uit op 15°. |
| `S` | Wijzigt de lengte. |
| `E` | Extrudeert een nieuw bot uit de punt. |
| `Shift+D` | Dupliceert het met zijn kinderen. |
| `Alt+F` | Laat het de andere kant op wijzen. |
| `Delete` | Verwijdert het met zijn kinderen. |

Terwijl `G`, `R`, `S` of `E` lopen, typ je een waarde (afstand, graden, factor of lengte) en druk je op `X` of `Y` om een as te vergrendelen; `Backspace` corrigeert. Klikken of `Enter` bevestigt; `Esc` of de rechtermuisknop annuleert. Elk is één stap ongedaan maken.

## Het rechtermuisknopmenu

Klik met de rechtermuisknop op een bot:

- **Ouder verwijderen:** het wordt een wortelbot en blijft waar het is.
- **Met ouder verbinden:** verplaatst de kop naar de staart van de ouder.
- **Ouder instellen:** elk bot van het skelet dat niet zijn eigen kind is; het blijft waar het is.
- **Verplaatsen (G), Draaien (R), Lengte (S), Extruderen (E), Dupliceren (Shift+D)**.
- **Onderverdelen:** een keten over dezelfde lijn. Gebonden tekening en sleutels blijven bij het eerste stuk.
- **Richting omdraaien (Alt+F)**.
- **Symmetrisch maken (.L / .R):** spiegelt een bot met de naam `.L` of `.R`, en zijn kinderen, over het eerste wortelbot. Voer het opnieuw uit na het bewerken van één kant.
- **Hernoemen…** en **Bot verwijderen**.
