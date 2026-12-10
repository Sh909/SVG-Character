# Kost

Zkratka: `J`.

Staví kostry. Viz [Kostry a vazby](guide-skeleton.md), jak fungují s kresbou.

## Myší

- **Táhněte** a vytvořte kost. Ze špičky kosti vznikne připojené dítě; jinde dítě vybrané kosti nebo, bez vybrané kosti, první kost nové kostry.
- **Táhněte kost** pro její posun a **Alt+tažení špičky** pro změnu směru a délky. Shift přichytává na 15° a kosti se přichytávají k pivotům.
- Kost, která nezačíná na špičce rodiče, ukazuje čárkovanou čáru k této špičce, jako v Blenderu, abyste viděli, na čem visí.

## Klávesy

S vybranou kostí:

| Klávesa | Co dělá |
|---|---|
| `G` | Posouvá kost ukazatelem. Se zapnutým přichytáváním se její hlava přilepí k ocasu jiné kosti a kliknutí tam z ní udělá připojené dítě té kosti. |
| `R` | Zeptá se, zda otáčet kolem hlavy nebo ocasu, a pak ji otáčí ukazatelem. Shift přichytává na 15°. |
| `S` | Mění její délku. |
| `E` | Vytáhne novou kost z její špičky. |
| `Shift+D` | Duplikuje ji s dětmi. |
| `Alt+F` | Namíří ji opačným směrem. |
| `Delete` | Odstraní ji s dětmi. |

Zatímco běží `G`, `R`, `S` nebo `E`, zadejte hodnotu (vzdálenost, stupně, faktor nebo délku) a stiskem `X` nebo `Y` zamkněte osu; `Backspace` opravuje. Kliknutí nebo `Enter` potvrdí; `Esc` nebo pravé tlačítko zruší. Každé je jeden krok zpět.

## Nabídka pravého tlačítka

Klikněte pravým tlačítkem na kost:

- **Odebrat rodiče:** stane se kořenovou kostí a zůstane, kde je.
- **Připojit k rodiči:** posune hlavu na ocas rodiče.
- **Nastavit rodiče:** libovolná kost kostry, která není jejím dítětem; zůstane, kde je.
- **Posunout (G), Otočit (R), Délka (S), Vytáhnout (E), Duplikovat (Shift+D)**.
- **Rozdělit:** řetěz na téže čáře. Svázaná kresba a klíče zůstanou s prvním kusem.
- **Změnit směr (Alt+F)**.
- **Symetrizovat (.L / .R):** zrcadlí kost s názvem `.L` nebo `.R` a její děti podle první kořenové kosti. Po úpravě jedné strany spusťte znovu.
- **Přejmenovat…** a **Smazat kost**.
