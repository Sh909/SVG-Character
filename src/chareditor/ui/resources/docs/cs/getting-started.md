# Začínáme

Character Editor vytváří prostředky SVG pro videohry, například postavy, rekvizity a prvky rozhraní, a animuje je pomocí 2D kostí. Je uspořádán jako Inkscape a zachovává jeho zkratky, takže uživatelé Inkscape se budou cítit jako doma.

## Vaše první animovaná postava

1. **Nakreslete části.** Stiskněte `R` pro nástroj [Obdélník](tool-shapes.md) a táhněte na stránce, pak `E` pro Elipsu. Kliknutím na barvu v paletě dole vyplníte výběr, Shift+kliknutím nastavíte tah.
2. **Seskupte, co se pohybuje společně.** Stiskněte `S` pro [Selektor](tool-select.md), vyberte několik objektů, klikněte na ně pravým tlačítkem a zvolte Seskupit.
3. **Postavte kostru.** Stiskněte `J` pro nástroj [Kost](tool-bone.md) a táhněte od jednoho kloubu k dalšímu. Tažení ze špičky kosti vytvoří připojené dítě.
4. **Svažte kresbu.** Selektorem vyberte část, Shift+klikněte na její kost a stiskněte `Ctrl+P`. Viz [Kostry a vazby](guide-skeleton.md).
5. **Animujte.** Na [Časové ose](panel-timeline.md) stiskněte Nová. Přejděte na snímek a nástrojem [Póza](tool-pose.md) (`O`) táhněte kost: se zapnutým Automatickým klíčem tam vznikne klíč. Stiskněte Přehrát a podívejte se.
6. **Nebo pohyb vygenerujte.** Vyberte objekt a použijte Animace ▸ Generovat pohyb… pro [vlnu, vznášení, puls nebo houpání](guide-motion.md), bez počítání klíčů.
7. **Exportujte.** Stiskněte `Ctrl+Shift+X` pro panel [Exportovat](panel-export.md): GIF, snímky nebo list spritů pro Godot či Unity.

Práci uložíte pomocí `Ctrl+S`. Projekty jsou soubory `.chrproj`.

## Dva režimy

- **Režim úprav** slouží ke kreslení a stavbě koster.
- **Režim pózy** (`Ctrl+Tab`) slouží k pózování a animaci. Póza nikdy nemění kresbu: mění jen to, jak se zobrazuje, a Obnovit vazební pózu vše vrátí.

Výběr animace na Časové ose přepne do režimu pózy. Fungují v něm nástroje Póza, Přiblížení, Měření, Deformace sítí a Síť obrysu; ostatní se vracejí do režimu úprav.

## Kam dál

- [Rozhraní](interface.md): části okna.
- [Nabídky](menus.md): co dělá každá položka nabídky.
- [Klávesové zkratky](shortcuts.md): všechny na jedné stránce.
- Hledejte polem vlevo nahoře v tomto okně (`Ctrl+F`).
