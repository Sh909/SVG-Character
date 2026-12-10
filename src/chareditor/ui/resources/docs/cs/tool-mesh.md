# Deformace sítí a Síť obrysu

Oba ohýbají objekt nebo skupinu body, které táhnete. Kresba jimi plynule protéká a tah sleduje okraj se svou obvyklou šířkou. Přechody se ohýbají s tvarem, i přes všechny objekty skupiny.

Nakreslená grafika zůstává beze změny až do Použít, takže deformaci lze vždy změnit nebo odebrat. Objekt má jednu síť, jednoho druhu: Odeberte ji, abyste použili druhý nástroj.

Kam změna sítě směřuje, záleží na režimu:

- **V režimu pózy s animací** posun vloží klíč sítě na aktuální snímek, takže se animuje.
- **Jinak** deformace trvá.

Kus se sítí lze také svázat s kostí: síť ho tvaruje a kost ho nese. Pro pohyb bez počítání bodů viz [Generování pohybu](guide-motion.md).

## Deformace sítí

Zkratka: `Shift+M`.

Mřížka přes objekt, pro široké deformace jako vlajka nebo zmáčknutí.

Klikněte na objekt nebo skupinu, položte přes ně mřížku a táhněte její body.

Ovládání nástroje:

- **Řádky** a **Sloupce:** velikost mřížky. Při změně se deformace zachová tak blízko, jak nová mřížka dovolí.
- **Resetovat:** vrátí všechny body do klidu.
- **Použít:** vloží deformaci do kresby, jejíž tvary se stanou cestami. Síť a její klíče zmizí.
- **Odebrat:** sejme síť; kresba se vrátí k původní podobě.

## Síť obrysu

Zkratka: `Shift+K`.

Body, které umístíte sami, aby sledovaly obrys postavy.

Klikněte na objekt nebo skupinu a pak klikáním umísťujte body. Blízko obrysu se k němu přichytí a náhled ukazuje kam; uvnitř objektu zůstanou, kde kliknete. Tvar prochází přesně každým bodem a přidání bodu tvar nemění, v žádném snímku.

Ovládání nástroje:

- **Body** a **Auto:** umístí tolik bodů podél obrysu, nejprve rohy, místo stávajících. Na skupině jdou kolem spojeného obrysu jejích tvarů.
- **Resetovat, Použít** a **Odebrat,** jako výše.

## Klávesy, v obou

| Klávesa | Co dělá |
|---|---|
| Shift+kliknutí, nebo tažení kolem | Vybere více bodů. |
| `Ctrl+A` | Vybere všechny body. |
| Šipky | Posouvají vybrané body. Bez výběru přecházejí `Left` a `Right` na klíčové snímky. |
| `Ctrl+Left`, `Ctrl+Right` | Procházejí snímky. |
| `Delete` | Deformace sítí je vrátí do klidu; Síť obrysu je odebere. |
| `Esc` | Zruší výběr bodů, pak objektu. |

## Co vědět

- **Použít odmítne ohnutý přechod,** protože cesta ho nemůže obsahovat. Ponechte síť: vykresluje se a exportuje, jak vypadá.
- **Ořezy a masky se neohýbají.**
- **Obrátit, Zjednodušit a Rozdělit síť zahodí,** takže ji nejprve použijte.
- V SVG se ohnutý přechod zapisuje jako tenké jednobarevné pruhy. Viz [Soubory SVG](guide-svg.md).
