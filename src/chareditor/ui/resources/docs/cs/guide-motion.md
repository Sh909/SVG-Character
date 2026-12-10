# Generování pohybu

Animace ▸ Generovat pohyb… vloží klíče pohybu na vybrané objekty nebo vybranou kost, takže žádný bod není třeba počítat ručně. Nejprve zvolte animaci na [Časové ose](panel-timeline.md). Je to jeden krok zpět.

Objekt bez sítě dostane síť s 16 body na obrysu. Chcete-li body ovládat, vytvořte nejprve [síť](tool-mesh.md).

## Pohyby

| Pohyb | Co dělá | Na kosti |
|---|---|---|
| Vlna | Hřebeny procházejí objektem, jako na vlajce. | Není k dispozici |
| Vznášení | Vše se pohybuje společně. | Posouvá kost |
| Puls | Roste a zmenšuje se od středu, jako při dýchání. | Mění měřítko kosti |
| Houpání | Jedna strana zůstává v klidu a druhá se houpe, ohýbá se jako tráva. | Otáčí kost |

## Volby

- **Množství:** jak daleko, v jednotkách stránky. Na kosti je Houpání ve stupních a Puls v procentech.
- **Cykly:** kolikrát se opakuje ve vybraných snímcích.
- **Vlny:** kolik vln se vejde do šířky objektu.
- **Směr:** kam se pohybuje na stránce; 0 je vpravo a 90 dolů. Klidná strana je o čtvrt otáčky po směru hodin od něj: při pohybu dolů je to levá, doprava spodní, doleva horní a nahoru pravá.
- **Jedna strana zůstává v klidu:** vlna narůstá od této strany, jako vlajka na stožáru.
- **První snímek, Poslední snímek:** úsek k vyplnění. Existující klíče se nahradí.
- **Klíč každých:** jak často vložit klíč. Méně klíčů se snáze upravuje a snímky mezi nimi se interpolují.
- **Přidat k existujícím klíčům:** přidá ho navrch, takže se něco může vznášet a vlnit zároveň.

## Smyčky

Každý pohyb se vrací tam, kde začal. Přes celou smyčkovou animaci zapne **Zavřít** na Časové ose, takže se opakuje bez skoku, jakkoli daleko jsou klíče.
