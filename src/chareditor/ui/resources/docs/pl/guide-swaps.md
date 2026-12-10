# Zamiana sprite'ów i lip-sync

## Klucze widoczności

Zaznacz obiekty w [Warstwy i obiekty](panel-layers.md) i naciśnij **Pokaż** lub **Ukryj** na Osi czasu, aby je przełączyć od bieżącej klatki. Przed pierwszym kluczem widoczności obiekt wygląda tak, jak zapisano w rysunku.

## Grupy przełączane

Łatwiejszy sposób zamiany sprite'ów, jak kształty ust, otwarte i zamknięte dłonie lub oczy.

1. Umieść warianty części w grupie.
2. Użyj Obiekt ▸ Grupa przełączana albo kliknij ją prawym przyciskiem w panelu Warstwy. Pokazuje wtedy tylko jedno dziecko; pozostałe są szare w panelu.
3. Wybierz pokazywane dziecko prawym przyciskiem ▸ Pokaż w przełączniku w panelu Warstwy albo za pomocą Obiekt ▸ Następne dziecko przełącznika (`Alt+.`) i Poprzednie dziecko przełącznika (`Alt+,`), na grupie lub jednym z jej dzieci.

W trybie pozy z animacją każda zmiana wstawia klucz w bieżącej klatce, w rzędzie „⇄” Osi czasu; najedź na klucz, aby zobaczyć pokazywane dziecko. W przeciwnym razie zmienia dziecko pokazywane domyślnie przez grupę. Kości, przycięcia i eksport działają jak w każdej grupie.

## Lip-sync

Animacja ▸ Importuj lip-sync…:

1. Zaznacz grupę przełączaną ust.
2. Otwórz plik Papagayo `.pgo` lub plik Rhubarb Lip Sync (`.tsv`, `.xml`, `.json`). Rhubarb tworzy go automatycznie z `.wav`.
3. Tabela pokazuje każdy fonem z odpowiadającymi ustami, wypełniona według nazwy, bez rozróżniania wielkości liter; `rest`, `X` i `closed` liczą się jako ten sam kształt. Zmień dowolne lub wybierz „zachowaj poprzednie usta”.

Klucze zaczynają się od wybranej klatki, domyślnie bieżącej, i zastępują klucze grupy na tym odcinku. Animacja wydłuża się w razie potrzeby. Dźwięk nie jest odtwarzany.
