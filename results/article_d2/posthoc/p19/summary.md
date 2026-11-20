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

## `random`: первая часть 67 прогонов, вторая 29

| Модель | Мера | Агрегация | первая | вторая | вторая минус первая |
|---|---|---|---|---|---|
| dtcatgard_Sr | FPR fpr1, normal_all | pooled | 0.92 [0.73; 1.15] | 1.50 [0.92; 2.19] | 0.58 [-0.05; 1.28] |
| dtcatgard_Sr | FPR fpr1, normal_all | per_run | 0.92 [0.73; 1.15] | 1.50 [0.93; 2.19] | 0.58 [-0.05; 1.28] |
| dtcatgard_Sr | FPR fpr1, normal_outside_flash | pooled | 0.55 [0.48; 0.62] | 0.63 [0.50; 0.82] | 0.08 [-0.06; 0.27] |
| dtcatgard_Sr | FPR fpr1, normal_outside_flash | per_run | 0.55 [0.48; 0.63] | 0.63 [0.51; 0.81] | 0.08 [-0.05; 0.28] |
| dtcatgard_Sr | FPR fpr0.1, normal_all | pooled | 0.07 [0.03; 0.12] | 0.17 [0.05; 0.32] | 0.10 [-0.02; 0.26] |
| dtcatgard_Sr | FPR fpr0.1, normal_all | per_run | 0.07 [0.03; 0.12] | 0.17 [0.05; 0.32] | 0.10 [-0.02; 0.26] |
| dtcatgard_Sr | FPR fpr0.1, normal_outside_flash | pooled | 0.02 [0.01; 0.04] | 0.03 [0.01; 0.04] | 0.00 [-0.01; 0.01] |
| dtcatgard_Sr | FPR fpr0.1, normal_outside_flash | per_run | 0.02 [0.01; 0.04] | 0.03 [0.01; 0.04] | 0.00 [-0.01; 0.01] |
| dtcatgard_Sr | толпы flash_crowd, fpr1 | per_run | 2.00 [1.14; 3.16] | 4.22 [0.94; 10.36] | 2.22 [-1.42; 8.64] |
| dtcatgard_Sr | толпы flash_crowd, fpr1 | pooled | 2.00 [1.11; 3.17] | 4.22 [0.94; 10.29] | 2.22 [-1.45; 8.39] |
| dtcatgard_Sr | толпы flash_half, fpr1 | per_run | 4.00 [1.86; 6.87] | 8.49 [2.82; 15.83] | 4.49 [-1.67; 12.06] |
| dtcatgard_Sr | толпы flash_half, fpr1 | pooled | 4.01 [1.85; 6.89] | 8.50 [2.81; 15.72] | 4.49 [-1.61; 11.88] |
| dtcatgard_Sr | толпы flash_sessions, fpr1 | per_run | 0.79 [0.32; 1.55] | 1.37 [0.19; 4.22] | 0.58 [-1.05; 3.38] |
| dtcatgard_Sr | толпы flash_sessions, fpr1 | pooled | 0.79 [0.32; 1.55] | 1.37 [0.20; 4.17] | 0.58 [-1.04; 3.43] |
| dtcatgard_Sr | толпы all, fpr1 | per_run | 2.26 [1.42; 3.32] | 4.70 [2.13; 7.82] | 2.43 [-0.28; 5.68] |
| dtcatgard_Sr | толпы all, fpr1 | pooled | 2.26 [1.43; 3.32] | 4.70 [2.19; 7.79] | 2.43 [-0.29; 5.61] |
| dtcatgard_Sr | толпы flash_crowd, matched | per_run | 9.04 [5.62; 12.91] | 11.02 [5.30; 18.99] | 1.97 [-4.96; 10.44] |
| dtcatgard_Sr | толпы flash_crowd, matched | pooled | 9.04 [5.58; 12.82] | 11.01 [5.26; 19.16] | 1.97 [-4.76; 10.24] |
| dtcatgard_Sr | толпы flash_half, matched | per_run | 13.55 [8.78; 18.80] | 18.31 [9.71; 28.33] | 4.75 [-4.18; 14.43] |
| dtcatgard_Sr | толпы flash_half, matched | pooled | 13.55 [8.86; 18.81] | 18.31 [9.87; 28.62] | 4.76 [-3.91; 14.34] |
| dtcatgard_Sr | толпы flash_sessions, matched | per_run | 5.84 [3.08; 9.42] | 5.51 [1.99; 10.93] | -0.33 [-4.71; 5.09] |
| dtcatgard_Sr | толпы flash_sessions, matched | pooled | 5.84 [3.10; 9.52] | 5.51 [1.99; 10.79] | -0.33 [-4.66; 5.03] |
| dtcatgard_Sr | толпы all, matched | per_run | 9.48 [6.80; 12.34] | 11.61 [7.50; 16.13] | 2.13 [-2.15; 6.63] |
| dtcatgard_Sr | толпы all, matched | pooled | 9.48 [6.84; 12.24] | 11.61 [7.46; 16.20] | 2.13 [-2.22; 6.71] |
| dtcatgard_Sr | slow_http, fpr1 | по прогонам | 99.94 [99.89; 99.97] | 99.91 [99.85; 99.96] | -0.03 [-0.10; 0.03] |
| dtcatgard_Sr | slow_post, fpr1 | по прогонам | 99.96 [99.94; 99.97] | 99.96 [99.95; 99.98] | 0.01 [-0.01; 0.02] |
| dtcatgard_Sr | slow_read, fpr1 | по прогонам | 89.03 [80.26; 95.50] | 89.14 [80.31; 95.83] | 0.11 [-3.11; 3.26] |
| dtcatgard_Sr | http_flood, fpr1 | по прогонам | 97.18 [94.58; 99.14] | 96.69 [92.52; 99.50] | -0.49 [-4.98; 3.42] |
| dtcatgard_Sr | mimic_flood, fpr1 | по прогонам | 42.20 [20.60; 64.89] | 44.24 [22.90; 66.20] | 2.05 [-3.01; 7.51] |
| dtcatgard_Sr | slow_http, matched | по прогонам | 99.98 [99.96; 99.99] | 99.98 [99.96; 100.00] | 0.00 [-0.02; 0.03] |
| dtcatgard_Sr | slow_post, matched | по прогонам | 99.99 [99.98; 99.99] | 99.99 [99.98; 100.00] | 0.00 [-0.01; 0.01] |
| dtcatgard_Sr | slow_read, matched | по прогонам | 95.71 [91.29; 98.82] | 95.61 [90.84; 98.97] | -0.10 [-1.68; 1.35] |
| dtcatgard_Sr | http_flood, matched | по прогонам | 98.48 [96.53; 99.70] | 98.38 [96.09; 99.84] | -0.10 [-2.72; 2.27] |
| dtcatgard_Sr | mimic_flood, matched | по прогонам | 59.40 [36.26; 81.19] | 62.26 [40.92; 82.37] | 2.86 [-3.01; 9.48] |
| dtcatgard_noSr | FPR fpr1, normal_all | pooled | 2.42 [1.89; 3.04] | 2.16 [1.56; 2.84] | -0.26 [-1.09; 0.58] |
| dtcatgard_noSr | FPR fpr1, normal_all | per_run | 2.42 [1.89; 3.04] | 2.16 [1.57; 2.85] | -0.26 [-1.11; 0.58] |
| dtcatgard_noSr | FPR fpr1, normal_outside_flash | pooled | 1.20 [1.03; 1.38] | 1.15 [0.95; 1.35] | -0.06 [-0.30; 0.18] |
| dtcatgard_noSr | FPR fpr1, normal_outside_flash | per_run | 1.20 [1.03; 1.38] | 1.15 [0.95; 1.35] | -0.06 [-0.30; 0.18] |
| dtcatgard_noSr | FPR fpr0.1, normal_all | pooled | 0.38 [0.19; 0.64] | 0.21 [0.08; 0.41] | -0.17 [-0.42; 0.07] |
| dtcatgard_noSr | FPR fpr0.1, normal_all | per_run | 0.38 [0.19; 0.63] | 0.21 [0.08; 0.41] | -0.17 [-0.43; 0.06] |
| dtcatgard_noSr | FPR fpr0.1, normal_outside_flash | pooled | 0.09 [0.05; 0.14] | 0.07 [0.04; 0.12] | -0.01 [-0.05; 0.02] |
| dtcatgard_noSr | FPR fpr0.1, normal_outside_flash | per_run | 0.09 [0.05; 0.14] | 0.07 [0.04; 0.12] | -0.01 [-0.05; 0.02] |
| dtcatgard_noSr | толпы flash_crowd, fpr1 | per_run | 2.43 [0.81; 4.71] | 1.62 [0.26; 4.35] | -0.81 [-3.50; 2.12] |
| dtcatgard_noSr | толпы flash_crowd, fpr1 | pooled | 2.43 [0.82; 4.83] | 1.62 [0.26; 4.38] | -0.81 [-3.54; 2.19] |
| dtcatgard_noSr | толпы flash_half, fpr1 | per_run | 4.68 [2.24; 7.68] | 8.30 [2.06; 16.57] | 3.63 [-3.17; 12.26] |
| dtcatgard_noSr | толпы flash_half, fpr1 | pooled | 4.68 [2.24; 7.83] | 8.30 [1.99; 16.61] | 3.62 [-3.28; 11.99] |
| dtcatgard_noSr | толпы flash_sessions, fpr1 | per_run | 13.53 [8.24; 19.64] | 7.70 [3.72; 12.73] | -5.83 [-13.06; 1.07] |
| dtcatgard_noSr | толпы flash_sessions, fpr1 | pooled | 13.53 [8.20; 19.58] | 7.70 [3.71; 12.75] | -5.83 [-12.86; 1.15] |
| dtcatgard_noSr | толпы all, fpr1 | per_run | 6.88 [4.65; 9.46] | 5.87 [3.30; 9.03] | -1.01 [-4.62; 2.69] |
| dtcatgard_noSr | толпы all, fpr1 | pooled | 6.88 [4.63; 9.38] | 5.87 [3.26; 8.88] | -1.01 [-4.51; 2.62] |
| dtcatgard_noSr | толпы flash_crowd, matched | per_run | 6.14 [3.46; 9.56] | 5.34 [2.26; 9.97] | -0.79 [-5.48; 4.37] |
| dtcatgard_noSr | толпы flash_crowd, matched | pooled | 6.14 [3.48; 9.53] | 5.34 [2.25; 9.93] | -0.79 [-5.30; 4.28] |
| dtcatgard_noSr | толпы flash_half, matched | per_run | 9.69 [6.23; 13.90] | 13.52 [6.13; 22.85] | 3.82 [-4.44; 13.69] |
| dtcatgard_noSr | толпы flash_half, matched | pooled | 9.69 [6.21; 13.83] | 13.51 [6.13; 22.80] | 3.82 [-4.50; 13.78] |
| dtcatgard_noSr | толпы flash_sessions, matched | per_run | 24.20 [17.47; 31.42] | 18.38 [11.63; 26.37] | -5.82 [-15.17; 3.79] |
| dtcatgard_noSr | толпы flash_sessions, matched | pooled | 24.20 [17.57; 31.43] | 18.38 [11.53; 26.29] | -5.82 [-15.17; 3.89] |
| dtcatgard_noSr | толпы all, matched | per_run | 13.34 [10.37; 16.56] | 12.41 [8.64; 16.61] | -0.93 [-5.59; 3.99] |
| dtcatgard_noSr | толпы all, matched | pooled | 13.34 [10.49; 16.55] | 12.41 [8.66; 16.55] | -0.93 [-5.51; 4.04] |
| dtcatgard_noSr | slow_http, fpr1 | по прогонам | 52.37 [43.05; 61.40] | 49.08 [34.75; 63.68] | -3.28 [-20.10; 13.68] |
| dtcatgard_noSr | slow_post, fpr1 | по прогонам | 67.25 [59.05; 75.33] | 74.02 [62.42; 84.87] | 6.77 [-7.30; 20.22] |
| dtcatgard_noSr | slow_read, fpr1 | по прогонам | 24.32 [18.39; 30.68] | 32.51 [21.31; 44.39] | 8.18 [-4.45; 21.44] |
| dtcatgard_noSr | http_flood, fpr1 | по прогонам | 73.90 [65.91; 81.40] | 81.34 [71.99; 89.37] | 7.44 [-3.32; 17.84] |
| dtcatgard_noSr | mimic_flood, fpr1 | по прогонам | 8.85 [5.12; 13.60] | 12.38 [6.19; 20.09] | 3.53 [-2.95; 11.04] |
| dtcatgard_noSr | slow_http, matched | по прогонам | 64.85 [56.12; 73.19] | 61.14 [47.42; 74.22] | -3.70 [-18.87; 11.88] |
| dtcatgard_noSr | slow_post, matched | по прогонам | 77.73 [70.31; 84.49] | 83.44 [73.86; 91.60] | 5.71 [-5.09; 16.43] |
| dtcatgard_noSr | slow_read, matched | по прогонам | 37.81 [30.87; 45.23] | 44.62 [32.36; 57.72] | 6.81 [-6.43; 20.66] |
| dtcatgard_noSr | http_flood, matched | по прогонам | 80.03 [72.92; 86.50] | 87.22 [79.44; 93.50] | 7.19 [-2.27; 16.01] |
| dtcatgard_noSr | mimic_flood, matched | по прогонам | 17.11 [11.51; 24.01] | 24.14 [14.91; 34.63] | 7.03 [-3.34; 17.89] |
| ens_Sr | FPR fpr1, normal_all | pooled | 1.05 [0.79; 1.37] | 1.80 [1.00; 2.70] | 0.75 [-0.11; 1.69] |
| ens_Sr | FPR fpr1, normal_all | per_run | 1.05 [0.80; 1.36] | 1.80 [1.01; 2.74] | 0.75 [-0.10; 1.69] |
| ens_Sr | FPR fpr1, normal_outside_flash | pooled | 0.46 [0.42; 0.51] | 0.47 [0.42; 0.52] | 0.01 [-0.06; 0.07] |
| ens_Sr | FPR fpr1, normal_outside_flash | per_run | 0.46 [0.42; 0.51] | 0.47 [0.42; 0.52] | 0.01 [-0.06; 0.07] |
| ens_Sr | FPR fpr0.1, normal_all | pooled | 0.01 [0.01; 0.02] | 0.01 [0.01; 0.02] | -0.00 [-0.01; 0.01] |
| ens_Sr | FPR fpr0.1, normal_all | per_run | 0.01 [0.01; 0.02] | 0.01 [0.01; 0.02] | -0.00 [-0.01; 0.01] |
| ens_Sr | FPR fpr0.1, normal_outside_flash | pooled | 0.01 [0.00; 0.01] | 0.01 [0.01; 0.02] | 0.00 [-0.00; 0.01] |
| ens_Sr | FPR fpr0.1, normal_outside_flash | per_run | 0.01 [0.00; 0.01] | 0.01 [0.01; 0.02] | 0.00 [-0.00; 0.01] |
| ens_Sr | толпы flash_crowd, fpr1 | per_run | 2.84 [1.43; 4.76] | 5.38 [1.16; 12.72] | 2.55 [-2.41; 10.10] |
| ens_Sr | толпы flash_crowd, fpr1 | pooled | 2.84 [1.45; 4.73] | 5.38 [1.17; 12.81] | 2.55 [-2.48; 10.02] |
| ens_Sr | толпы flash_half, fpr1 | per_run | 5.85 [2.91; 9.51] | 11.94 [3.97; 21.73] | 6.09 [-2.83; 16.28] |
| ens_Sr | толпы flash_half, fpr1 | pooled | 5.85 [2.94; 9.59] | 11.94 [3.97; 21.69] | 6.10 [-2.79; 15.90] |
| ens_Sr | толпы flash_sessions, fpr1 | per_run | 0.98 [0.29; 2.00] | 2.74 [0.21; 7.70] | 1.75 [-1.41; 7.16] |
| ens_Sr | толпы flash_sessions, fpr1 | pooled | 0.98 [0.28; 1.98] | 2.73 [0.22; 7.70] | 1.75 [-1.46; 7.10] |
| ens_Sr | толпы all, fpr1 | per_run | 3.22 [2.02; 4.67] | 6.69 [2.97; 10.90] | 3.46 [-0.56; 7.83] |
| ens_Sr | толпы all, fpr1 | pooled | 3.22 [2.04; 4.66] | 6.69 [3.03; 10.98] | 3.47 [-0.49; 7.86] |
| ens_Sr | толпы flash_crowd, matched | per_run | 10.64 [6.60; 15.28] | 14.71 [7.14; 23.88] | 4.06 [-4.62; 14.05] |
| ens_Sr | толпы flash_crowd, matched | pooled | 10.64 [6.62; 15.23] | 14.70 [7.38; 23.84] | 4.06 [-4.89; 14.19] |
| ens_Sr | толпы flash_half, matched | per_run | 13.91 [9.06; 19.24] | 22.98 [11.64; 36.04] | 9.07 [-3.92; 23.13] |
| ens_Sr | толпы flash_half, matched | pooled | 13.91 [9.15; 19.34] | 22.98 [11.53; 35.85] | 9.07 [-3.54; 22.70] |
| ens_Sr | толпы flash_sessions, matched | per_run | 6.12 [3.06; 9.74] | 4.51 [1.21; 10.84] | -1.61 [-7.31; 6.24] |
| ens_Sr | толпы flash_sessions, matched | pooled | 6.12 [3.11; 9.70] | 4.51 [1.20; 10.87] | -1.61 [-7.45; 6.24] |
| ens_Sr | толпы all, matched | per_run | 10.22 [7.58; 13.15] | 14.07 [8.60; 20.03] | 3.84 [-2.38; 10.34] |
| ens_Sr | толпы all, matched | pooled | 10.22 [7.64; 13.16] | 14.07 [8.65; 20.21] | 3.84 [-2.35; 10.49] |
| ens_Sr | slow_http, fpr1 | по прогонам | 99.97 [99.95; 99.98] | 99.95 [99.93; 99.98] | -0.01 [-0.04; 0.01] |
| ens_Sr | slow_post, fpr1 | по прогонам | 99.97 [99.96; 99.98] | 99.97 [99.96; 99.99] | 0.00 [-0.02; 0.02] |
| ens_Sr | slow_read, fpr1 | по прогонам | 99.11 [98.85; 99.36] | 99.09 [98.67; 99.47] | -0.02 [-0.49; 0.45] |
| ens_Sr | http_flood, fpr1 | по прогонам | 98.91 [97.74; 99.79] | 98.58 [96.47; 100.00] | -0.32 [-2.58; 1.55] |
| ens_Sr | mimic_flood, fpr1 | по прогонам | 92.60 [91.25; 93.95] | 93.34 [91.14; 95.45] | 0.74 [-1.85; 3.26] |
| ens_Sr | slow_http, matched | по прогонам | 99.99 [99.99; 100.00] | 100.00 [99.99; 100.00] | 0.00 [-0.00; 0.01] |
| ens_Sr | slow_post, matched | по прогонам | 99.99 [99.99; 100.00] | 99.99 [99.98; 100.00] | -0.00 [-0.01; 0.01] |
| ens_Sr | slow_read, matched | по прогонам | 99.89 [99.81; 99.96] | 99.88 [99.76; 99.97] | -0.02 [-0.14; 0.11] |
| ens_Sr | http_flood, matched | по прогонам | 99.73 [99.25; 99.99] | 99.91 [99.74; 100.00] | 0.18 [-0.17; 0.72] |
| ens_Sr | mimic_flood, matched | по прогонам | 97.85 [97.31; 98.34] | 97.98 [96.98; 98.83] | 0.13 [-0.98; 1.14] |
| ens_noSr | FPR fpr1, normal_all | pooled | 2.65 [2.02; 3.36] | 2.32 [1.65; 3.12] | -0.33 [-1.30; 0.67] |
| ens_noSr | FPR fpr1, normal_all | per_run | 2.65 [2.03; 3.35] | 2.32 [1.64; 3.09] | -0.33 [-1.32; 0.65] |
| ens_noSr | FPR fpr1, normal_outside_flash | pooled | 1.33 [1.14; 1.54] | 1.26 [1.05; 1.48] | -0.06 [-0.36; 0.23] |
| ens_noSr | FPR fpr1, normal_outside_flash | per_run | 1.33 [1.14; 1.53] | 1.26 [1.05; 1.47] | -0.06 [-0.35; 0.23] |
| ens_noSr | FPR fpr0.1, normal_all | pooled | 0.21 [0.08; 0.38] | 0.05 [0.02; 0.11] | -0.16 [-0.34; -0.02] |
| ens_noSr | FPR fpr0.1, normal_all | per_run | 0.21 [0.08; 0.38] | 0.05 [0.02; 0.11] | -0.16 [-0.34; -0.02] |
| ens_noSr | FPR fpr0.1, normal_outside_flash | pooled | 0.05 [0.03; 0.07] | 0.04 [0.02; 0.06] | -0.01 [-0.04; 0.02] |
| ens_noSr | FPR fpr0.1, normal_outside_flash | per_run | 0.05 [0.03; 0.07] | 0.04 [0.02; 0.06] | -0.01 [-0.04; 0.02] |
| ens_noSr | толпы flash_crowd, fpr1 | per_run | 2.50 [0.61; 5.16] | 1.74 [0.14; 4.83] | -0.76 [-4.24; 3.32] |
| ens_noSr | толпы flash_crowd, fpr1 | pooled | 2.50 [0.64; 5.06] | 1.73 [0.14; 4.84] | -0.76 [-4.24; 3.15] |
| ens_noSr | толпы flash_half, fpr1 | per_run | 4.53 [1.85; 7.92] | 8.58 [1.15; 17.81] | 4.06 [-3.90; 13.96] |
| ens_noSr | толпы flash_half, fpr1 | pooled | 4.53 [1.89; 7.85] | 8.57 [1.16; 18.20] | 4.05 [-3.91; 13.90] |
| ens_noSr | толпы flash_sessions, fpr1 | per_run | 15.41 [9.25; 22.22] | 8.24 [3.69; 14.17] | -7.17 [-15.58; 1.11] |
| ens_noSr | толпы flash_sessions, fpr1 | pooled | 15.41 [9.19; 22.18] | 8.24 [3.53; 13.96] | -7.18 [-15.75; 1.23] |
| ens_noSr | толпы all, fpr1 | per_run | 7.48 [4.96; 10.36] | 6.18 [3.22; 9.63] | -1.29 [-5.55; 2.87] |
| ens_noSr | толпы all, fpr1 | pooled | 7.48 [4.95; 10.31] | 6.18 [3.22; 9.57] | -1.30 [-5.38; 2.98] |
| ens_noSr | толпы flash_crowd, matched | per_run | 6.53 [2.75; 11.41] | 5.49 [1.45; 12.05] | -1.04 [-7.67; 6.31] |
| ens_noSr | толпы flash_crowd, matched | pooled | 6.53 [2.71; 11.41] | 5.48 [1.49; 11.90] | -1.04 [-7.47; 6.70] |
| ens_noSr | толпы flash_half, matched | per_run | 11.16 [6.59; 16.43] | 14.87 [6.37; 25.49] | 3.71 [-6.40; 15.22] |
| ens_noSr | толпы flash_half, matched | pooled | 11.16 [6.45; 16.46] | 14.86 [6.35; 25.62] | 3.70 [-6.64; 14.78] |
| ens_noSr | толпы flash_sessions, matched | per_run | 28.66 [20.94; 36.88] | 23.13 [13.63; 33.90] | -5.53 [-18.20; 7.67] |
| ens_noSr | толпы flash_sessions, matched | pooled | 28.66 [20.86; 37.05] | 23.13 [13.41; 34.17] | -5.53 [-18.21; 7.51] |
| ens_noSr | толпы all, matched | per_run | 15.45 [11.96; 19.27] | 14.49 [9.64; 19.76] | -0.96 [-7.00; 5.42] |
| ens_noSr | толпы all, matched | pooled | 15.45 [11.97; 19.15] | 14.49 [9.75; 19.75] | -0.96 [-7.20; 5.36] |
| ens_noSr | slow_http, fpr1 | по прогонам | 58.49 [49.19; 67.97] | 54.33 [39.46; 69.03] | -4.16 [-21.88; 13.61] |
| ens_noSr | slow_post, fpr1 | по прогонам | 73.92 [65.65; 81.58] | 79.83 [68.60; 89.98] | 5.92 [-7.36; 19.07] |
| ens_noSr | slow_read, fpr1 | по прогонам | 28.81 [22.46; 35.42] | 37.86 [25.18; 51.01] | 9.05 [-5.16; 23.38] |
| ens_noSr | http_flood, fpr1 | по прогонам | 80.72 [73.64; 87.16] | 88.82 [80.59; 95.30] | 8.10 [-2.47; 17.96] |
| ens_noSr | mimic_flood, fpr1 | по прогонам | 8.68 [4.94; 13.19] | 13.51 [6.14; 22.63] | 4.84 [-3.94; 14.68] |
| ens_noSr | slow_http, matched | по прогонам | 70.58 [62.36; 78.39] | 66.36 [52.39; 79.70] | -4.22 [-20.79; 11.48] |
| ens_noSr | slow_post, matched | по прогонам | 83.74 [77.04; 89.62] | 89.42 [81.42; 95.96] | 5.67 [-4.34; 15.04] |
| ens_noSr | slow_read, matched | по прогонам | 44.18 [37.35; 51.35] | 50.34 [37.54; 63.46] | 6.16 [-8.59; 21.15] |
| ens_noSr | http_flood, matched | по прогонам | 88.27 [82.46; 93.40] | 94.89 [89.59; 98.40] | 6.63 [-0.60; 13.71] |
| ens_noSr | mimic_flood, matched | по прогонам | 23.30 [16.32; 30.78] | 31.11 [19.28; 43.71] | 7.81 [-6.08; 22.72] |

