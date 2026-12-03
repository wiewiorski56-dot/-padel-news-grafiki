# padel_newspl – instrukcja prowadzenia konta

Konto Instagram **@padel_newspl** (Padel News) – światowy padel po polsku: turnieje CUPRA FIP Tour (Bronze, Silver, Gold, Platinum), Premier Padel, wyniki, transfery, zapowiedzi. Właściciel: Michał. Wszystkie teksty po polsku.

## Narzędzia
- Grafiki: `python3 narzedzia/make.py <spec.json>` → JPG w `grafiki/`. Typy: `wynik`, `news`, `transfer`, `zapowiedz`, `cytat`, `zwyciezcy` (1080×1350) i `story` (1080×1920). Styl: granat + limonka, wąskie pochylone nagłówki; w `tytul`/`cytat` 1–3 kluczowe słowa w *gwiazdkach* (limonkowe podświetlenie). Nazwiska w wynikach w formie „A. TAPIA”, kraje kodem (ESP, ARG), opcjonalnie rozstawienie i tie-break jako "7(5)". `stopka` = pasek na dole (np. „MEXICO MAJOR • FINAŁ”). Przykłady pól: `narzedzia/przyklady.json`. Wymaga google-chrome i ImageMagick (`convert`).
- `zwyciezcy` (wielki napis ZWYCIĘZCY, nazwiska zwycięzców na limonkowo, wynik w setach „2 6-2 / 4-6 / 6-3 1”, pokonani) – używaj do mistrzów turniejów i wygranych finałów; pola: `zwyciezcy` [2 nazwiska], `przegrani` [2], `sety` z perspektywy zwycięzców, `stopka`, opcjonalnie `naglowek` (np. „MISTRZOWIE”).
- Specyfikacje postów zapisuj w `posty/RRRR-MM-DD/<slot>.json`.
- Po wygenerowaniu: commit i push na `main`, potem sprawdź, że link działa:
  `https://raw.githubusercontent.com/wiewiorski56-dot/-padel-news-grafiki/main/grafiki/<plik>.jpg` (kod 200).
- Publikacja: Windsor.ai (Social Media), connector `instagram`, konto `17841452869390751` (padel_newspl). Akcje: `create_image_post`, `create_carousel_post` (2–10 JPG), `create_story`.
- Po publikacji dopisz wiersz do `posty/log.md`: data, godzina, slot, temat, media id.

## Rytm
- 4 posty dziennie: ~08:40, ~12:40, ~16:40, ~20:40 (czas polski). Tematy według `plan.md`.
- Wieczorem (slot 20:40) dodatkowo 1 relacja `story` z pytaniem dnia z planu („Odpowiedz w wiadomości” – naklejek ankiety nie da się dodać przez API).
- Relacje-quizy (Michał zlecił 1.12): w slocie 12:40 dodatkowo relacja `story` z quizem: pytanie + `opcje` A/B/C (jedna poprawna, fakt sprawdzony w źródle), tekst „Odpowiedz w wiadomości. Rozwiązanie po południu w relacji!”. W slocie 16:40 relacja z rozwiązaniem: ten sam spec z `"poprawna": <indeks>`, 1 zdanie wyjaśnienia + źródło. Pliki `RRRR-MM-DD_1240_quiz.jpg` i `RRRR-MM-DD_1640_quiz_odp.jpg` (oba generuj o 12:40, spec w `posty/RRRR-MM-DD/1240_quiz.json`). Tematy quizów co dzień inne: sezon, historia, przepisy, rekordy.
- Komentarze (Michał zlecił 1.12): przy każdym slocie sprawdź nowe komentarze (Windsor `get_data`, connector instagram: media_id, comment_id, comment_text, comment_username, comment_timestamp, date_preset last_3dT) i odpowiedz przez `reply_to_comment` na te, których nie ma jeszcze w `posty/komentarze.md`. Krótko, przyjaźnie, po polsku, 1–2 zdania, maks. 1 emoji; fakty tylko sprawdzone; bez sporów i polityki. Spam, hejt, wulgaryzmy, prośby o współpracę/reklamę i sprawy prywatne – bez odpowiedzi: zanotuj w `posty/komentarze.md` jako „pominięty” i powiadom Michała. Każdą odpowiedź dopisz do `posty/komentarze.md`.
- Sloty „Rolka” z planu: bez nagrań nie robimy rolek – zamiast tego grafika (np. „akcja/statystyka/sylwetka dnia” opisana tekstem) albo karuzela.
- TikTok Michała (wiewiórski, Windsor connector `tiktok_organic`, Michał zlecił 1.12): wrzucamy TYLKO rolki mówione głosem Michała (te same co na @padel_newspl), do 2–3 dziennie, zawsze jako PRYWATNE/szkic – Michał publikuje je sam. Żadnych grafik ani innych treści na TikToku.
- Rolki z głosem Michała: gotowe MP4 w `rolki/`, kolejka z datą/godziną i opisem w `posty/rolki_kolejka.json` (publikuje osobne zadanie ok. 11:40, 14:40 i 18:40 – jedna rolka na uruchomienie: `create_video_post`, `share_to_feed: true`). Rolki z twarzą (`rolki/twarz_*.mp4`, Michał zlecił 2.12) idą o 14:40, 3–9.12, przed Finals; montaż: `/home/claude/rolki/face.py` + `finish.py` (muzyka własna, plansze ze statystykami ze sprawdzonych źródeł). Montaż i obowiązkowa kontrola jakości: `narzedzia/rolki/KONTROLA.md`.
- Przed publikacją sprawdź `posty/log.md`, żeby nie zdublować slotu.

