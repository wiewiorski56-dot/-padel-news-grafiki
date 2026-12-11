# Montaż rolek z głosem Michała – procedura i kontrola jakości (ustalone 1.12.2026)

Michał nagrywa głos (DJI, pliki .mov) według scenariusza, z powtórkami. Obraz z kamery nie jest używany.

1. Transkrypcja słowo po słowie (faster-whisper small, model z npm `@skillninja/shortmovie-telop-model-p0..p3`, sklejony `model.bin`, sha256 w paczce).
2. Wybór najlepszego, pełnego podejścia każdego zdania → `reels.json` (s/e = czasy słów ze źródła, `txt` = napis, `card` = karta).
3. Cięcie TYLKO w trwałej ciszy (≥150 ms < −40 dBFS), nigdy w słowo sąsiedniego podejścia; ciągłą mowę dzieloną na karty tnij w środku pauzy.
4. Obróbka głosu: highpass 80 Hz, afftdn, −2 dB @300 Hz, +3 dB @3,5 kHz, deesser, kompresor 3:1, loudnorm −14 LUFS.
5. Kontrola (obowiązkowa przed publikacją):
   - test przecieku na źródle: żadne słowo spoza wybranego podejścia nie może wpaść w wycinek; brak cięć w mowie (build.py → „PRZECIEKI: brak”),
   - zakaz nakładania wycinków (build.py przerywa),
   - qa.py: transkrypcja gotowej rolki słowo po słowie vs to, co padło w wybranych podejściach (powtórzenia pod rząd, wtrącenia, braki) + każde łączenie ±1,5 s osobno,
   - głośność −16,5…−12,5 LUFS, długość 15–90 s.
   Znane fałszywe alarmy qa.py: przekręcone nazwiska i słowa-wypełniacze na brzegach okien – rozstrzyga test przecieku na źródle.
6. Publikacja dopiero po czystym raporcie. Instagram: create_video_post (rolka). TikTok Michała: tylko te rolki, jako prywatne.

## Wnioski z 1.12 (ciekawostki 1–10)
- Czasy słów z whispera są niedokładne (±0,4 s) – granice cięć wyznaczaj z ENERGII dźwięku (obszary mowy rozdzielone ≥150 ms ciszy), whisper tylko do wyboru zdań.
- Whisper potrafi pominąć całe fragmenty (np. 26 s) albo „skleić” powtórkę w jedno zdanie – przy luce w transkrypcji przepisz okno ponownie z `condition_on_previous_text=False`.
- Ukryte wtrącenia (np. „czy inaczej zrobimy?”, powtórzone „Galán poszedł grać…”) wyłapuje: (1) test nierozpoznanej mowy w build.py, (2) przepisanie KAŻDEGO wycinka gotowej rolki osobno i przeczytanie go.
- Obcięte końcówki („touru”, „84%”, „obstawiasz”) – sprawdzaj profil głośności po końcu zdania i ustaw koniec cięcia w pierwszej trwałej ciszy.
- Obowiązkowo na końcu: przeczytaj transkrypcję każdego wycinka gotowej rolki i porównaj z napisem.

