# Interfața

## Părțile ferestrei

- **Meniuri**, chiar sus: vezi [Meniuri](menus.md).
- **Bara de comenzi**, sub ele: cele mai obișnuite comenzi ca butoane.
- **Bara de controale a instrumentului**, sub ea: opțiunile instrumentului curent. Se schimbă odată cu instrumentul.
- **Trusă de instrumente**, în stânga: toate [instrumentele](tool-select.md).
- **Pânză**, în mijloc: pagina, pe o tablă de șah care reprezintă transparența.
- **Panouri andocate**, în dreapta, ca file.
- **Paletă**, sub pânză: fă clic pe o culoare pentru umplerea selecției, Shift+clic pentru conturul ei. Mostra tăiată înseamnă niciuna. Cu o oprire de gradient selectată, colorează oprirea.
- **Cronologie**, jos: vezi [Cronologie](panel-timeline.md).
- **Bara de stare**, chiar jos: umplerea și conturul selecției, stratul curent, mesaje, poziția cursorului și un câmp de zoom editabil.

Arată sau ascunde barele din Vizualizare ▸ Arată/Ascunde.

## Deplasarea pe pânză

| Acțiune | Cum |
|---|---|
| Deplasarea vederii | Tragere cu butonul din mijloc, sau Spațiu + tragere |
| Mărire sau micșorare | Rotița mouse-ului, sau `+` și `-` |
| Zoom la selecție, desen, pagină | `3`, `4`, `5` |
| Zoom 1:1, centrarea paginii | `1`, `Ctrl+4` |

## Bara de spațiu și săgețile

**Spațiu** redă sau pune pauză animației. Ține-l apăsat și trage pe pânză pentru a deplasa vederea: eliberarea după tragere nu redă nimic.

**Stânga** și **Dreapta** merg la cadrul-cheie anterior și următor, iar **Ctrl+Stânga** și **Ctrl+Dreapta** la cadrul anterior și următor. Dar ceea ce lucrezi are prioritate:

- Cu [Selectorul](tool-select.md) și obiecte selectate, săgețile simple le mută. Deselectează cu `Esc` pentru a folosi săgețile pe cronologie.
- Cu un [instrument de plasă](tool-mesh.md) și puncte selectate, săgețile simple le deplasează.
- Când scrii un [text](tool-text.md), mută cursorul, iar Spațiu scrie un spațiu.
- Într-un câmp numeric sau de text, editează câmpul; apasă Enter sau fă clic pe pânză pentru a termina.
- În timpul unei trageri, sau cât timp `G`, `R`, `S` sau `E` acționează asupra unui os, nu fac nimic, ca să nu se schimbe cadrul la mijloc.

## Modificatori la tragere

- **Shift** păstrează proporțiile (forme, mânere de scară) sau fixează unghiurile la 15° (rotație, poligoane, penița).
- **Ctrl** desenează formele din centru și limitează mișcarea la o axă.

## Meniul clicului dreapta

Fă clic dreapta pe un obiect: se selectează, dacă nu face deja parte din selecție, iar un meniu oferă Decupează, Copiază, Lipește, Lipește pe loc, Duplică, Șterge, Grupează, Degrupează, ordinea în stivă, Oglindește, Rotește, Exportă…, Cale și Decupare și mască, plus legarea când documentul are un schelet. Fă clic dreapta pe pânza goală pentru meniul selecției, sau Lipește și Selectează tot când nu e nimic selectat.

Funcționează cu majoritatea instrumentelor, dar nu când scrii un text sau desenezi cu penița. Instrumentul Zoom micșorează în schimb, iar instrumentele Os și Poză arată meniul osului apăsat.

## Panouri

Închide un panou din × de pe fila lui, sau din bara de titlu când e singur sau plutitor, și deschide-l din nou din meniul lui. Trage separatorul dintre panouri pentru a le redimensiona, și pentru a face cronologia mai înaltă sau mai joasă. Trage o filă pentru a muta un panou altundeva. Aplicația reține ce panouri sunt deschise și mărimile lor.

## Fixare

Activeaz-o și dezactiveaz-o cu butonul magnet din dreapta barei de controale a instrumentului, sau cu `%`. Săgeata de lângă buton, și Vizualizare ▸ Fixare, aleg la ce se fixează: Grilă, Noduri, Marginile obiectelor, Casete de încadrare și Pagină.

Mutarea, scalarea, desenarea formelor, clicurile cu penița și tragerea nodurilor sau mânerelor se fixează. Punctele au prioritate față de margini, un marcaj portocaliu arată ținta, iar grila contează doar cât timp se vede. Distanța se setează în [Preferințe](panel-preferences.md).

## Anulare

Aproape orice poate fi anulat cu `Ctrl+Z` și refăcut cu `Ctrl+Shift+Z` sau `Ctrl+Y`. O tragere întreagă este un pas, la fel și mai multe apăsări succesive ale săgeților.
