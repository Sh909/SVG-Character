# Výměna spritů a lip-sync

## Klíče viditelnosti

Vyberte objekty ve [Vrstvy a objekty](panel-layers.md) a stiskněte **Zobrazit** nebo **Skrýt** na Časové ose pro jejich přepnutí od aktuálního snímku. Před prvním klíčem viditelnosti se objekt zobrazuje, jak ho ukládá kresba.

## Skupiny přepínače

Snazší způsob výměny spritů, například tvarů úst, otevřených a zavřených rukou nebo očí.

1. Vložte varianty části do skupiny.
2. Použijte Objekt ▸ Skupina přepínače, nebo na ni klikněte pravým tlačítkem v panelu Vrstvy. Pak zobrazuje jen jedno dítě; ostatní jsou v panelu šedé.
3. Zobrazené dítě zvolíte pravým tlačítkem ▸ Zobrazit v přepínači v panelu Vrstvy, nebo pomocí Objekt ▸ Další dítě přepínače (`Alt+.`) a Předchozí dítě přepínače (`Alt+,`), na skupině nebo jednom z jejích dětí.

V režimu pózy s animací každá změna vloží klíč na aktuální snímek, v řadě „⇄“ Časové osy; najeďte na klíč a uvidíte dítě, které ukazuje. Jinak změní dítě, které skupina ukazuje ve výchozím stavu. Kosti, ořezy a export fungují jako u každé skupiny.

## Lip-sync

Animace ▸ Importovat lip-sync…:

1. Vyberte skupinu přepínače úst.
2. Otevřete soubor Papagayo `.pgo` nebo soubor Rhubarb Lip Sync (`.tsv`, `.xml`, `.json`). Rhubarb ho vytvoří automaticky z `.wav`.
3. Tabulka ukazuje každý foném s odpovídajícími ústy, vyplněná podle názvu, bez ohledu na velikost písmen; `rest`, `X` a `closed` se počítají jako stejný tvar. Změňte kterýkoli, nebo zvolte „ponechat předchozí ústa“.

Klíče začínají na zvoleném snímku, ve výchozím stavu aktuálním, a nahrazují klíče skupiny v tomto úseku. Animace se v případě potřeby prodlouží. Zvuk se nepřehrává.
