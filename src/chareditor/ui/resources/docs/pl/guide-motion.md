# Generowanie ruchu

Animacja ▸ Generuj ruch… wstawia klucze ruchu na zaznaczonych obiektach lub zaznaczonej kości, więc żadnego punktu nie trzeba obliczać ręcznie. Najpierw wybierz animację na [Osi czasu](panel-timeline.md). To jeden krok cofania.

Obiekt bez siatki dostaje siatkę z 16 punktami na konturze. Aby sterować punktami, najpierw utwórz [siatkę](tool-mesh.md).

## Ruchy

| Ruch | Co robi | Na kości |
|---|---|---|
| Fala | Grzbiety przechodzą przez obiekt, jak na fladze. | Niedostępne |
| Unoszenie | Wszystko porusza się razem. | Przesuwa kość |
| Puls | Rośnie i maleje od środka, jak przy oddychaniu. | Skaluje kość |
| Kołysanie | Jedna strona pozostaje nieruchoma, a druga się kołysze, wyginając się jak trawa. | Obraca kość |

## Opcje

- **Ilość:** jak daleko, w jednostkach strony. Na kości Kołysanie jest w stopniach, a Puls w procentach.
- **Cykle:** ile razy powtarza się w wybranych klatkach.
- **Fale:** ile fal mieści się w szerokości obiektu.
- **Kierunek:** dokąd porusza się na stronie; 0 to prawo, a 90 dół. Nieruchoma strona jest o ćwierć obrotu zgodnie z ruchem wskazówek od niego: przy ruchu w dół to lewa, w prawo dół, w lewo góra, a w górę prawa.
- **Jedna strona pozostaje nieruchoma:** fala narasta od tej strony, jak flaga na maszcie.
- **Pierwsza klatka, Ostatnia klatka:** odcinek do wypełnienia. Istniejące klucze są zastępowane.
- **Klucz co:** jak często wstawiać klucz. Mniej kluczy łatwiej edytować, a klatki pomiędzy są interpolowane.
- **Dodaj do istniejących kluczy:** nakłada na wierzch, aby coś mogło jednocześnie się unosić i falować.

## Pętle

Każdy ruch wraca do miejsca początku. Na całej zapętlonej animacji włącza **Zamknij** na Osi czasu, więc zapętla się bez skoku, niezależnie od odległości między kluczami.
