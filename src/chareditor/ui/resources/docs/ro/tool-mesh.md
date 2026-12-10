# Deformare cu plasă și Plasă de contur

Ambele îndoaie un obiect sau un grup cu puncte pe care le tragi. Desenul curge lin prin ele, iar conturul urmează marginea cu lățimea lui obișnuită. Gradienții se îndoaie cu forma, și peste toate obiectele unui grup.

Desenul rămâne neschimbat până la Aplică, deci o deformare poate fi mereu schimbată sau eliminată. Un obiect are o plasă, de un tip: Elimin-o pentru a folosi celălalt instrument.

Unde ajunge o schimbare de plasă depinde de mod:

- **În modul poză cu o animație,** o mutare pune cheie pe plasă în cadrul curent, deci se animă.
- **Altfel,** deformarea rămâne.

O piesă cu plasă poate fi legată și de un os: plasa îi dă forma și osul o poartă. Pentru a o mișca fără a calcula puncte, vezi [Generarea mișcării](guide-motion.md).

## Deformare cu plasă

Comandă rapidă: `Shift+M`.

O grilă peste obiect, pentru deformări largi cum ar fi un steag sau o turtire.

Fă clic pe un obiect sau grup pentru a-i pune o grilă, și trage-i punctele.

Controalele instrumentului:

- **Rânduri** și **Coloane:** mărimea grilei. Schimbarea lor păstrează deformarea cât de aproape permite noua grilă.
- **Resetează:** readuce fiecare punct în repaus.
- **Aplică:** încorporează deformarea în desen, ale cărui forme devin căi. Plasa și cheile ei dispar.
- **Elimină:** scoate plasa; desenul revine la cum a fost desenat.

## Plasă de contur

Comandă rapidă: `Shift+K`.

Puncte pe care le plasezi, pentru a urma conturul unei figuri.

Fă clic pe un obiect sau grup, apoi fă clic pentru a plasa puncte. Lângă contur se fixează pe el, iar o previzualizare arată unde; în interiorul obiectului rămân unde faci clic. Forma trece exact prin fiecare punct, iar adăugarea unui punct nu schimbă forma, în niciun cadru.

Controalele instrumentului:

- **Puncte** și **Auto:** pune atâtea puncte de-a lungul conturului, întâi colțurile, în locul celor existente. Pe un grup merg în jurul conturului unit al formelor lui.
- **Resetează, Aplică** și **Elimină,** ca mai sus.

## Taste, la ambele

| Tastă | Ce face |
|---|---|
| Shift+clic, sau tragere în jur | Selectează mai multe puncte. |
| `Ctrl+A` | Selectează toate punctele. |
| Săgeți | Deplasează punctele selectate. Fără selecție, `Left` și `Right` merg la cadrele-cheie. |
| `Ctrl+Left`, `Ctrl+Right` | Parcurg cadrele. |
| `Delete` | Deformare cu plasă le readuce în repaus; Plasă de contur le elimină. |
| `Esc` | Deselectează punctele, apoi obiectul. |

## De știut

- **Aplică refuză un gradient îndoit,** pentru că o cale nu îl poate conține. Păstrează plasa: se redă și se exportă cum se vede.
- **Decupările și măștile nu se îndoaie.**
- **Inversează, Simplifică și Separă renunță la plasă,** așa că aplic-o mai întâi.
- În SVG, un gradient îndoit se scrie ca benzi subțiri uniforme. Vezi [Fișiere SVG](guide-svg.md).