## Synchronizacja napisów (zasada Michała z 2.12 – BARDZO WAŻNE)
- Napis na ekranie MUSI odpowiadać temu, co w tej chwili słychać. Nigdy nie rozkładaj napisów równo w czasie zdania.
- build.py: po złożeniu głosu robi transkrypcję słowo po słowie GOTOWEGO nagrania i przypina każdy fragment napisu do czasu pierwszego słowa (captions.json).
- sync_qa.py (obowiązkowy przed publikacją): dla każdego napisu sprawdza słowa słyszane w czasie, gdy jest na ekranie; <50% zgodności = błąd. Fałszywe alarmy tylko przy przekręconych przez ASR nazwiskach – wtedy sprawdź ręcznie okno.
- Napis ma brzmieć jak to, co mówi Michał (np. „od '02 do '14”, a nie poprawiona wersja).
- (2.12) Dopasowanie napisów: Needleman-Wunsch z podobieństwem słów (align_nw w build.py); napis pojawia się 0,15 s przed pierwszym słowem.
- sync_qa.py sprawdza też moment: pierwsze słowo napisu musi paść w oknie [−0,25 s, +0,7 s] od pojawienia się napisu.
- textdiff.py: treść napisu vs to, co słychać (każdy wycinek) – napis poprawiamy pod faktyczną wypowiedź Michała (np. „A jaki jest smaczek?”, „pretendentek”, „W marcu '24”). Różnice wynikające tylko z przekręconych przez ASR nazwisk ignorujemy.

## Hasła Michała w nagraniach (ustalone 2.12)
- „Wytnij” / „Usuń” → usuń zdanie wypowiedziane tuż przed hasłem (od ostatniej pauzy ≥ ~0,8 s) i samo hasło; Michał po haśle powtarza całe zdanie od początku.
- „Dobre” / „Dobra, dalej” / „Kolejny” (albo brak hasła) → zostaw to, co powiedział; samo hasło wytnij.
- „Od nowa” → odrzuć wszystko od początku pliku (lub od ostatniego „Rolka N”) do tego miejsca.
- „Rolka 1/2/…” na początku → numer scenariusza (kilka rolek w jednym pliku).
- Po montażu: żadne hasło ani wycięte zdanie nie może zostać w rolce (sprawdź transkrypcją).
- Od 2.12 Michał nagrywa też obraz (siebie, pionowo 9:16) – montaż tnie obraz i dźwięk razem, napisy zsynchronizowane z mową na dole, belka w stylu konta, wstawki graficzne w kluczowych momentach.

## Kontrola gotowego pliku przed KAŻDĄ publikacją (Michał 3.12 – obowiązkowe)
„Napisy muszą być kompatybilne z tekstem, bez dodatkowych słów i bez powtórzeń.”
- `python3 narzedzia/rolki/sprawdz.py rolki/<plik>.mp4` – transkrypcja głosu gotowej rolki słowo po słowie + odczyt napisów z ekranu (OCR co 0,1 s) → raport: napis | co słychać | zgodność, powtórzenia słów/fraz w mowie, słowa bez napisu.
  Model whispera: `npm pack @skillninja/shortmovie-telop-model-p0..p3`, sklejone `model.bin.part0..3` → `/home/claude/dl/wsm/model/model.bin` (+ pliki json z p0), sha256 z `model.sha256`. `pip install --break-system-packages faster-whisper`.
- Każdą flagę „!!” rozstrzygnij: klatka z napisem (ffmpeg -ss T, crop pasa 1230–1560) + ponowna transkrypcja samego okna (kilka ustawień). Fałszywe alarmy: przekręcone przez ASR nazwiska, błędy OCR na tle kamery (rolki z twarzą – limonkowy napis OCR czyta słabo, wtedy patrz na klatki).
- Błąd = brakujące lub dodatkowe słowo w napisie względem głosu, powtórzone słowo/fraza w głosie, napis o innej treści niż mowa, hasło montażowe w nagraniu. Rolki z błędem NIE publikujemy – poprawiamy (napis nakładką na pas napisów albo przebudowa) i sprawdzamy jeszcze raz.
- W kolejce `posty/rolki_kolejka.json` pole `"sprawdzona": "RRRR-MM-DD"` = plik przeszedł tę kontrolę. Po każdej zmianie pliku MP4 kontrola od nowa.
- 3.12: rolka3 – Michał mówi „To jest czas na zmianę?”, a napis był „CZAS NA ZMIANĘ?” → poprawione nakładką (24,0–25,0 s).
- 3.12 – przegląd całej kolejki (4–9.12), poprawione: ciek6 („I to właśnie Superpibes” – brakowało „I”), ciek10 („wymyślili” zamiast „wymyślono”), ciek8 („nie są to z kosmosu”, „w finałach” zamiast „w Finals”), ciek1 (usunięte dodatkowe „jeszcze” z napisu), ciek2 (wycięty zdublowany fragment „po… rok później” po łączeniu ujęć w 29,5 s + napis „w roku 2022”).
- Narzędzia: `popraw_napis.py <rolka> <sekunda> "<napis>"` – podmiana jednego napisu nakładką (typ z kartami); `napisy_twarz.py` – arkusz kolejnych napisów z rolek z twarzą do obejrzenia.
- Uwaga: ASR (whisper small) myli się zwłaszcza na początku okna (dopisuje „I”) – każdą wątpliwość sprawdzaj kilkoma oknami z różnym przesunięciem i profilem energii (10 ms); poprawiaj tylko to, co wychodzi konsekwentnie.

## Tło ze zdjęć w rolkach z kartami (Michał zlecił 4.12)
- Rolki z kartami na granatowym tle (`ciek*`, `rolka*`) dostają ruchome tło ze zdjęć: `python3 narzedzia/rolki/tlo.py rolki/<plik>.mp4 rolki/v2/<plik>.mp4 zdj1.jpg[:ostre] zdj2.jpg …`.
  Granat (#091D39) wycinany kluczem koloru, pod spód zdjęcia z powolnym zoomem, granatowym przyciemnieniem i przejściem przy każdej zmianie karty; podpis „FOT. PREMIER PADEL”; dźwięk kopiowany 1:1.
- Zdjęcia `ogolne_*` zawsze rozmyte (bez `:ostre`). `:ostre` tylko dla zdjęcia zawodnika z pola `kto`, o którym jest dana karta – sprawdź klatki, czy ostre zdjęcie nie stoi pod kartą o kimś innym (np. Coello pod kartą „Tapia i Díaz”).
- Kontrola po zmianie tła: `python3 narzedzia/rolki/porownaj_ocr.py rolki/<plik>.mp4 rolki/v2/<plik>.mp4` – OCR napisów i kart co 0,5 s w obu wersjach (tylko jasny tekst) musi być zgodny (≥ 85% podobieństwa każdego odczytu); plus obejrzenie klatek. Dźwięk się nie zmienia, więc sprawdz.py daje ten sam wynik co dla oryginału.
- W kolejce: `"plik": "v2/<plik>.mp4"`, `"plik_stary"` = oryginał (do ewentualnego powrotu).

## Rolki z twarzą na tle zdjęć (Michał zlecił 4.12)
- `python3 narzedzia/rolki/twarz_zdjecia.py rolki/twarz_X.mp4 rolki/zdj/twarz_X.mp4 rolki/zdj/plan_X.json` – głos bez zmian, zamiast obrazu z kamery zdjęcia (plan: od której sekundy które zdjęcie, `poz` = środek kadru, `ciemnosc`). Z oryginału przenoszone są belka, pola napisów i karty (ciemne piksele -> czysty granat), pasek postępu, @padel_newspl i „FOT. PREMIER PADEL” rysowane od nowa.
- Kontrola: dźwięk identyczny (cmp ścieżki audio) + maska tekstu napisów/kart/belki zgodna z oryginałem w każdej klatce co 0,1 s; porownaj_ocr.py się tu nie nadaje (czyta tło zdjęć).
- 4.12: D, F, I przerobione; ciek10 („padel z Meksyku”) usunięta całkowicie na prośbę Michała.

## Słowa-komendy Michała w nagraniach (Michał wyjaśnił 4.12)
- ZOSTAW (dobre ujęcie, nie wchodzi do rolki): „Dobre”, „Dobra”, „OK”, „Tak”, „Idziemy dalej”, „Kolejny”, „Zostaw”, „Git”.
- WYTNIJ (złe ujęcie / koniec): „Wytnij”, „Usuń”, „Stop”, „Jeszcze raz”, „Wyjdź”, „No i tyle” (= zakończenie, cięcie).
- Same komendy nigdy nie trafiają do rolki.
- Każde NOWE słowo, które może być komendą (a nie ma go na liście) – zawsze zapytaj Michała przed montażem, nie zgaduj.

## Muzyka (Michał zlecił 5.12)
- Każda rolka, która idzie na profil, MUSI mieć podkład muzyczny pod głosem (sam głos to za mało). Rolki z twarzą: `finish.py` (music_vol 0.16). Gotowe MP4 bez muzyki: `python3 /home/claude/rolki/add_music.py wej.mp4 wyj.mp4` (bed.wav z duckingiem pod głos).

## Obraz z kamery Michała – bez zmian (Michał 10.12)
- NIE zmieniamy kolorów ani jakości nagrań Michała: bez filtra `grade` (krzywe, kontrast, nasycenie, balans) w face_reels.json, bez przybliżeń (`"zoom": [1.0, 1.0]`).
- Kodowanie wysokiej jakości: części crf 12, pliki pośrednie i końcowe crf 15 (face.py, finish.py, twarz_zdjecia.py, obserwuj.py). Źródło to ~10 Mb/s – rolka nie może wyglądać gorzej niż oryginał.

## Podsumowania dnia z twarzą Michała (Michał 11.12)
- Twarz tylko na początku (hak) – resztę zasłaniają zdjęcia zawodników, o których mowa. Końcowe „obserwuj” Michała wycinamy, zamiast niego animowana plansza: narzedzia/rolki/outro.py (zamiast obserwuj.py).
- Napisy dosłownie tak, jak Michał mówi (poprawiamy tylko nazwiska i literówki), inaczej rozjeżdżają się z mową.
- Więcej plansz z faktami (wyniki, bilanse, rekordy, tytuły, statystyki), każda ze sprawdzonym źródłem.
