# Známá omezení

## Sítě

- Ořezy a masky se neohýbají.
- Šířka tahu zůstává stálá.
- Použít odmítne ohnutý přechod.
- Obrátit, Zjednodušit a Rozdělit síť zahodí: nejprve ji použijte.
- Nástroj Uzel upravuje uzly v klidu.
- Body sítě zatím nemohou sledovat kosti.

## Kosti

- S hladkou vazbou ohyby přes asi 120° tvar přiškrtí.
- Přechody, ořezy a masky se s hladkými kostmi neohýbají a šířka tahu zůstává stálá.
- Nejsou ruční váhy ani zatím inverzní kinematika.
- Ořez skupiny nesleduje svázané dítě, které se od skupiny vzdaluje.
- Otáčení kostí s nerovnoměrně změněným měřítkem rodičů je může zkosit.

## Animace

- Není onion skin ani Bézierovy úchyty pro plynulost.
- Klíče se upravují po jednom.
- Přechody se neanimují.
- Krytí skupiny násobí každý prvek, takže se překrývající kusy při prolínání navzájem prosvítají.
- Panel Vrstvy zešedí děti přepínače podle uloženého dítěte, ne animovaného.
- Zvuk lip-sync se nepřehrává.

## Soubory

- Import SVG přeskakuje plynulý text, obrázky, filtry, vzorky, značky a čárkování a oznámí to.
- GIF nemá měkkou průhlednost.
- Export pro Unity vytváří rozřezané sprity, ale zatím žádný AnimationClip.

## Úpravy

- Nejsou úchyty zkosení; použijte [Transformovat](panel-transform.md).
- Spojit funguje jen na dvou koncových uzlech téže cesty.
- Barva tahu se v panelu upravuje jako jednolitá barva.
- Vložit posune kopii místo vložení u kurzoru.
