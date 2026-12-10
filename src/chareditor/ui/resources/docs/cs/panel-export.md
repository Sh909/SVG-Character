# Exportovat

Otevřete ho pomocí `Ctrl+Shift+E` pro kartu Obrázek, nebo `Ctrl+Shift+X` pro kartu Animace. Otevírá ho i Exportovat… v nabídce pravého tlačítka. Exportuje, co dokument ukazuje: pózu, snímek a sítě.

## Oblast

Jako v Inkscape tlačítka volí, co exportovat:

- **Stránka**.
- **Kresba:** vše, co je vidět.
- **Výběr:** vybrané objekty. Nelze ho zvolit bez výběru a otevření panelu s vybranými objekty začíná na něm.
- **Vlastní:** čísla **X, Y, W, H**. Zadání čísla na něj přepne.

**Jen vybrané objekty** skryje vše ostatní, i uvnitř větší oblasti.

## Karta Obrázek

- **Měřítko:** pixely na jednotku dokumentu. **Velikost** ukazuje výsledek v pixelech.
- **Formát:** PNG, WebP (bezeztrátový) nebo SVG (vektor).
- **Pozadí:** Průhledné, Bílá, Černá nebo Vlastní…. SVG žádné nemá.
- **Soubor**, **Procházet…** a **Exportovat**.

## Karta Animace

Zaškrtněte jednu nebo více animací; aktivní začíná zaškrtnutá.

- **První snímek, Poslední snímek:** rozsah.
- **Obrázky:** kolik vzít z rozsahu, rovnoměrně rozložených; Vše vezme každý snímek. Řádek pod tím uvádí snímky a rychlost. Animované soubory a listy se přehrávají rychlostí, která zachová délku. Smyčková animace vynechá konec rozsahu, aby smyčka nezadrhávala; přehrávaná jednou si ponechá první a poslední snímek.
- **Oblast**. V animaci Kresba a Výběr obsáhnou grafiku v každém snímku, aby neskákala; čísla ukazuje jen Vlastní.
- **Formát:** viz níže.
- **Měřítko**.
- **Vnitřní okraj:** průhledné pixely kolem grafiky, když se oblast přizpůsobuje.
- **Rozestup, Sloupce:** mezera mezi buňkami listu a kolik jich je na šířku. Auto ho udělá přibližně čtvercový.
- **Pozadí**.
- **Složka, Název souboru** a **Exportovat**.

## Formáty

| Formát | Co zapisuje |
|---|---|
| GIF (256 barev) | Jeden animovaný soubor na animaci. Nemá měkkou průhlednost, takže pro čisté okraje zvolte pozadí. |
| APNG (plná alfa) | Jeden animovaný soubor, s plnými barvami a průhledností. Ukládá se jako `.png`, který otevře každý prohlížeč: APNG je PNG, které se hýbe. List exportovaný do stejné složky má stejný název, takže dejte každému vlastní složku. |
| WebP (malý soubor) | Jeden animovaný soubor, bezeztrátový, s plnými barvami a průhledností. |
| Snímky PNG | Jedno PNG na obrázek. |
| Snímky SVG | Jeden vektorový soubor na obrázek. |
| List + Godot | Jeden list spritů na animaci a `.tres`, prostředek SpriteFrames pro Godot 4 s každou animací, jejími fps a smyčkou. Ponechte soubory PNG vedle něj a použijte ho v AnimatedSprite2D. |
| List + Unity | Jeden list spritů na animaci s jeho `.png.meta`, importovaný jako Sprite (Multiple) a už rozřezaný, s pivotem uprostřed. Vyberte sprity a přetáhněte je do scény, čímž vytvoříte klip. |
| List + JSON | List spritů s daty „JSON Hash“ TexturePacker, která čte Phaser a většina importérů enginů. |

Názvy souborů a složky sledují projekt, dokud je nezměníte. Výsledek, nebo proč selhal, se ukáže dole na kartě.