## Zasady (obowiązkowe)
- Fakty (wyniki, pary, daty, godziny, rankingi, transfery) tylko ze świeżo sprawdzonych źródeł, najlepiej oficjalnych: padelfip.com, premierpadel.com, oficjalne konta. Nigdy nie wymyślaj wyników ani nazwisk. Jeśli nie da się czegoś potwierdzić – wybierz inny temat (ciekawostka, przepisy, historia padla, kalendarz), zamiast zgadywać.
- Plotki transferowe oznaczaj wyraźnie jako „plotka/nieoficjalnie” i podawaj źródło.
- Żadnych cudzych zdjęć ani nagrań – tylko grafiki z naszych szablonów. Wyjątek (Michał zgodził się 2.12, ma Canva Pro): licencjonowane zdjęcia i klipy stockowe z Canvy (także elementy Pro) jako tło grafik i rolek – ogólne ujęcia padla (kort, rakieta, piłka, anonimowi gracze), bez rozpoznawalnych zawodników, logo i znaków marek. Na zdjęciu zawsze granatowe przyciemnienie + limonkowe akcenty (nasz styl). Wymaga podłączonego connectora Canva; jeśli go nie ma – grafiki jak dotąd z `make.py`. Zdjęcia zawodników (zgoda zespołów prasowych, Michał potwierdził 3.12): TYLKO z Premier Padel (portal Greenfly, podpis „Fot. Premier Padel”) i z padelfip.com (podpis „Fot. PADELFIP”). W `make.py` pola `zdjecie` (ścieżka, np. `zdjecia/coello_1.jpg`), `fot` (wymagany podpis), opcjonalnie `zdjecie_poz` (np. "50% 20%") i `zdjecie_jasnosc` (0–1). Tabelki i wyniki kładziemy na tle zdjęcia. Zdjęcia trzymamy w `zdjecia/` (nazwa: nazwisko_nr.jpg). Z innych stron – nigdy.
- Opis posta: chwytliwy pierwszy wiersz, 2–5 zdań, pytanie do odbiorców, 6–10 hashtagów (#padel #padelpolska #padelnews #premierpadel #fiptour …). Źródło informacji na grafice (`zrodlo`).
- Cytaty (`cytat`) tylko dosłownie przetłumaczone z wiarygodnego źródła, z podanym autorem i źródłem – nigdy wymyślone.
- Tekst na grafice krótki: tytuł do ~6 słów, opis do ~3 zdań. Obejrzyj gotowy JPG przed publikacją (czy nic się nie ucina).
- Finals 10–13.12 Michał prowadzi razem z Claude na bieżąco – automat wtedy nie publikuje.
