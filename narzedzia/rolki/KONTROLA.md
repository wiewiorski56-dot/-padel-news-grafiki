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
