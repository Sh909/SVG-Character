# Časová osa

Otevřete ji pomocí `Ctrl+Alt+T`. Je dole v okně; tažením horního okraje měníte její výšku. Viz [Animace](guide-animation.md), jak fungují klíče.

## První řada: animace

- Seznam volí animaci, což přepne do režimu pózy. **(žádná: volná póza)** se vrátí k volné póze každé kostry.
- **Nová, Duplikovat, Přejmenovat, Smazat**.
- **fps:** snímky za sekundu.
- **snímků:** jak je dlouhá.
- **Smyčka:** na konci začne znovu.
- **Zavřít:** poslední klíče každé stopy pokračují k prvním, takže smyčka nepotřebuje klíč k návratu a křivka plynule prochází spojem.

## Druhá řada: přehrávání a klíče

- Tlačítka prvního, předchozího, dalšího a posledního snímku, **Přehrát** (`Space`) a **Snímek**. `Ctrl+Left` a `Ctrl+Right` procházejí snímky, `Left` a `Right` klíčové snímky.
- **Zobrazit kosti:** skryje kosti na plátně, aby byla postava, nebo cokoli animovaného, vidět bez nich (`Ctrl+Shift+H`).
- **Automatický klíč:** pózování kosti vloží klíč na aktuální snímek. Vypnutý: změny čekají do **Klíč (K)** a přechod na jiný snímek je zahodí.
- **Zobrazit, Skrýt:** vloží vybraným objektům klíč viditelnosti nebo skrytí od tohoto snímku.
- **+ Klíčový snímek:** označí tento snímek jako klíčový.
- **Zámek ◀, Zámek ▶:** klíč mezi dvěma klíčovými snímky nejprve vloží klíč stopy na předchozí nebo další klíčový snímek s tím, co tam ukazovala, takže se pózy klíčových snímků nezmění.

## Řady

Každá animovaná kost nebo vlastnost má řadu. Řada „⇄“ je skupina přepínače, „◐“ animovaná vlastnost a „▦“ síť.

- **Kliknutím na snímek** na něj přejdete a tažením procházíte.
- **Tažením klíče** ho posunete. `Delete` odebere vybraný klíč.
- **Klíče ukazují, jak pokračují:** kosočtverce jsou lineární, zaoblené čtverce hladké (s tečkou: TCB), kruhy plynulé a čtverce krokové.
- **Pravým tlačítkem na klíč** zvolíte interpolaci, s Nastavení TCB… pro napětí, spojitost a sklon, nebo Smazat klíč.

## Pravítko

Klíčové snímky jsou trojúhelníky na pravítku, s čárkovanou čarou přes řady.

- **Dvojklikem na jeden** ho přejmenujete.
- **Tažením jednoho** změníte časování: viz [Animace](guide-animation.md).
- **Pravým tlačítkem na pravítko** přidáte jeden, a pravým tlačítkem na jeden získáte Přejmenovat…, Aktivní, Duplikovat do snímku…, Smazat klíčový snímek a Smazat klíčový snímek a jeho klíče.
