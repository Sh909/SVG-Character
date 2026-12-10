# Exportă

Deschide-l cu `Ctrl+Shift+E` pentru fila Imagine, sau `Ctrl+Shift+X` pentru fila Animație. Îl deschide și Exportă… din meniul clicului dreapta. Exportă ce arată documentul: poza, cadrul și plasele.

## Zona

Ca în Inkscape, butoanele aleg ce se exportă:

- **Pagină**.
- **Desen:** tot ce se vede.
- **Selecție:** obiectele selectate. Nu poate fi aleasă fără selecție, iar deschiderea panoului cu obiecte selectate începe cu ea.
- **Personalizată:** numerele **X, Y, W, H**. Tastarea unui număr trece la ea.

**Doar obiectele selectate** ascunde tot restul, și într-o zonă mai mare.

## Fila Imagine

- **Scară:** pixeli pe unitate de document. **Mărime** arată rezultatul în pixeli.
- **Format:** PNG, WebP (fără pierderi) sau SVG (vectorial).
- **Fundal:** Transparent, Alb, Negru sau Personalizat…. Un SVG nu are.
- **Fișier**, **Răsfoiește…** și **Exportă**.

## Fila Animație

Bifează una sau mai multe animații; cea activă pornește bifată.

- **Primul cadru, Ultimul cadru:** intervalul.
- **Imagini:** câte se iau din interval, distribuite egal; Toate ia fiecare cadru. Rândul de dedesubt listează cadrele și viteza. Fișierele animate și foile se redau la viteza care păstrează durata. O animație în buclă lasă afară sfârșitul intervalului, ca bucla să nu se poticnească; una redată o dată își păstrează primul și ultimul cadru.
- **Zona**. Într-o animație, Desen și Selecție încadrează desenul în fiecare cadru, ca să nu sară; doar Personalizată arată numere.
- **Format:** vezi mai jos.
- **Scară**.
- **Margine interioară:** pixeli transparenți în jurul desenului, când zona se potrivește.
- **Spațiere, Coloane:** spațiul dintre celulele unei foi, și câte pe lățime. Auto o face cam pătrată.
- **Fundal**.
- **Dosar, Numele fișierului** și **Exportă**.

## Formate

| Format | Ce scrie |
|---|---|
| GIF (256 de culori) | Un fișier animat pe animație. Nu are transparență fină, deci alege un fundal pentru margini curate. |
| APNG (alfa complet) | Un fișier animat, cu culoare și transparență complete. Se salvează ca `.png`, pe care îl deschide orice vizualizator: un APNG este un PNG care se mișcă. O foaie exportată în același dosar are același nume, așa că dați fiecăruia propriul dosar. |
| WebP (fișier mic) | Un fișier animat, fără pierderi, cu culoare și transparență complete. |
| Cadre PNG | Un PNG pe imagine. |
| Cadre SVG | Un fișier vectorial pe imagine. |
| Foaie + Godot | O foaie de sprite-uri pe animație și un `.tres`, o resursă SpriteFrames pentru Godot 4 cu fiecare animație, fps-ul și bucla ei. Păstrează PNG-urile lângă el, și folosește-l într-un AnimatedSprite2D. |
| Foaie + Unity | O foaie de sprite-uri pe animație cu `.png.meta`, importată ca Sprite (Multiple) și deja tăiată, cu pivotul în centru. Selectează sprite-urile și trage-le în scenă pentru a face un clip. |
| Foaie + JSON | O foaie de sprite-uri cu date „JSON Hash” TexturePacker, pe care le citesc Phaser și majoritatea importatoarelor de motoare. |

Numele fișierelor și dosarele urmează proiectul până le schimbi. Rezultatul, sau de ce a eșuat, apare în partea de jos a filei.
