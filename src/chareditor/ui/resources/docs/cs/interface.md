# Rozhraní

## Části okna

- **Nabídky**, úplně nahoře: viz [Nabídky](menus.md).
- **Panel příkazů**, pod nimi: nejběžnější příkazy jako tlačítka.
- **Panel ovládání nástroje**, pod ním: volby aktuálního nástroje. Mění se s nástrojem.
- **Panel nástrojů**, vlevo: všechny [nástroje](tool-select.md).
- **Plátno**, uprostřed: stránka na šachovnici, která znázorňuje průhlednost.
- **Ukotvené panely**, vpravo, jako karty.
- **Paleta**, pod plátnem: kliknutím na barvu nastavíte výplň výběru, Shift+kliknutím tah. Přeškrtnutý vzorek znamená žádná. S vybranou zarážkou přechodu obarví zarážku.
- **Časová osa**, dole: viz [Časová osa](panel-timeline.md).
- **Stavový řádek**, úplně dole: výplň a tah výběru, aktuální vrstva, zprávy, poloha kurzoru a upravitelné pole přiblížení.

Panely zobrazíte nebo skryjete v Zobrazení ▸ Zobrazit/Skrýt.

## Pohyb po plátně

| Akce | Jak |
|---|---|
| Posun pohledu | Tažení prostředním tlačítkem, nebo Mezerník + tažení |
| Přiblížení a oddálení | Kolečko myši, nebo `+` a `-` |
| Přiblížení na výběr, kresbu, stránku | `3`, `4`, `5` |
| Přiblížení 1:1, vystředění stránky | `1`, `Ctrl+4` |

## Mezerník a šipky

**Mezerník** přehraje nebo pozastaví animaci. Podržte ho a táhněte po plátně pro posun pohledu: uvolnění po tažení nic nepřehraje.

**Vlevo** a **Vpravo** přejdou na předchozí a další klíčový snímek, **Ctrl+Vlevo** a **Ctrl+Vpravo** na předchozí a další snímek. To, na čem pracujete, má ale přednost:

- Se [Selektorem](tool-select.md) a vybranými objekty je samotné šipky posouvají. Zrušte výběr klávesou `Esc`, abyste šipky použili na časové ose.
- S [nástrojem sítě](tool-mesh.md) a vybranými body je samotné šipky posouvají.
- Při psaní [textu](tool-text.md) posouvají kurzor a Mezerník píše mezeru.
- V číselném nebo textovém poli upravují toto pole; dokončíte klávesou Enter nebo kliknutím na plátno.
- Během tažení, nebo když `G`, `R`, `S` či `E` působí na kost, nedělají nic, aby se snímek nezměnil uprostřed.

## Modifikátory při tažení

- **Shift** zachovává proporce (tvary, úchyty měřítka) nebo přichytává úhly na 15° (otočení, mnohoúhelníky, pero).
- **Ctrl** kreslí tvary od středu a omezuje pohyb na jednu osu.

## Nabídka pravého tlačítka

Klikněte pravým tlačítkem na objekt: vybere se, pokud už není součástí výběru, a nabídka nabízí Vyjmout, Kopírovat, Vložit, Vložit na místo, Duplikovat, Smazat, Seskupit, Zrušit seskupení, pořadí v zásobníku, Převrátit, Otočit, Exportovat…, Cesta a Ořez a maska, plus vazby, když má dokument kostru. Pravým tlačítkem na prázdné plátno otevřete nabídku výběru, nebo Vložit a Vybrat vše, když není nic vybráno.

Funguje s většinou nástrojů, ale ne při psaní textu ani kreslení perem. Nástroj Přiblížení místo toho oddálí a nástroje Kost a Póza ukážou nabídku kliknuté kosti.

## Panely

Panel zavřete křížkem × na jeho kartě, nebo z jeho titulního pruhu, když je sám či plovoucí, a znovu ho otevřete z jeho nabídky. Tažením oddělovače mezi panely měníte jejich velikost, také výšku časové osy. Tažením karty přesunete panel jinam. Aplikace si pamatuje, které panely jsou otevřené, a jejich velikosti.

## Přichytávání

Zapínáte a vypínáte ho tlačítkem magnetu vpravo na panelu ovládání nástroje, nebo pomocí `%`. Šipka vedle tlačítka a Zobrazení ▸ Přichytávání volí, k čemu se přichytává: Mřížka, Uzly, Okraje objektů, Ohraničující rámečky a Stránka.

Přichytává se posun, změna měřítka, kreslení tvarů, kliknutí perem a tažení uzlů nebo úchytů. Body mají přednost před okraji, oranžová značka ukazuje cíl a mřížka se počítá, jen když je zobrazena. Vzdálenost se nastavuje v [Předvolbách](panel-preferences.md).

## Zpět

Téměř vše lze vrátit pomocí `Ctrl+Z` a zopakovat pomocí `Ctrl+Shift+Z` nebo `Ctrl+Y`. Celé tažení je jeden krok, stejně jako několik stisků šipek za sebou.
