# [П] 19. Части серий по условиям записи, post hoc

Источник: d2rfresh, d2ffresh.

## Наименьшая различимая разность (двусторонний 5 %, мощность 80 %), разброс по валидационным прогонам

| Серия | Модель | Мера | валидационных прогонов | SD между прогонами, п. п. | НРР, п. п. |
|---|---|---|---|---|---|
| random (67 против 29) | dtcatgard_Sr | fpr fpr1 normal_all | 14 | 0.57 | 0.36 |
| random (67 против 29) | dtcatgard_Sr | fpr fpr1 normal_outside_flash | 14 | 0.38 | 0.24 |
| random (67 против 29) | dtcatgard_Sr | fpr fpr0.1 normal_all | 14 | 0.04 | 0.02 |
| random (67 против 29) | dtcatgard_Sr | fpr fpr0.1 normal_outside_flash | 14 | 0.03 | 0.02 |
| random (67 против 29) | dtcatgard_Sr | flash fpr1 all | 6 | 3.71 | 2.31 |
| random (67 против 29) | dtcatgard_Sr | kind fpr1 slow_http | 8 | 0.05 | 0.03 |
| random (67 против 29) | dtcatgard_Sr | kind fpr1 slow_post | 0 | — | — |
| random (67 против 29) | dtcatgard_Sr | kind fpr1 slow_read | 0 | — | — |
| random (67 против 29) | dtcatgard_Sr | kind fpr1 http_flood | 7 | 1.74 | 1.08 |
| random (67 против 29) | dtcatgard_Sr | kind fpr1 mimic_flood | 0 | — | — |
| random (67 против 29) | dtcatgard_Sr | flash matched all | 6 | 8.45 | 5.26 |
| random (67 против 29) | dtcatgard_Sr | kind matched slow_http | 8 | 0.02 | 0.02 |
| random (67 против 29) | dtcatgard_Sr | kind matched slow_post | 0 | — | — |
| random (67 против 29) | dtcatgard_Sr | kind matched slow_read | 0 | — | — |
| random (67 против 29) | dtcatgard_Sr | kind matched http_flood | 7 | 0.35 | 0.22 |
| random (67 против 29) | dtcatgard_Sr | kind matched mimic_flood | 0 | — | — |
| random (67 против 29) | dtcatgard_noSr | fpr fpr1 normal_all | 14 | 0.62 | 0.39 |
| random (67 против 29) | dtcatgard_noSr | fpr fpr1 normal_outside_flash | 14 | 0.23 | 0.15 |
| random (67 против 29) | dtcatgard_noSr | fpr fpr0.1 normal_all | 14 | 0.03 | 0.02 |
| random (67 против 29) | dtcatgard_noSr | fpr fpr0.1 normal_outside_flash | 14 | 0.03 | 0.02 |
| random (67 против 29) | dtcatgard_noSr | flash fpr1 all | 6 | 4.24 | 2.64 |
| random (67 против 29) | dtcatgard_noSr | kind fpr1 slow_http | 8 | 29.63 | 18.45 |
| random (67 против 29) | dtcatgard_noSr | kind fpr1 slow_post | 0 | — | — |
| random (67 против 29) | dtcatgard_noSr | kind fpr1 slow_read | 0 | — | — |
| random (67 против 29) | dtcatgard_noSr | kind fpr1 http_flood | 7 | 29.68 | 18.48 |
| random (67 против 29) | dtcatgard_noSr | kind fpr1 mimic_flood | 0 | — | — |
| random (67 против 29) | dtcatgard_noSr | flash matched all | 6 | 8.90 | 5.54 |
| random (67 против 29) | dtcatgard_noSr | kind matched slow_http | 8 | 32.01 | 19.93 |
| random (67 против 29) | dtcatgard_noSr | kind matched slow_post | 0 | — | — |
| random (67 против 29) | dtcatgard_noSr | kind matched slow_read | 0 | — | — |
| random (67 против 29) | dtcatgard_noSr | kind matched http_flood | 7 | 26.62 | 16.58 |
| random (67 против 29) | dtcatgard_noSr | kind matched mimic_flood | 0 | — | — |
| random (67 против 29) | ens_Sr | fpr fpr1 normal_all | 14 | 0.87 | 0.54 |
| random (67 против 29) | ens_Sr | fpr fpr1 normal_outside_flash | 14 | 0.14 | 0.09 |
| random (67 против 29) | ens_Sr | fpr fpr0.1 normal_all | 14 | 0.05 | 0.03 |
| random (67 против 29) | ens_Sr | fpr fpr0.1 normal_outside_flash | 14 | 0.05 | 0.03 |
| random (67 против 29) | ens_Sr | flash fpr1 all | 6 | 6.61 | 4.11 |
| random (67 против 29) | ens_Sr | kind fpr1 slow_http | 8 | 0.06 | 0.04 |
| random (67 против 29) | ens_Sr | kind fpr1 slow_post | 0 | — | — |
| random (67 против 29) | ens_Sr | kind fpr1 slow_read | 0 | — | — |
| random (67 против 29) | ens_Sr | kind fpr1 http_flood | 7 | 0.06 | 0.04 |
| random (67 против 29) | ens_Sr | kind fpr1 mimic_flood | 0 | — | — |
| random (67 против 29) | ens_Sr | flash matched all | 6 | 12.69 | 7.90 |
| random (67 против 29) | ens_Sr | kind matched slow_http | 8 | 0.04 | 0.02 |
| random (67 против 29) | ens_Sr | kind matched slow_post | 0 | — | — |
| random (67 против 29) | ens_Sr | kind matched slow_read | 0 | — | — |
| random (67 против 29) | ens_Sr | kind matched http_flood | 7 | 0.06 | 0.04 |
| random (67 против 29) | ens_Sr | kind matched mimic_flood | 0 | — | — |
| random (67 против 29) | ens_noSr | fpr fpr1 normal_all | 14 | 0.75 | 0.47 |
| random (67 против 29) | ens_noSr | fpr fpr1 normal_outside_flash | 14 | 0.27 | 0.17 |
| random (67 против 29) | ens_noSr | fpr fpr0.1 normal_all | 14 | 0.05 | 0.03 |
| random (67 против 29) | ens_noSr | fpr fpr0.1 normal_outside_flash | 14 | 0.05 | 0.03 |
| random (67 против 29) | ens_noSr | flash fpr1 all | 6 | 5.26 | 3.28 |
| random (67 против 29) | ens_noSr | kind fpr1 slow_http | 8 | 34.85 | 21.70 |
| random (67 против 29) | ens_noSr | kind fpr1 slow_post | 0 | — | — |
| random (67 против 29) | ens_noSr | kind fpr1 slow_read | 0 | — | — |
| random (67 против 29) | ens_noSr | kind fpr1 http_flood | 7 | 30.23 | 18.83 |
| random (67 против 29) | ens_noSr | kind fpr1 mimic_flood | 0 | — | — |
| random (67 против 29) | ens_noSr | flash matched all | 6 | 11.39 | 7.09 |
| random (67 против 29) | ens_noSr | kind matched slow_http | 8 | 37.50 | 23.35 |
| random (67 против 29) | ens_noSr | kind matched slow_post | 0 | — | — |
| random (67 против 29) | ens_noSr | kind matched slow_read | 0 | — | — |
| random (67 против 29) | ens_noSr | kind matched http_flood | 7 | 25.10 | 15.63 |
| random (67 против 29) | ens_noSr | kind matched mimic_flood | 0 | — | — |
| flash (7 против 17) | dtcatgard_Sf | fpr fpr1 normal_all | 11 | 0.29 | 0.37 |
| flash (7 против 17) | dtcatgard_Sf | fpr fpr1 normal_outside_flash | 11 | 0.28 | 0.35 |
| flash (7 против 17) | dtcatgard_Sf | fpr fpr0.1 normal_all | 11 | 0.04 | 0.05 |
| flash (7 против 17) | dtcatgard_Sf | fpr fpr0.1 normal_outside_flash | 11 | 0.04 | 0.05 |
| flash (7 против 17) | dtcatgard_Sf | flash fpr1 all | 3 | 0.04 | 0.05 |
| flash (7 против 17) | dtcatgard_Sf | kind fpr1 slow_http | 8 | 0.16 | 0.20 |
| flash (7 против 17) | dtcatgard_Sf | kind fpr1 http_flood | 6 | 0.02 | 0.02 |
| flash (7 против 17) | dtcatgard_Sf | kind fpr1 slow_post | 0 | — | — |
| flash (7 против 17) | dtcatgard_Sf | kind fpr1 slow_read | 0 | — | — |
| flash (7 против 17) | dtcatgard_noSf | fpr fpr1 normal_all | 11 | 0.44 | 0.56 |
| flash (7 против 17) | dtcatgard_noSf | fpr fpr1 normal_outside_flash | 11 | 0.43 | 0.54 |
| flash (7 против 17) | dtcatgard_noSf | fpr fpr0.1 normal_all | 11 | 0.06 | 0.07 |
| flash (7 против 17) | dtcatgard_noSf | fpr fpr0.1 normal_outside_flash | 11 | 0.06 | 0.07 |
| flash (7 против 17) | dtcatgard_noSf | flash fpr1 all | 3 | 0.01 | 0.02 |
| flash (7 против 17) | dtcatgard_noSf | kind fpr1 slow_http | 8 | 26.84 | 33.77 |
| flash (7 против 17) | dtcatgard_noSf | kind fpr1 http_flood | 6 | 1.30 | 1.63 |
| flash (7 против 17) | dtcatgard_noSf | kind fpr1 slow_post | 0 | — | — |
| flash (7 против 17) | dtcatgard_noSf | kind fpr1 slow_read | 0 | — | — |


---
Код: d2posthoc1 (4271682107f4); режим main; 2026-11-13 17:36:23 +0500; входов со сверкой sha256: 548 (список — `summary_mdd.json`, `meta.inputs`).