Условия записи по частям (медиана [мин; макс]):

| Часть | message_delay_median_ms | message_delay_p95_ms | late_share | load_1min | gpu_mem_mib |
|---|---|---|---|---|---|
| first | 6.06 [4.05; 10.54] | 10.14 [7; 15.23] | 0 [0; 0.0007] | 2.78 [0.89; 5.97] | 15 [15; 29] |
| second | 6.32 [4.18; 10.71] | 10.61 [7.48; 15.34] | 0 [0; 0.0006] | 2.55 [0.84; 4.5] | 2.031e+04 [2.028e+04; 2.031e+04] |

## `flash`: первая часть 7 прогонов, вторая 17

| Модель | Мера | Агрегация | первая | вторая | вторая минус первая |
|---|---|---|---|---|---|
| dtcatgard_Sf | FPR fpr1, normal_all | pooled | 8.97 [5.76; 11.88] | 13.54 [11.26; 15.71] | 4.58 [1.12; 8.24] |
| dtcatgard_Sf | FPR fpr1, normal_all | per_run | 8.97 [5.77; 11.91] | 13.54 [11.29; 15.67] | 4.58 [1.09; 8.20] |
| dtcatgard_Sf | FPR fpr1, normal_outside_flash | pooled | 1.43 [1.19; 1.75] | 1.32 [1.14; 1.52] | -0.12 [-0.42; 0.14] |
| dtcatgard_Sf | FPR fpr1, normal_outside_flash | per_run | 1.43 [1.19; 1.75] | 1.32 [1.14; 1.52] | -0.12 [-0.42; 0.14] |
| dtcatgard_Sf | FPR fpr0.1, normal_all | pooled | 3.63 [1.14; 6.35] | 6.06 [3.86; 8.43] | 2.44 [-0.90; 5.73] |
| dtcatgard_Sf | FPR fpr0.1, normal_all | per_run | 3.63 [1.17; 6.35] | 6.06 [3.92; 8.49] | 2.43 [-0.84; 5.85] |
| dtcatgard_Sf | FPR fpr0.1, normal_outside_flash | pooled | 0.03 [0.01; 0.06] | 0.02 [0.01; 0.03] | -0.01 [-0.04; 0.01] |
| dtcatgard_Sf | FPR fpr0.1, normal_outside_flash | per_run | 0.03 [0.01; 0.06] | 0.02 [0.01; 0.03] | -0.01 [-0.04; 0.01] |
| dtcatgard_Sf | толпы flash_crowd, fpr1 | per_run | 51.93 [21.00; 83.75] | 64.88 [46.01; 82.08] | 12.95 [-22.21; 48.21] |
| dtcatgard_Sf | толпы flash_crowd, fpr1 | pooled | 51.92 [21.37; 82.55] | 64.89 [46.06; 82.41] | 12.97 [-23.12; 48.78] |
| dtcatgard_Sf | толпы flash_half, fpr1 | per_run | 33.66 [11.01; 60.77] | 72.07 [53.01; 88.74] | 38.41 [7.25; 65.83] |
| dtcatgard_Sf | толпы flash_half, fpr1 | pooled | 33.66 [11.28; 60.66] | 72.07 [53.24; 88.69] | 38.42 [6.75; 65.95] |
| dtcatgard_Sf | толпы all, fpr1 | per_run | 42.79 [25.27; 58.90] | 68.48 [56.16; 80.03] | 25.69 [7.45; 45.30] |
| dtcatgard_Sf | толпы all, fpr1 | pooled | 42.79 [25.36; 58.72] | 68.48 [56.55; 80.02] | 25.69 [7.35; 45.55] |
| dtcatgard_Sf | slow_http, fpr1 | по прогонам | 99.96 [99.92; 99.99] | 99.99 [99.97; 100.00] | 0.03 [-0.01; 0.07] |
| dtcatgard_Sf | http_flood, fpr1 | по прогонам | 100.00 [100.00; 100.00] | 99.26 [96.91; 100.00] | -0.74 [-3.15; 0.00] |
| dtcatgard_Sf | slow_post, fpr1 | по прогонам | 99.97 [99.92; 100.00] | 99.95 [99.92; 99.97] | -0.02 [-0.06; 0.03] |
| dtcatgard_Sf | slow_read, fpr1 | по прогонам | 90.51 [81.43; 97.98] | 94.23 [89.03; 98.35] | 3.73 [-4.95; 13.11] |
| dtcatgard_noSf | FPR fpr1, normal_all | pooled | 7.08 [4.51; 9.51] | 7.59 [5.52; 9.76] | 0.51 [-2.75; 3.84] |
| dtcatgard_noSf | FPR fpr1, normal_all | per_run | 7.08 [4.55; 9.52] | 7.59 [5.56; 9.79] | 0.51 [-2.74; 3.83] |
| dtcatgard_noSf | FPR fpr1, normal_outside_flash | pooled | 2.76 [1.85; 3.99] | 2.05 [1.61; 2.55] | -0.71 [-1.95; 0.20] |
| dtcatgard_noSf | FPR fpr1, normal_outside_flash | per_run | 2.76 [1.84; 4.04] | 2.05 [1.61; 2.55] | -0.71 [-2.01; 0.20] |
| dtcatgard_noSf | FPR fpr0.1, normal_all | pooled | 0.61 [0.18; 1.40] | 0.76 [0.22; 1.61] | 0.15 [-0.73; 1.08] |
| dtcatgard_noSf | FPR fpr0.1, normal_all | per_run | 0.61 [0.18; 1.39] | 0.76 [0.22; 1.57] | 0.15 [-0.74; 1.05] |
| dtcatgard_noSf | FPR fpr0.1, normal_outside_flash | pooled | 0.25 [0.09; 0.46] | 0.24 [0.10; 0.42] | -0.01 [-0.27; 0.21] |
| dtcatgard_noSf | FPR fpr0.1, normal_outside_flash | per_run | 0.25 [0.09; 0.46] | 0.24 [0.10; 0.41] | -0.01 [-0.26; 0.22] |
| dtcatgard_noSf | толпы flash_crowd, fpr1 | per_run | 25.41 [1.93; 51.57] | 24.34 [10.06; 40.57] | -1.07 [-32.66; 28.03] |
| dtcatgard_noSf | толпы flash_crowd, fpr1 | pooled | 25.40 [1.91; 52.49] | 24.34 [10.28; 40.25] | -1.06 [-32.36; 27.16] |
| dtcatgard_noSf | толпы flash_half, fpr1 | per_run | 27.56 [0.40; 57.19] | 40.59 [23.67; 58.34] | 13.04 [-24.99; 46.62] |
| dtcatgard_noSf | толпы flash_half, fpr1 | pooled | 27.55 [0.41; 56.98] | 40.60 [23.54; 58.03] | 13.05 [-23.63; 46.57] |
| dtcatgard_noSf | толпы all, fpr1 | per_run | 26.48 [9.15; 41.38] | 32.47 [21.23; 44.06] | 6.00 [-12.94; 25.72] |
| dtcatgard_noSf | толпы all, fpr1 | pooled | 26.48 [9.30; 41.13] | 32.47 [21.28; 43.81] | 6.00 [-13.24; 25.63] |
| dtcatgard_noSf | slow_http, fpr1 | по прогонам | 46.43 [22.32; 72.05] | 55.59 [40.71; 70.74] | 9.17 [-21.35; 38.07] |
| dtcatgard_noSf | http_flood, fpr1 | по прогонам | 96.19 [92.53; 99.09] | 92.96 [81.03; 99.44] | -3.23 [-16.38; 5.25] |
| dtcatgard_noSf | slow_post, fpr1 | по прогонам | 91.88 [81.93; 97.94] | 59.74 [41.99; 76.42] | -32.14 [-51.29; -13.05] |
| dtcatgard_noSf | slow_read, fpr1 | по прогонам | 25.96 [3.54; 53.21] | 28.65 [15.23; 43.48] | 2.69 [-28.52; 30.42] |

Условия записи по частям (медиана [мин; макс]):

| Часть | message_delay_median_ms | message_delay_p95_ms | late_share | load_1min | gpu_mem_mib |
|---|---|---|---|---|---|
| first | 6.84 [4.72; 8.86] | 12.07 [8.23; 14.72] | 0.0001 [0.0001; 0.0002] | 15.72 [13.91; 17.55] | 15 [15; 15] |
| second | 7.17 [4.37; 9.46] | 11.53 [8.49; 14.65] | 0.0001 [0; 0.0001] | 2.95 [1.46; 4.01] | 15 [15; 15] |


---
Код: d2posthoc1 (4271682107f4); режим main; 2026-11-13 17:36:45 +0500; входов со сверкой sha256: 788 (список — `summary.json`, `meta.inputs`).
