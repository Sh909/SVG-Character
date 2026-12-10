# Kostry a vazby

Dokument může mít několik nezávislých koster. V **režimu úprav** kreslíte a stavíte je [nástrojem Kost](tool-bone.md); v **režimu pózy** (`Ctrl+Tab`) je pózujete [nástrojem Póza](tool-pose.md). Póza nikdy nemění kresbu a Kostra ▸ Obnovit vazební pózu vše vrátí.

## Pevná vazba

Pro části, které se neohýbají, například předloktí.

Selektorem vyberte objekty nebo skupiny, Shift+klikněte na kost a stiskněte `Ctrl+P` (Kostra ▸ Svázat s kostí), nebo použijte panel [Kosti](panel-bones.md). Odpojit od kosti je uvolní.

Nejprve přesuňte střed otáčení na kloub: viz [Selektor](tool-select.md).

## Hladká vazba

Pro jeden souvislý tvar, například celou ruku nebo ocas.

Vyberte tvar a stiskněte `Ctrl+Alt+P` (Kostra ▸ Svázat hladce s kostrou). Ohýbají ho všechny kosti kostry vybrané kosti, nebo té jediné. Váhy jsou automatické, podle vzdálenosti od kostí v klidu, takže úprava kresby je nikdy nezkazí a nejsou potřeba další uzly.

## Co vědět

- Pózy a klíče se ukládají vzhledem ke klidové póze, takže posun nebo namíření kosti v režimu úprav po animaci se přenese na každý klíč.
- Zrušení skupiny svázané s kostí místo toho sváže každé její dítě.
- Export SVG zapisuje, co vidíte, v póze v režimu pózy. Samotná kostra se ukládá v projektu `.chrproj`.
- Projekty uložené staršími verzemi se při otevření převedou a vypadají stejně. Po novém uložení se v těchto starších verzích už neotevřou.
