# Мощность опыта [О] 1 (настоящие веб-серверы), до объявления протокола

Правило: N = smallest of 16, 20, 24, 32 with W1 power >= 0.90 (h = 0.85, alpha 0.05/3), W3 MDE <= 25 p.p. for each kind, W5 power (group (a), true difference -10 p.p., alpha 0.05/2) >= 0.80; else 32.

**N = 32** прогонов на ветви AP и B (выбрано правилом); AE и NG по 12; `d2xdev` 24.

| N | W1: порог k, мощность | W3: MDE, п. п. (slowloris / slowbody / slowread) | W5 (а): мощность при −10 п. п. (без поправки на три толпы) | W5 при разности источника | W4: мощность при 0, граница 5 / 10 п. п. | условия |
|---|---|---|---|---|---|---|
| 16 | 13, 0.790 | 25.0 / 24.9 / 21.4 | 0.54 (0.22) | 0.96 (0.58) | 0.16 / 0.36 | нет |
| 20 | 16, 0.830 | 22.4 / 22.2 / 19.1 | 0.63 (0.26) | 0.99 (0.68) | 0.18 / 0.42 | w3 |
| 24 | 18, 0.943 | 20.4 / 20.3 / 17.5 | 0.71 (0.31) | 1.00 (0.76) | 0.20 / 0.48 | w1, w3 |
| 32 | 23, 0.984 | 17.7 / 17.6 / 15.1 | 0.83 (0.39) | 1.00 (0.86) | 0.23 / 0.58 | w1, w3, w5 |

При N = 32:
- W2 (печатается): n2 slow_http (main): доля 99.9 %, SE 0.0 п. п., мощность 1.000; n2 slow_post (second): доля 100.0 %, SE 0.0 п. п., мощность 1.000; n8 slow_read (second): доля 98.2 %, SE 0.1 п. п., мощность 1.000.
- W3: SE по источникам, п. п.: sht_slowloris ← slow_http: main S1 6.0, third F2 5.8, second (p03) 4.5; sht_slowbody ← slow_post: second U1 5.9, third F2 5.9; sht_slowread ← slow_read: second U1 3.6, third F2 5.1.
- W4: SE по источникам, п. п.: main S1 2.9, third F2 3.0, fourth (p03) 5.4; мощность при истинной разности 0: граница −5 п. п. 0.23 (при наименьшей SE источников 0.54), граница −10 п. п. 0.58 (0.97).
- W5 (а): SE правила 5.9, модели 0.7, разности 5.9 при одной толпе на прогон и 3.4 при трёх; разность в источнике -18.2 п. п. Группа (б) без данных.

Валидация `d2xdev` (seed): 2304, 2307, 2308, 2309, 2316, 2320, 2323, 2324.

Входы (sha256):
- `/home/bshyryn/DT-CATGARD/results/article_d2/series/summary.json` 25946321f38bec2c57ad0e59a2ed63bceb8aaa897d8044399af5558c252582a6
- `/home/bshyryn/DT-CATGARD/results/article_d2/unseen/summary.json` dbfad1c5926f56270437d41e335d44c4f2789713ad4978e4aa5c313eb9a69d92
- `/home/bshyryn/DT-CATGARD/results/article_d2/flash/summary.json` bd91ce3eaba52ce45c641e5d7f3834a734a3a444fa5c5aab1b5fb5fb05441fc1
- `/home/bshyryn/DT-CATGARD-d2/results/article_d2/posthoc/p01b/summary.json` accd8afa4b7011dcfd9a70aad3991e00db5e657ae2229e5b2d2a6ac5a07bc278
- `/home/bshyryn/DT-CATGARD-d2/results/article_d2/posthoc/p03/summary.json` a4035603635340dc3f8649315d39f88ab57c1dae7cc340734522d644dfa1a7d3
- `/home/bshyryn/DT-CATGARD-d2/results/article_d2/posthoc/p13/summary.json` 0754a9e4ab8c9acf1acdae2eab02cbf6bfe963300a6e60e6239720c6b1ea7dd2

Посчитано 2026-11-14 10:45:23 +0500.
