# Animace

Animace patří dokumentu, takže jedna animace může hýbat několika kostrami, například postavou a její zbraní. Vytvářejte je na [Časové ose](panel-timeline.md).

## Klíče

Se zapnutým **Automatickým klíčem**, což je výchozí, pózování kosti vloží klíč na aktuální snímek. Vypnutý: změny čekají do Vložit klíč (`K`), který vloží klíč na vybranou kost a změněné; přechod na jiný snímek zahodí, co klíč nedostalo.

Mezi klíči se póza interpoluje. Před prvním klíčem a po posledním platí nejbližší. Pro smyčku, která nepotřebuje klíč k návratu, zapněte **Zavřít** na Časové ose.

## Interpolace

Pravým tlačítkem na klíč zvolíte, jak pokračuje k dalšímu:

- **Hladký (omezený):** výchozí. Hladká křivka přes klíče, která je nikdy nepřekročí, takže neodskakuje.
- **Hladký (TCB):** hladká křivka tvarovaná napětím, spojitostí a sklonem klíče, od -1 do 1, v Nastavení TCB…. Se vším na 0 může mírně překročit vrchol.
- **Lineární, Plynulý náběh a doběh** nebo **Krok (podržet)**.

## Co lze animovat

- **Kosti,** nástrojem Póza.
- **Sítě,** [nástroji sítě](tool-mesh.md): posun vloží klíč na aktuální snímek.
- **Krytí a jednolité barvy,** pro záblesky zásahu, prolínání a změny barev: v režimu pózy s animací změna krytí, jednolité výplně nebo jednolitého tahu vybraných objektů vloží klíč na aktuální snímek, místo změny kresby. Platí to pro panel, paletu i kapátko. Krytí skupiny násobí krytí všeho v ní. Přechody a „žádná barva“ se neanimují: tyto změny dál upravují kresbu, stejně jako šířka tahu.
- **Viditelnost a výměna spritů:** viz [Výměna spritů a lip-sync](guide-swaps.md).

Aby se pohyb spočítal za vás, viz [Generování pohybu](guide-motion.md).

## Klíčové snímky

Pojmenované značky hlavních póz animace, například kontakt a průchod, jako v Synfigu. Zobrazují se jako trojúhelníky na pravítku. Jeden přidáte pomocí **+ Klíčový snímek** nebo pravým tlačítkem na pravítku. Klíčový snímek sám klíče nepřidává. `Left` a `Right` mezi nimi přeskakují.

- **Tažením klíčového snímku změníte časování:** klíče v jeho snímku se pohybují s ním, klíče mezi ním a sousedními klíčovými snímky se v čase roztáhnou nebo stlačí, od snímku 0, když před ním žádný není, a za posledním klíčovým snímkem se posouvají s ním. Klíče stlačené na jeden snímek ponechají jeden. Neaktivní klíčové snímky, šedé, se pohybují samy.
- **Duplikovat do snímku…** vloží klíč každé stopy na jiný snímek s tím, co klíčový snímek ukazuje.
- **Zámek ◀ a Zámek ▶,** ve výchozím stavu zapnuté a zapamatované: klíč mezi dvěma klíčovými snímky nejprve vloží klíč stopy na předchozí nebo další klíčový snímek s tím, co tam ukazovala, takže se pózy klíčových snímků nezmění.

## Přehrávání

Použijte tlačítko Přehrát nebo `Space`. `Ctrl+Left` a `Ctrl+Right` procházejí snímky.
