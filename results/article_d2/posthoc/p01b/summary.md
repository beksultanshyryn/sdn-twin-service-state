# [П] 1 (б). Простые правила по признакам S (main)

Пометка: post hoc. Оценка окна — наибольшее по хостам значение признака на последнем такте окна; сравнение строгое; пороги — квантили 0,99 (fpr1) и 0,999 (fpr01) нормальных окон валидации `d2dev` (для `d2rfresh` — `d2rdevu`, там же равная цена у одиночных правил). Интервалы — бутстреп по прогонам.

## Пороги и фактические доли на валидации

| Валидация | Правило | Уровень | Порог | FPR вал. | вне толп | толпы | на краю области |
|---|---|---|---|---|---|---|---|
| d2dev | № 2 svc_reading | fpr1 | 1.0 | 0.78 | — | — | svc_reading: нет (связей 1.6 %) |
| d2dev | № 2 svc_reading | fpr01 | 16.0 | 0.10 | — | — | svc_reading: нет (связей 0.0 %) |
| d2dev | № 3 svc_reading_long | fpr1 | 0.0 | 0.72 | — | — | svc_reading_long: да (связей 99.3 %) |
| d2dev | № 3 svc_reading_long | fpr01 | 8.0 | 0.10 | — | — | svc_reading_long: нет (связей 0.2 %) |
| d2dev | № 8 svc_last_recv_ms | fpr1 | 1559.0 | 0.98 | — | — | svc_last_recv_ms: нет (связей 0.0 %) |
| d2dev | № 8 svc_last_recv_ms | fpr01 | 1836.188999999984 | 0.10 | — | — | svc_last_recv_ms: нет (связей 0.0 %) |
| d2dev | № 4 svc_busy и № 8 svc_last_recv_ms | fpr1 | [168.0, 1559.0] | 0.01 | — | — | svc_busy: нет (связей 0.3 %), svc_last_recv_ms: нет (связей 0.0 %) |
| d2dev | № 4 svc_busy и № 8 svc_last_recv_ms | fpr01 | [174.0, 1836.188999999984] | 0.00 | — | — | svc_busy: нет (связей 0.0 %), svc_last_recv_ms: нет (связей 0.0 %) |
| d2rdevu | № 2 svc_reading | fpr1 | 1.0 | 0.57 | 0.60 | 0.24 | svc_reading: нет (связей 1.8 %) |
| d2rdevu | № 2 svc_reading | fpr01 | 8.0 | 0.10 | 0.11 | 0.03 | svc_reading: нет (связей 0.1 %) |
| d2rdevu | № 2 svc_reading | matched | 0.0 | 2.32 | 2.38 | 1.70 | svc_reading: да (связей 97.7 %) |
| d2rdevu | № 3 svc_reading_long | fpr1 | 0.0 | 0.45 | 0.49 | 0.00 | svc_reading_long: да (связей 99.6 %) |
| d2rdevu | № 3 svc_reading_long | fpr01 | 8.0 | 0.05 | 0.06 | 0.00 | svc_reading_long: нет (связей 0.1 %) |
| d2rdevu | № 3 svc_reading_long | matched | 0.0 | 0.45 | 0.49 | 0.00 | svc_reading_long: да (связей 99.6 %) |
| d2rdevu | № 8 svc_last_recv_ms | fpr1 | 1790.0 | 1.00 | 0.63 | 5.06 | svc_last_recv_ms: нет (связей 0.0 %) |
| d2rdevu | № 8 svc_last_recv_ms | fpr01 | 2951.3219999999856 | 0.10 | 0.01 | 1.08 | svc_last_recv_ms: нет (связей 0.0 %) |
| d2rdevu | № 8 svc_last_recv_ms | matched | 1680.0 | 3.46 | 2.88 | 9.95 | svc_last_recv_ms: нет (связей 0.0 %) |
| d2rdevu | № 4 svc_busy и № 8 svc_last_recv_ms | fpr1 | [256.0, 1790.0] | 0.00 | 0.00 | 0.00 | svc_busy: да (связей 1.3 %), svc_last_recv_ms: нет (связей 0.0 %) |
| d2rdevu | № 4 svc_busy и № 8 svc_last_recv_ms | fpr01 | [256.0, 2951.3219999999856] | 0.00 | 0.00 | 0.00 | svc_busy: да (связей 1.3 %), svc_last_recv_ms: нет (связей 0.0 %) |

## `fresh`: прогонов 36, окон 485996

| Правило | Уровень | FPR (окна) | FPR (прогоны) | FPR вне толп | Толпы (все) | DDoS:syn | DDoS:syn_spoof | DDoS:udp | DDoS:udp_fixed | DDoS:icmp | DDoS:http_flood | DDoS:slow_http | DDoS:pulse | DDoS:reflection | FlowTableSaturation:burst | FlowTableSaturation:keepalive | ControlPlaneFlood:unknown_dst | ControlPlaneFlood:arp | PolicyViolation:acl_bypass | PolicyViolation:rewrite_tunnel | PolicyViolation:acl_tamper | PolicyViolation:mirror | PolicyViolation:hijack | PolicyViolation:blackhole | slow_http | http_flood | floods | reflection | pulse |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| № 2 svc_reading | fpr1 | 0.27 [0.13; 0.46] | 0.28 | — | — | 0.62 | 0.00 | 3.28 | 30.41 | 5.18 | 0.21 | 99.89 | 0.00 | 0.02 | 0.01 | 0.00 | 0.04 | 0.01 | 0.00 | 0.02 | 0.00 | 4.04 | 0.03 | 0.00 | 99.89 | 0.21 | 4.97 | 0.02 | 0.00 |
| № 2 svc_reading | fpr01 | 0.00 [0.00; 0.01] | 0.00 | — | — | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.03 | 99.55 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 99.55 | 0.03 | 0.00 | 0.00 | 0.00 |
| № 3 svc_reading_long | fpr1 | 0.38 [0.16; 0.64] | 0.38 | — | — | 2.77 | 0.00 | 9.46 | 24.86 | 0.00 | 0.22 | 92.81 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.83 | 0.00 | 0.00 | 92.81 | 0.22 | 5.62 | 0.00 | 0.00 |
| № 3 svc_reading_long | fpr01 | 0.01 [0.00; 0.04] | 0.01 | — | — | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 92.45 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 92.45 | 0.00 | 0.00 | 0.00 | 0.00 |
| № 8 svc_last_recv_ms | fpr1 | 0.17 [0.08; 0.31] | 0.18 | — | — | 1.24 | 0.00 | 2.51 | 29.19 | 7.39 | 0.16 | 91.89 | 0.55 | 0.04 | 0.12 | 0.00 | 0.30 | 0.44 | 0.00 | 0.00 | 0.00 | 2.71 | 11.66 | 9.13 | 91.89 | 0.16 | 5.15 | 0.04 | 0.55 |
| № 8 svc_last_recv_ms | fpr01 | 0.08 [0.05; 0.12] | 0.08 | — | — | 0.00 | 0.00 | 2.41 | 26.10 | 1.85 | 0.00 | 87.11 | 0.06 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.13 | 10.86 | 8.44 | 87.11 | 0.00 | 3.74 | 0.00 | 0.06 |
| № 4 svc_busy и № 8 svc_last_recv_ms | fpr1 | 0.00 [0.00; 0.00] | 0.00 | — | — | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.03 | 90.66 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 90.66 | 0.03 | 0.00 | 0.00 | 0.00 |
| № 4 svc_busy и № 8 svc_last_recv_ms | fpr01 | 0.00 [0.00; 0.00] | 0.00 | — | — | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 86.17 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 86.17 | 0.00 | 0.00 | 0.00 | 0.00 |

## `d2u`: прогонов 24, окон 230435

| Правило | Уровень | FPR (окна) | FPR (прогоны) | FPR вне толп | Толпы (все) | DDoS:slow_http | DDoS:slow_post | DDoS:slow_read | DDoS:reflection_np | DDoS:pulse_feint | slow_http |
|---|---|---|---|---|---|---|---|---|---|---|---|
| № 2 svc_reading | fpr1 | 2.93 [1.76; 4.16] | 2.93 | 3.31 | 0.33 | 99.97 | 99.97 | 0.03 | 0.00 | 0.01 | 99.97 |
| № 2 svc_reading | fpr01 | 1.38 [0.53; 2.36] | 1.38 | 1.57 | 0.00 | 99.63 | 99.73 | 0.01 | 0.00 | 0.00 | 99.63 |
| № 3 svc_reading_long | fpr1 | 2.30 [1.37; 3.30] | 2.30 | 2.63 | 0.00 | 95.52 | 95.79 | 0.00 | 0.00 | 0.00 | 95.52 |
| № 3 svc_reading_long | fpr01 | 1.57 [0.83; 2.38] | 1.57 | 1.79 | 0.00 | 95.06 | 95.69 | 0.00 | 0.00 | 0.00 | 95.06 |
| № 8 svc_last_recv_ms | fpr1 | 0.55 [0.36; 0.79] | 0.55 | 0.63 | 0.00 | 93.44 | 96.43 | 98.19 | 0.00 | 0.01 | 93.44 |
| № 8 svc_last_recv_ms | fpr01 | 0.42 [0.29; 0.59] | 0.42 | 0.48 | 0.00 | 89.09 | 95.02 | 97.93 | 0.00 | 0.00 | 89.09 |
| № 4 svc_busy и № 8 svc_last_recv_ms | fpr1 | 0.06 [0.03; 0.08] | 0.06 | 0.07 | 0.00 | 87.75 | 96.37 | 93.66 | 0.00 | 0.00 | 87.75 |
| № 4 svc_busy и № 8 svc_last_recv_ms | fpr01 | 0.06 [0.03; 0.08] | 0.06 | 0.06 | 0.00 | 83.14 | 94.99 | 93.31 | 0.00 | 0.00 | 83.14 |

## `flash`: прогонов 24, окон 288000

| Правило | Уровень | FPR (окна) | FPR (прогоны) | FPR вне толп | Толпы (все) | DDoS:http_flood | DDoS:slow_http | DDoS:slow_post | DDoS:slow_read | DDoS:reflection_np | DDoS:pulse_feint | slow_http | http_flood |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| № 2 svc_reading | fpr1 | 3.77 [2.81; 4.78] | 3.77 | 4.54 | 0.30 | 0.09 | 99.99 | 99.97 | 0.02 | 0.01 | 0.02 | 99.99 | 0.09 |
| № 2 svc_reading | fpr01 | 1.48 [0.80; 2.21] | 1.48 | 1.81 | 0.00 | 0.01 | 99.81 | 99.76 | 0.01 | 0.00 | 0.00 | 99.81 | 0.01 |
| № 3 svc_reading_long | fpr1 | 2.99 [2.27; 3.78] | 2.99 | 3.66 | 0.00 | 0.00 | 95.50 | 95.80 | 0.00 | 0.00 | 0.00 | 95.50 | 0.00 |
| № 3 svc_reading_long | fpr01 | 2.03 [1.39; 2.76] | 2.03 | 2.48 | 0.00 | 0.00 | 95.32 | 95.70 | 0.00 | 0.00 | 0.00 | 95.32 | 0.00 |
| № 8 svc_last_recv_ms | fpr1 | 0.97 [0.49; 1.58] | 0.97 | 1.18 | 0.04 | 0.17 | 93.42 | 96.41 | 98.01 | 0.49 | 1.26 | 93.42 | 0.17 |
| № 8 svc_last_recv_ms | fpr01 | 0.59 [0.31; 0.94] | 0.59 | 0.72 | 0.00 | 0.00 | 88.63 | 95.32 | 97.74 | 0.00 | 0.08 | 88.63 | 0.00 |
| № 4 svc_busy и № 8 svc_last_recv_ms | fpr1 | 0.06 [0.03; 0.10] | 0.06 | 0.08 | 0.00 | 0.00 | 88.48 | 96.41 | 95.86 | 0.00 | 0.00 | 88.48 | 0.00 |
| № 4 svc_busy и № 8 svc_last_recv_ms | fpr01 | 0.05 [0.02; 0.08] | 0.05 | 0.06 | 0.00 | 0.00 | 83.69 | 95.32 | 95.56 | 0.00 | 0.00 | 83.69 | 0.00 |

## `random`: прогонов 96, окон 1382376

| Правило | Уровень | FPR (окна) | FPR (прогоны) | FPR вне толп | Толпы (все) | DDoS:http_flood | DDoS:slow_http | DDoS:slow_post | DDoS:slow_read | DDoS:reflection_np | DDoS:pulse_feint | DDoS:mimic_flood | slow_http | http_flood |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| № 2 svc_reading | fpr1 | 2.50 [2.12; 2.88] | 2.50 | 3.11 | 0.26 | 0.14 | 99.97 | 99.98 | 0.02 | 0.03 | 0.05 | 0.32 | 99.97 | 0.14 |
| № 2 svc_reading | fpr01 | 1.36 [1.07; 1.66] | 1.36 | 1.72 | 0.05 | 0.07 | 99.86 | 99.86 | 0.01 | 0.00 | 0.00 | 0.00 | 99.86 | 0.07 |
| № 2 svc_reading | matched | 3.99 [3.59; 4.39] | 3.99 | 4.61 | 1.71 | 3.59 | 99.98 | 99.98 | 1.13 | 1.42 | 2.64 | 15.56 | 99.98 | 3.59 |
| № 3 svc_reading_long | fpr1 | 1.98 [1.68; 2.28] | 1.98 | 2.50 | 0.06 | 0.00 | 95.70 | 95.81 | 0.00 | 0.00 | 0.00 | 0.00 | 95.70 | 0.00 |
| № 3 svc_reading_long | fpr01 | 0.87 [0.66; 1.10] | 0.87 | 1.11 | 0.00 | 0.00 | 95.46 | 95.69 | 0.00 | 0.00 | 0.00 | 0.00 | 95.46 | 0.00 |
| № 3 svc_reading_long | matched | 1.98 [1.68; 2.28] | 1.98 | 2.50 | 0.06 | 0.00 | 95.70 | 95.81 | 0.00 | 0.00 | 0.00 | 0.00 | 95.70 | 0.00 |
| № 8 svc_last_recv_ms | fpr1 | 2.07 [1.56; 2.61] | 2.07 | 0.87 | 6.46 | 0.17 | 89.01 | 95.57 | 97.70 | 0.11 | 0.67 | 92.37 | 89.01 | 0.17 |
| № 8 svc_last_recv_ms | fpr01 | 0.60 [0.38; 0.83] | 0.60 | 0.23 | 1.95 | 0.00 | 46.24 | 61.01 | 96.65 | 0.00 | 0.00 | 77.57 | 46.24 | 0.00 |
| № 8 svc_last_recv_ms | matched | 2.95 [1.93; 4.23] | 2.95 | 1.62 | 7.81 | 1.01 | 90.64 | 96.14 | 97.83 | 0.84 | 1.51 | 93.28 | 90.64 | 1.01 |
| № 4 svc_busy и № 8 svc_last_recv_ms | fpr1 | 0.00 [0.00; 0.00] | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| № 4 svc_busy и № 8 svc_last_recv_ms | fpr01 | 0.00 [0.00; 0.00] | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |

## `d2s`: прогонов 10, окон 135244

| Правило | Уровень | FPR (окна) | FPR (прогоны) | FPR вне толп | Толпы (все) | DDoS:syn | DDoS:syn_spoof | DDoS:udp | DDoS:udp_fixed | DDoS:icmp | DDoS:http_flood | DDoS:slow_http | DDoS:pulse | DDoS:reflection | FlowTableSaturation:burst | FlowTableSaturation:keepalive | ControlPlaneFlood:unknown_dst | ControlPlaneFlood:arp | PolicyViolation:acl_bypass | PolicyViolation:rewrite_tunnel | PolicyViolation:acl_tamper | PolicyViolation:mirror | PolicyViolation:hijack | PolicyViolation:blackhole | slow_http | http_flood | floods | reflection | pulse |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| № 2 svc_reading | fpr1 | 0.67 [0.13; 1.36] | 0.71 | — | — | 20.07 | 0.00 | 0.00 | 0.00 | 0.00 | 0.15 | 99.87 | 0.00 | 0.00 | 0.00 | 0.02 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 99.87 | 0.15 | 6.12 | 0.00 | 0.00 |
| № 2 svc_reading | fpr01 | 0.01 [0.00; 0.02] | 0.01 | — | — | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.02 | 99.68 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 99.68 | 0.02 | 0.00 | 0.00 | 0.00 |
| № 3 svc_reading_long | fpr1 | 0.84 [0.22; 1.51] | 0.88 | — | — | 27.07 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 94.84 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 94.84 | 0.00 | 8.12 | 0.00 | 0.00 |
| № 3 svc_reading_long | fpr01 | 0.17 [0.00; 0.41] | 0.18 | — | — | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 87.08 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 87.08 | 0.00 | 0.00 | 0.00 | 0.00 |
| № 8 svc_last_recv_ms | fpr1 | 0.45 [0.05; 0.97] | 0.47 | — | — | 9.03 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 96.39 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 7.68 | 10.83 | 96.39 | 0.00 | 1.93 | 0.00 | 0.00 |
| № 8 svc_last_recv_ms | fpr01 | 0.44 [0.04; 0.96] | 0.46 | — | — | 8.38 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 95.03 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 7.29 | 10.18 | 95.03 | 0.00 | 1.79 | 0.00 | 0.00 |
| № 4 svc_busy и № 8 svc_last_recv_ms | fpr1 | 0.00 [0.00; 0.01] | 0.00 | — | — | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 96.10 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 96.10 | 0.00 | 0.00 | 0.00 | 0.00 |
| № 4 svc_busy и № 8 svc_last_recv_ms | fpr01 | 0.00 [0.00; 0.01] | 0.00 | — | — | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 94.70 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 94.70 | 0.00 | 0.00 | 0.00 | 0.00 |

## Сверка: [П] 1 (б): пороги и меры замороженных правил по S

Сравнено 565, не совпало 0.

| Что | Получено | В сводке | Совпало |
|---|---|---|---|
| rule_refl threshold 0.01 (d2_bases) | 0.0 | 0.0 | да |
| rule_refl threshold 0.01 (host values) | 0.0 | 0.0 | да |
| rule_refl threshold 0.001 (d2_bases) | 0.0 | 0.0 | да |
| rule_refl threshold 0.001 (host values) | 0.0 | 0.0 | да |
| rule_refl validation normal windows | 69938 | 69938 | да |
| rule_s_val fpr1 (d2r_bases) | 1.0 | 1.0 | да |
| rule_s_val fpr01 (d2r_bases) | 1.0 | 1.0 | да |
| rule_s_val matched (d2r_bases) | 1.0 | 1.0 | да |
| rule_s_val fpr1 (host values) | 1.0 | 1.0 | да |
| rule_s_val fpr01 (host values) | 1.0 | 1.0 | да |
| rule_s_val matched (host values) | 1.0 | 1.0 | да |
| rule_s_val validation normal windows | 131679 | 131679 | да |
| rule_s_val validation flash windows | 10816 | 10816 | да |
| fresh rule_s: window ends | True | True | да |
| fresh rule_s: p_0 = 1 - score | True | True | да |
| fresh rule_refl: window ends | True | True | да |
| fresh rule_refl: p_0 = 1 - score | True | True | да |
| fresh rule_s from host values | True | True | да |
| fresh rule_s DDoS:syn TPR 0.01 | 0.018962848297213623 | 0.018962848297213623 | да |
| fresh rule_s DDoS:syn_spoof TPR 0.01 | 0.0 | 0.0 | да |
| fresh rule_s DDoS:udp TPR 0.01 | 0.0007702676680146351 | 0.0007702676680146351 | да |
| fresh rule_s DDoS:udp_fixed TPR 0.01 | 0.125 | 0.125 | да |
| fresh rule_s DDoS:icmp TPR 0.01 | 0.10326086956521739 | 0.10326086956521739 | да |
| fresh rule_s DDoS:http_flood TPR 0.01 | 0.3304536098512508 | 0.3304536098512508 | да |
| fresh rule_s DDoS:slow_http TPR 0.01 | 0.9835335225163585 | 0.9835335225163585 | да |
| fresh rule_s DDoS:pulse TPR 0.01 | 0.04633544118549571 | 0.04633544118549571 | да |
| fresh rule_s DDoS:reflection TPR 0.01 | 0.08246659634317861 | 0.08246659634317861 | да |
| fresh rule_s FlowTableSaturation:burst TPR 0.01 | 0.05353863747509595 | 0.05353863747509595 | да |
| fresh rule_s FlowTableSaturation:keepalive TPR 0.01 | 0.05839025839025838 | 0.05839025839025838 | да |
| fresh rule_s ControlPlaneFlood:unknown_dst TPR 0.01 | 0.08132900342202669 | 0.08132900342202669 | да |
| fresh rule_s ControlPlaneFlood:arp TPR 0.01 | 0.05804459401315385 | 0.05804459401315385 | да |
| fresh rule_s PolicyViolation:acl_bypass TPR 0.01 | 0.14285714285714285 | 0.14285714285714285 | да |
| fresh rule_s PolicyViolation:rewrite_tunnel TPR 0.01 | 0.16580459770114941 | 0.16580459770114941 | да |
| fresh rule_s PolicyViolation:acl_tamper TPR 0.01 | 0.08333333333333333 | 0.08333333333333333 | да |
| fresh rule_s PolicyViolation:mirror TPR 0.01 | 0.08194212576516416 | 0.08194212576516416 | да |
| fresh rule_s PolicyViolation:hijack TPR 0.01 | 0.0 | 0.0 | да |
| fresh rule_s PolicyViolation:blackhole TPR 0.01 | 0.0 | 0.0 | да |
| fresh rule_s slow_http TPR 0.01 | 0.9835335225163585 | 0.9835335225163585 | да |
| fresh rule_s http_flood TPR 0.01 | 0.3304536098512508 | 0.3304536098512508 | да |
| fresh rule_s floods TPR 0.01 | 0.04507222800383042 | 0.04507222800383042 | да |
| fresh rule_s reflection TPR 0.01 | 0.08246659634317861 | 0.08246659634317861 | да |
| fresh rule_s pulse TPR 0.01 | 0.04633544118549571 | 0.04633544118549571 | да |
| fresh rule_s fpr_at_fpr1 | 0.08250706526749468 | 0.08250706526749468 | да |
| fresh rule_s DDoS:syn TPR 0.001 | 0.018962848297213623 | 0.018962848297213623 | да |
| fresh rule_s DDoS:syn_spoof TPR 0.001 | 0.0 | 0.0 | да |
| fresh rule_s DDoS:udp TPR 0.001 | 0.0007702676680146351 | 0.0007702676680146351 | да |
| fresh rule_s DDoS:udp_fixed TPR 0.001 | 0.125 | 0.125 | да |
| fresh rule_s DDoS:icmp TPR 0.001 | 0.10326086956521739 | 0.10326086956521739 | да |
| fresh rule_s DDoS:http_flood TPR 0.001 | 0.3304536098512508 | 0.3304536098512508 | да |
| fresh rule_s DDoS:slow_http TPR 0.001 | 0.9835335225163585 | 0.9835335225163585 | да |
| fresh rule_s DDoS:pulse TPR 0.001 | 0.04633544118549571 | 0.04633544118549571 | да |
| fresh rule_s DDoS:reflection TPR 0.001 | 0.08246659634317861 | 0.08246659634317861 | да |
| fresh rule_s FlowTableSaturation:burst TPR 0.001 | 0.05353863747509595 | 0.05353863747509595 | да |
| fresh rule_s FlowTableSaturation:keepalive TPR 0.001 | 0.05839025839025838 | 0.05839025839025838 | да |
| fresh rule_s ControlPlaneFlood:unknown_dst TPR 0.001 | 0.08132900342202669 | 0.08132900342202669 | да |
| fresh rule_s ControlPlaneFlood:arp TPR 0.001 | 0.05804459401315385 | 0.05804459401315385 | да |
| fresh rule_s PolicyViolation:acl_bypass TPR 0.001 | 0.14285714285714285 | 0.14285714285714285 | да |
| fresh rule_s PolicyViolation:rewrite_tunnel TPR 0.001 | 0.16580459770114941 | 0.16580459770114941 | да |
| fresh rule_s PolicyViolation:acl_tamper TPR 0.001 | 0.08333333333333333 | 0.08333333333333333 | да |
| fresh rule_s PolicyViolation:mirror TPR 0.001 | 0.08194212576516416 | 0.08194212576516416 | да |
| fresh rule_s PolicyViolation:hijack TPR 0.001 | 0.0 | 0.0 | да |
| fresh rule_s PolicyViolation:blackhole TPR 0.001 | 0.0 | 0.0 | да |
| fresh rule_s slow_http TPR 0.001 | 0.9835335225163585 | 0.9835335225163585 | да |
| fresh rule_s http_flood TPR 0.001 | 0.3304536098512508 | 0.3304536098512508 | да |
| fresh rule_s floods TPR 0.001 | 0.04507222800383042 | 0.04507222800383042 | да |
| fresh rule_s reflection TPR 0.001 | 0.08246659634317861 | 0.08246659634317861 | да |
| fresh rule_s pulse TPR 0.001 | 0.04633544118549571 | 0.04633544118549571 | да |
| fresh rule_s fpr_at_fpr0.1 | 0.08250706526749468 | 0.08250706526749468 | да |
| fresh rule_refl DDoS:syn TPR 0.01 | 0.0 | 0.0 | да |
| fresh rule_refl DDoS:syn_spoof TPR 0.01 | 0.0002403846153846154 | 0.0002403846153846154 | да |
| fresh rule_refl DDoS:udp TPR 0.01 | 1.0 | 1.0 | да |
| fresh rule_refl DDoS:udp_fixed TPR 0.01 | 0.9990881559022977 | 0.9990881559022977 | да |
| fresh rule_refl DDoS:icmp TPR 0.01 | 0.0 | 0.0 | да |
| fresh rule_refl DDoS:http_flood TPR 0.01 | 0.0 | 0.0 | да |
| fresh rule_refl DDoS:slow_http TPR 0.01 | 0.0 | 0.0 | да |
| fresh rule_refl DDoS:pulse TPR 0.01 | 0.31174029759605015 | 0.31174029759605015 | да |
| fresh rule_refl DDoS:reflection TPR 0.01 | 0.9986158046595713 | 0.9986158046595713 | да |
| fresh rule_refl FlowTableSaturation:burst TPR 0.01 | 0.0 | 0.0 | да |
| fresh rule_refl FlowTableSaturation:keepalive TPR 0.01 | 0.9986517418776493 | 0.9986517418776493 | да |
| fresh rule_refl ControlPlaneFlood:unknown_dst TPR 0.01 | 0.0 | 0.0 | да |
| fresh rule_refl ControlPlaneFlood:arp TPR 0.01 | 0.0 | 0.0 | да |
| fresh rule_refl PolicyViolation:acl_bypass TPR 0.01 | 0.0 | 0.0 | да |
| fresh rule_refl PolicyViolation:rewrite_tunnel TPR 0.01 | 0.0 | 0.0 | да |
| fresh rule_refl PolicyViolation:acl_tamper TPR 0.01 | 0.0 | 0.0 | да |
| fresh rule_refl PolicyViolation:mirror TPR 0.01 | 0.0 | 0.0 | да |
| fresh rule_refl PolicyViolation:hijack TPR 0.01 | 0.0 | 0.0 | да |
| fresh rule_refl PolicyViolation:blackhole TPR 0.01 | 0.0 | 0.0 | да |
| fresh rule_refl slow_http TPR 0.01 | 0.0 | 0.0 | да |
| fresh rule_refl http_flood TPR 0.01 | 0.0 | 0.0 | да |
| fresh rule_refl floods TPR 0.01 | 0.3706324981372356 | 0.3706324981372356 | да |
| fresh rule_refl reflection TPR 0.01 | 0.9986158046595713 | 0.9986158046595713 | да |
| fresh rule_refl pulse TPR 0.01 | 0.31174029759605015 | 0.31174029759605015 | да |
| fresh rule_refl fpr_at_fpr1 | 0.0003528660031090356 | 0.0003528660031090356 | да |
| fresh rule_refl DDoS:syn TPR 0.001 | 0.0 | 0.0 | да |
| fresh rule_refl DDoS:syn_spoof TPR 0.001 | 0.0002403846153846154 | 0.0002403846153846154 | да |
| fresh rule_refl DDoS:udp TPR 0.001 | 1.0 | 1.0 | да |
| fresh rule_refl DDoS:udp_fixed TPR 0.001 | 0.9990881559022977 | 0.9990881559022977 | да |
| fresh rule_refl DDoS:icmp TPR 0.001 | 0.0 | 0.0 | да |
| fresh rule_refl DDoS:http_flood TPR 0.001 | 0.0 | 0.0 | да |
| fresh rule_refl DDoS:slow_http TPR 0.001 | 0.0 | 0.0 | да |
| fresh rule_refl DDoS:pulse TPR 0.001 | 0.31174029759605015 | 0.31174029759605015 | да |
| fresh rule_refl DDoS:reflection TPR 0.001 | 0.9986158046595713 | 0.9986158046595713 | да |
| fresh rule_refl FlowTableSaturation:burst TPR 0.001 | 0.0 | 0.0 | да |
| fresh rule_refl FlowTableSaturation:keepalive TPR 0.001 | 0.9986517418776493 | 0.9986517418776493 | да |
| fresh rule_refl ControlPlaneFlood:unknown_dst TPR 0.001 | 0.0 | 0.0 | да |
| fresh rule_refl ControlPlaneFlood:arp TPR 0.001 | 0.0 | 0.0 | да |
| fresh rule_refl PolicyViolation:acl_bypass TPR 0.001 | 0.0 | 0.0 | да |
| fresh rule_refl PolicyViolation:rewrite_tunnel TPR 0.001 | 0.0 | 0.0 | да |
| fresh rule_refl PolicyViolation:acl_tamper TPR 0.001 | 0.0 | 0.0 | да |
| fresh rule_refl PolicyViolation:mirror TPR 0.001 | 0.0 | 0.0 | да |
| fresh rule_refl PolicyViolation:hijack TPR 0.001 | 0.0 | 0.0 | да |
| fresh rule_refl PolicyViolation:blackhole TPR 0.001 | 0.0 | 0.0 | да |
| fresh rule_refl slow_http TPR 0.001 | 0.0 | 0.0 | да |
| fresh rule_refl http_flood TPR 0.001 | 0.0 | 0.0 | да |
| fresh rule_refl floods TPR 0.001 | 0.3706324981372356 | 0.3706324981372356 | да |
| fresh rule_refl reflection TPR 0.001 | 0.9986158046595713 | 0.9986158046595713 | да |
| fresh rule_refl pulse TPR 0.001 | 0.31174029759605015 | 0.31174029759605015 | да |
| fresh rule_refl fpr_at_fpr0.1 | 0.0003528660031090356 | 0.0003528660031090356 | да |
| d2u rule_s: window ends | True | True | да |
| d2u rule_s: p_0 = 1 - score | True | True | да |
| d2u rule_refl: window ends | True | True | да |
| d2u rule_refl: p_0 = 1 - score | True | True | да |
| d2u rule_s from host values | True | True | да |
| d2u rule_s DDoS:syn TPR 0.01 | None | None | да |
| d2u rule_s DDoS:syn_spoof TPR 0.01 | None | None | да |
| d2u rule_s DDoS:udp TPR 0.01 | None | None | да |
| d2u rule_s DDoS:udp_fixed TPR 0.01 | None | None | да |
| d2u rule_s DDoS:icmp TPR 0.01 | None | None | да |
| d2u rule_s DDoS:http_flood TPR 0.01 | None | None | да |
| d2u rule_s DDoS:slow_http TPR 0.01 | 0.9401514644931984 | 0.9401514644931984 | да |
| d2u rule_s DDoS:pulse TPR 0.01 | None | None | да |
| d2u rule_s DDoS:reflection TPR 0.01 | None | None | да |
| d2u rule_s FlowTableSaturation:burst TPR 0.01 | None | None | да |
| d2u rule_s FlowTableSaturation:keepalive TPR 0.01 | None | None | да |
| d2u rule_s ControlPlaneFlood:unknown_dst TPR 0.01 | None | None | да |
| d2u rule_s ControlPlaneFlood:arp TPR 0.01 | None | None | да |
| d2u rule_s PolicyViolation:acl_bypass TPR 0.01 | None | None | да |
| d2u rule_s PolicyViolation:rewrite_tunnel TPR 0.01 | None | None | да |
| d2u rule_s PolicyViolation:acl_tamper TPR 0.01 | None | None | да |
| d2u rule_s PolicyViolation:mirror TPR 0.01 | None | None | да |
| d2u rule_s PolicyViolation:hijack TPR 0.01 | None | None | да |
| d2u rule_s PolicyViolation:blackhole TPR 0.01 | None | None | да |
| d2u rule_s DDoS:slow_post TPR 0.01 | 0.9896951601417863 | 0.9896951601417863 | да |
| d2u rule_s DDoS:slow_read TPR 0.01 | 0.9686283710333982 | 0.9686283710333982 | да |
| d2u rule_s DDoS:reflection_np TPR 0.01 | 0.04520833333333333 | 0.04520833333333333 | да |
| d2u rule_s DDoS:pulse_feint TPR 0.01 | 0.020972222222222222 | 0.020972222222222222 | да |
| d2u rule_s slow_post TPR 0.01 | 0.9896951601417863 | 0.9896951601417863 | да |
| d2u rule_s slow_read TPR 0.01 | 0.9686283710333982 | 0.9686283710333982 | да |
| d2u rule_s reflection_np TPR 0.01 | 0.04520833333333333 | 0.04520833333333333 | да |
| d2u rule_s pulse_feint TPR 0.01 | 0.020972222222222222 | 0.020972222222222222 | да |
| d2u rule_s slow_http TPR 0.01 | 0.9401514644931984 | 0.9401514644931984 | да |
| d2u rule_s fpr_at_fpr1 | 0.0419373328238441 | 0.0419373328238441 | да |
| d2u rule_s DDoS:syn TPR 0.001 | None | None | да |
| d2u rule_s DDoS:syn_spoof TPR 0.001 | None | None | да |
| d2u rule_s DDoS:udp TPR 0.001 | None | None | да |
| d2u rule_s DDoS:udp_fixed TPR 0.001 | None | None | да |
| d2u rule_s DDoS:icmp TPR 0.001 | None | None | да |
| d2u rule_s DDoS:http_flood TPR 0.001 | None | None | да |
| d2u rule_s DDoS:slow_http TPR 0.001 | 0.9401514644931984 | 0.9401514644931984 | да |
| d2u rule_s DDoS:pulse TPR 0.001 | None | None | да |
| d2u rule_s DDoS:reflection TPR 0.001 | None | None | да |
| d2u rule_s FlowTableSaturation:burst TPR 0.001 | None | None | да |
| d2u rule_s FlowTableSaturation:keepalive TPR 0.001 | None | None | да |
| d2u rule_s ControlPlaneFlood:unknown_dst TPR 0.001 | None | None | да |
| d2u rule_s ControlPlaneFlood:arp TPR 0.001 | None | None | да |
| d2u rule_s PolicyViolation:acl_bypass TPR 0.001 | None | None | да |
| d2u rule_s PolicyViolation:rewrite_tunnel TPR 0.001 | None | None | да |
| d2u rule_s PolicyViolation:acl_tamper TPR 0.001 | None | None | да |
| d2u rule_s PolicyViolation:mirror TPR 0.001 | None | None | да |
| d2u rule_s PolicyViolation:hijack TPR 0.001 | None | None | да |
| d2u rule_s PolicyViolation:blackhole TPR 0.001 | None | None | да |
| d2u rule_s DDoS:slow_post TPR 0.001 | 0.9896951601417863 | 0.9896951601417863 | да |
| d2u rule_s DDoS:slow_read TPR 0.001 | 0.9686283710333982 | 0.9686283710333982 | да |
| d2u rule_s DDoS:reflection_np TPR 0.001 | 0.04520833333333333 | 0.04520833333333333 | да |
| d2u rule_s DDoS:pulse_feint TPR 0.001 | 0.020972222222222222 | 0.020972222222222222 | да |
| d2u rule_s slow_post TPR 0.001 | 0.9896951601417863 | 0.9896951601417863 | да |
| d2u rule_s slow_read TPR 0.001 | 0.9686283710333982 | 0.9686283710333982 | да |
| d2u rule_s reflection_np TPR 0.001 | 0.04520833333333333 | 0.04520833333333333 | да |
| d2u rule_s pulse_feint TPR 0.001 | 0.020972222222222222 | 0.020972222222222222 | да |
| d2u rule_s slow_http TPR 0.001 | 0.9401514644931984 | 0.9401514644931984 | да |
| d2u rule_s fpr_at_fpr0.1 | 0.0419373328238441 | 0.0419373328238441 | да |
| d2u rule_s flash alarms flash_crowd | 0.08106026992050287 | 0.08106026992050287 | да |
| d2u rule_refl DDoS:syn TPR 0.01 | None | None | да |
| d2u rule_refl DDoS:syn_spoof TPR 0.01 | None | None | да |
| d2u rule_refl DDoS:udp TPR 0.01 | None | None | да |
| d2u rule_refl DDoS:udp_fixed TPR 0.01 | None | None | да |
| d2u rule_refl DDoS:icmp TPR 0.01 | None | None | да |
| d2u rule_refl DDoS:http_flood TPR 0.01 | None | None | да |
| d2u rule_refl DDoS:slow_http TPR 0.01 | 0.0 | 0.0 | да |
| d2u rule_refl DDoS:pulse TPR 0.01 | None | None | да |
| d2u rule_refl DDoS:reflection TPR 0.01 | None | None | да |
| d2u rule_refl FlowTableSaturation:burst TPR 0.01 | None | None | да |
| d2u rule_refl FlowTableSaturation:keepalive TPR 0.01 | None | None | да |
| d2u rule_refl ControlPlaneFlood:unknown_dst TPR 0.01 | None | None | да |
| d2u rule_refl ControlPlaneFlood:arp TPR 0.01 | None | None | да |
| d2u rule_refl PolicyViolation:acl_bypass TPR 0.01 | None | None | да |
| d2u rule_refl PolicyViolation:rewrite_tunnel TPR 0.01 | None | None | да |
| d2u rule_refl PolicyViolation:acl_tamper TPR 0.01 | None | None | да |
| d2u rule_refl PolicyViolation:mirror TPR 0.01 | None | None | да |
| d2u rule_refl PolicyViolation:hijack TPR 0.01 | None | None | да |
| d2u rule_refl PolicyViolation:blackhole TPR 0.01 | None | None | да |
| d2u rule_refl DDoS:slow_post TPR 0.01 | 0.0 | 0.0 | да |
| d2u rule_refl DDoS:slow_read TPR 0.01 | 0.0 | 0.0 | да |
| d2u rule_refl DDoS:reflection_np TPR 0.01 | 0.9990313471690863 | 0.9990313471690863 | да |
| d2u rule_refl DDoS:pulse_feint TPR 0.01 | 0.0 | 0.0 | да |
| d2u rule_refl slow_post TPR 0.01 | 0.0 | 0.0 | да |
| d2u rule_refl slow_read TPR 0.01 | 0.0 | 0.0 | да |
| d2u rule_refl reflection_np TPR 0.01 | 0.9990313471690863 | 0.9990313471690863 | да |
| d2u rule_refl pulse_feint TPR 0.01 | 0.0 | 0.0 | да |
| d2u rule_refl slow_http TPR 0.01 | 0.0 | 0.0 | да |
| d2u rule_refl fpr_at_fpr1 | 9.552923194497516e-05 | 9.552923194497516e-05 | да |
| d2u rule_refl DDoS:syn TPR 0.001 | None | None | да |
| d2u rule_refl DDoS:syn_spoof TPR 0.001 | None | None | да |
| d2u rule_refl DDoS:udp TPR 0.001 | None | None | да |
| d2u rule_refl DDoS:udp_fixed TPR 0.001 | None | None | да |
| d2u rule_refl DDoS:icmp TPR 0.001 | None | None | да |
| d2u rule_refl DDoS:http_flood TPR 0.001 | None | None | да |
| d2u rule_refl DDoS:slow_http TPR 0.001 | 0.0 | 0.0 | да |
| d2u rule_refl DDoS:pulse TPR 0.001 | None | None | да |
| d2u rule_refl DDoS:reflection TPR 0.001 | None | None | да |
| d2u rule_refl FlowTableSaturation:burst TPR 0.001 | None | None | да |
| d2u rule_refl FlowTableSaturation:keepalive TPR 0.001 | None | None | да |
| d2u rule_refl ControlPlaneFlood:unknown_dst TPR 0.001 | None | None | да |
| d2u rule_refl ControlPlaneFlood:arp TPR 0.001 | None | None | да |
| d2u rule_refl PolicyViolation:acl_bypass TPR 0.001 | None | None | да |
| d2u rule_refl PolicyViolation:rewrite_tunnel TPR 0.001 | None | None | да |
| d2u rule_refl PolicyViolation:acl_tamper TPR 0.001 | None | None | да |
| d2u rule_refl PolicyViolation:mirror TPR 0.001 | None | None | да |
| d2u rule_refl PolicyViolation:hijack TPR 0.001 | None | None | да |
| d2u rule_refl PolicyViolation:blackhole TPR 0.001 | None | None | да |
| d2u rule_refl DDoS:slow_post TPR 0.001 | 0.0 | 0.0 | да |
| d2u rule_refl DDoS:slow_read TPR 0.001 | 0.0 | 0.0 | да |
| d2u rule_refl DDoS:reflection_np TPR 0.001 | 0.9990313471690863 | 0.9990313471690863 | да |
| d2u rule_refl DDoS:pulse_feint TPR 0.001 | 0.0 | 0.0 | да |
| d2u rule_refl slow_post TPR 0.001 | 0.0 | 0.0 | да |
| d2u rule_refl slow_read TPR 0.001 | 0.0 | 0.0 | да |
| d2u rule_refl reflection_np TPR 0.001 | 0.9990313471690863 | 0.9990313471690863 | да |
| d2u rule_refl pulse_feint TPR 0.001 | 0.0 | 0.0 | да |
| d2u rule_refl slow_http TPR 0.001 | 0.0 | 0.0 | да |
| d2u rule_refl fpr_at_fpr0.1 | 9.552923194497516e-05 | 9.552923194497516e-05 | да |
| d2u rule_refl flash alarms flash_crowd | 0.0 | 0.0 | да |
| flash rule_s: window ends | True | True | да |
| flash rule_s: p_0 = 1 - score | True | True | да |
| flash rule_refl: window ends | True | True | да |
| flash rule_refl: p_0 = 1 - score | True | True | да |
| flash rule_s from host values | True | True | да |
| flash rule_s DDoS:syn TPR 0.01 | None | None | да |
| flash rule_s DDoS:syn_spoof TPR 0.01 | None | None | да |
| flash rule_s DDoS:udp TPR 0.01 | None | None | да |
| flash rule_s DDoS:udp_fixed TPR 0.01 | None | None | да |
| flash rule_s DDoS:icmp TPR 0.01 | None | None | да |
| flash rule_s DDoS:http_flood TPR 0.01 | 0.4403170641523387 | 0.4403170641523387 | да |
| flash rule_s DDoS:slow_http TPR 0.01 | 0.9853841416874826 | 0.9853841416874826 | да |
| flash rule_s DDoS:pulse TPR 0.01 | None | None | да |
| flash rule_s DDoS:reflection TPR 0.01 | None | None | да |
| flash rule_s FlowTableSaturation:burst TPR 0.01 | None | None | да |
| flash rule_s FlowTableSaturation:keepalive TPR 0.01 | None | None | да |
| flash rule_s ControlPlaneFlood:unknown_dst TPR 0.01 | None | None | да |
| flash rule_s ControlPlaneFlood:arp TPR 0.01 | None | None | да |
| flash rule_s PolicyViolation:acl_bypass TPR 0.01 | None | None | да |
| flash rule_s PolicyViolation:rewrite_tunnel TPR 0.01 | None | None | да |
| flash rule_s PolicyViolation:acl_tamper TPR 0.01 | None | None | да |
| flash rule_s PolicyViolation:mirror TPR 0.01 | None | None | да |
| flash rule_s PolicyViolation:hijack TPR 0.01 | None | None | да |
| flash rule_s PolicyViolation:blackhole TPR 0.01 | None | None | да |
| flash rule_s DDoS:slow_post TPR 0.01 | 0.9933715827088537 | 0.9933715827088537 | да |
| flash rule_s DDoS:slow_read TPR 0.01 | 0.9886466426997313 | 0.9886466426997313 | да |
| flash rule_s DDoS:reflection_np TPR 0.01 | 0.1489121908453304 | 0.1489121908453304 | да |
| flash rule_s DDoS:pulse_feint TPR 0.01 | 0.163125 | 0.163125 | да |
| flash rule_s slow_http TPR 0.01 | 0.9853841416874826 | 0.9853841416874826 | да |
| flash rule_s http_flood TPR 0.01 | 0.4403170641523387 | 0.4403170641523387 | да |
| flash rule_s slow_post TPR 0.01 | 0.9933715827088537 | 0.9933715827088537 | да |
| flash rule_s slow_read TPR 0.01 | 0.9886466426997313 | 0.9886466426997313 | да |
| flash rule_s reflection_np TPR 0.01 | 0.1489121908453304 | 0.1489121908453304 | да |
| flash rule_s pulse_feint TPR 0.01 | 0.163125 | 0.163125 | да |
| flash rule_s fpr_at_fpr1 | 0.17584152912268733 | 0.17584152912268733 | да |
| flash rule_s DDoS:syn TPR 0.001 | None | None | да |
| flash rule_s DDoS:syn_spoof TPR 0.001 | None | None | да |
| flash rule_s DDoS:udp TPR 0.001 | None | None | да |
| flash rule_s DDoS:udp_fixed TPR 0.001 | None | None | да |
| flash rule_s DDoS:icmp TPR 0.001 | None | None | да |
| flash rule_s DDoS:http_flood TPR 0.001 | 0.4403170641523387 | 0.4403170641523387 | да |
| flash rule_s DDoS:slow_http TPR 0.001 | 0.9853841416874826 | 0.9853841416874826 | да |
| flash rule_s DDoS:pulse TPR 0.001 | None | None | да |
| flash rule_s DDoS:reflection TPR 0.001 | None | None | да |
| flash rule_s FlowTableSaturation:burst TPR 0.001 | None | None | да |
| flash rule_s FlowTableSaturation:keepalive TPR 0.001 | None | None | да |
| flash rule_s ControlPlaneFlood:unknown_dst TPR 0.001 | None | None | да |
| flash rule_s ControlPlaneFlood:arp TPR 0.001 | None | None | да |
| flash rule_s PolicyViolation:acl_bypass TPR 0.001 | None | None | да |
| flash rule_s PolicyViolation:rewrite_tunnel TPR 0.001 | None | None | да |
| flash rule_s PolicyViolation:acl_tamper TPR 0.001 | None | None | да |
| flash rule_s PolicyViolation:mirror TPR 0.001 | None | None | да |
| flash rule_s PolicyViolation:hijack TPR 0.001 | None | None | да |
| flash rule_s PolicyViolation:blackhole TPR 0.001 | None | None | да |
| flash rule_s DDoS:slow_post TPR 0.001 | 0.9933715827088537 | 0.9933715827088537 | да |
| flash rule_s DDoS:slow_read TPR 0.001 | 0.9886466426997313 | 0.9886466426997313 | да |
| flash rule_s DDoS:reflection_np TPR 0.001 | 0.1489121908453304 | 0.1489121908453304 | да |
| flash rule_s DDoS:pulse_feint TPR 0.001 | 0.163125 | 0.163125 | да |
| flash rule_s slow_http TPR 0.001 | 0.9853841416874826 | 0.9853841416874826 | да |
| flash rule_s http_flood TPR 0.001 | 0.4403170641523387 | 0.4403170641523387 | да |
| flash rule_s slow_post TPR 0.001 | 0.9933715827088537 | 0.9933715827088537 | да |
| flash rule_s slow_read TPR 0.001 | 0.9886466426997313 | 0.9886466426997313 | да |
| flash rule_s reflection_np TPR 0.001 | 0.1489121908453304 | 0.1489121908453304 | да |
| flash rule_s pulse_feint TPR 0.001 | 0.163125 | 0.163125 | да |
| flash rule_s fpr_at_fpr0.1 | 0.17584152912268733 | 0.17584152912268733 | да |
| flash rule_s flash alarms flash_crowd | 0.27437384451839525 | 0.27437384451839525 | да |
| flash rule_s flash alarms flash_half | 0.19114981974486966 | 0.19114981974486966 | да |
| flash rule_s flash alarms both | 0.2327503389861687 | 0.2327503389861687 | да |
| flash rule_refl DDoS:syn TPR 0.01 | None | None | да |
| flash rule_refl DDoS:syn_spoof TPR 0.01 | None | None | да |
| flash rule_refl DDoS:udp TPR 0.01 | None | None | да |
| flash rule_refl DDoS:udp_fixed TPR 0.01 | None | None | да |
| flash rule_refl DDoS:icmp TPR 0.01 | None | None | да |
| flash rule_refl DDoS:http_flood TPR 0.01 | 0.0 | 0.0 | да |
| flash rule_refl DDoS:slow_http TPR 0.01 | 0.0 | 0.0 | да |
| flash rule_refl DDoS:pulse TPR 0.01 | None | None | да |
| flash rule_refl DDoS:reflection TPR 0.01 | None | None | да |
| flash rule_refl FlowTableSaturation:burst TPR 0.01 | None | None | да |
| flash rule_refl FlowTableSaturation:keepalive TPR 0.01 | None | None | да |
| flash rule_refl ControlPlaneFlood:unknown_dst TPR 0.01 | None | None | да |
| flash rule_refl ControlPlaneFlood:arp TPR 0.01 | None | None | да |
| flash rule_refl PolicyViolation:acl_bypass TPR 0.01 | None | None | да |
| flash rule_refl PolicyViolation:rewrite_tunnel TPR 0.01 | None | None | да |
| flash rule_refl PolicyViolation:acl_tamper TPR 0.01 | None | None | да |
| flash rule_refl PolicyViolation:mirror TPR 0.01 | None | None | да |
| flash rule_refl PolicyViolation:hijack TPR 0.01 | None | None | да |
| flash rule_refl PolicyViolation:blackhole TPR 0.01 | None | None | да |
| flash rule_refl DDoS:slow_post TPR 0.01 | 0.0 | 0.0 | да |
| flash rule_refl DDoS:slow_read TPR 0.01 | 0.0 | 0.0 | да |
| flash rule_refl DDoS:reflection_np TPR 0.01 | 0.999031006224041 | 0.999031006224041 | да |
| flash rule_refl DDoS:pulse_feint TPR 0.01 | 0.0 | 0.0 | да |
| flash rule_refl slow_http TPR 0.01 | 0.0 | 0.0 | да |
| flash rule_refl http_flood TPR 0.01 | 0.0 | 0.0 | да |
| flash rule_refl slow_post TPR 0.01 | 0.0 | 0.0 | да |
| flash rule_refl slow_read TPR 0.01 | 0.0 | 0.0 | да |
| flash rule_refl reflection_np TPR 0.01 | 0.999031006224041 | 0.999031006224041 | да |
| flash rule_refl pulse_feint TPR 0.01 | 0.0 | 0.0 | да |
| flash rule_refl fpr_at_fpr1 | 8.843240921465704e-05 | 8.843240921465704e-05 | да |
| flash rule_refl DDoS:syn TPR 0.001 | None | None | да |
| flash rule_refl DDoS:syn_spoof TPR 0.001 | None | None | да |
| flash rule_refl DDoS:udp TPR 0.001 | None | None | да |
| flash rule_refl DDoS:udp_fixed TPR 0.001 | None | None | да |
| flash rule_refl DDoS:icmp TPR 0.001 | None | None | да |
| flash rule_refl DDoS:http_flood TPR 0.001 | 0.0 | 0.0 | да |
| flash rule_refl DDoS:slow_http TPR 0.001 | 0.0 | 0.0 | да |
| flash rule_refl DDoS:pulse TPR 0.001 | None | None | да |
| flash rule_refl DDoS:reflection TPR 0.001 | None | None | да |
| flash rule_refl FlowTableSaturation:burst TPR 0.001 | None | None | да |
| flash rule_refl FlowTableSaturation:keepalive TPR 0.001 | None | None | да |
| flash rule_refl ControlPlaneFlood:unknown_dst TPR 0.001 | None | None | да |
| flash rule_refl ControlPlaneFlood:arp TPR 0.001 | None | None | да |
| flash rule_refl PolicyViolation:acl_bypass TPR 0.001 | None | None | да |
| flash rule_refl PolicyViolation:rewrite_tunnel TPR 0.001 | None | None | да |
| flash rule_refl PolicyViolation:acl_tamper TPR 0.001 | None | None | да |
| flash rule_refl PolicyViolation:mirror TPR 0.001 | None | None | да |
| flash rule_refl PolicyViolation:hijack TPR 0.001 | None | None | да |
| flash rule_refl PolicyViolation:blackhole TPR 0.001 | None | None | да |
| flash rule_refl DDoS:slow_post TPR 0.001 | 0.0 | 0.0 | да |
| flash rule_refl DDoS:slow_read TPR 0.001 | 0.0 | 0.0 | да |
| flash rule_refl DDoS:reflection_np TPR 0.001 | 0.999031006224041 | 0.999031006224041 | да |
| flash rule_refl DDoS:pulse_feint TPR 0.001 | 0.0 | 0.0 | да |
| flash rule_refl slow_http TPR 0.001 | 0.0 | 0.0 | да |
| flash rule_refl http_flood TPR 0.001 | 0.0 | 0.0 | да |
| flash rule_refl slow_post TPR 0.001 | 0.0 | 0.0 | да |
| flash rule_refl slow_read TPR 0.001 | 0.0 | 0.0 | да |
| flash rule_refl reflection_np TPR 0.001 | 0.999031006224041 | 0.999031006224041 | да |
| flash rule_refl pulse_feint TPR 0.001 | 0.0 | 0.0 | да |
| flash rule_refl fpr_at_fpr0.1 | 8.843240921465704e-05 | 8.843240921465704e-05 | да |
| flash rule_refl flash alarms flash_crowd | 0.0 | 0.0 | да |
| flash rule_refl flash alarms flash_half | 0.0 | 0.0 | да |
| flash rule_refl flash alarms both | 0.0 | 0.0 | да |
| random rule_s: window ends | True | True | да |
| random rule_s: p_0 = 1 - score | True | True | да |
| random rule_refl: window ends | True | True | да |
| random rule_refl: p_0 = 1 - score | True | True | да |
| random rule_s_val: window ends | True | True | да |
| random rule_s_val: p_0 = 1 - score | True | True | да |
| random rule_s from host values | True | True | да |
| random rule_s slow_http TPR 0.01 | 0.990429127023142 | 0.990429127023142 | да |
| random rule_s slow_post TPR 0.01 | 0.9927212554860344 | 0.9927212554860344 | да |
| random rule_s slow_read TPR 0.01 | 0.9985253029882505 | 0.9985253029882505 | да |
| random rule_s http_flood TPR 0.01 | 0.4454981570068404 | 0.4454981570068404 | да |
| random rule_s reflection_np TPR 0.01 | 0.1724107719638243 | 0.1724107719638243 | да |
| random rule_s pulse_feint TPR 0.01 | 0.17359375 | 0.17359375 | да |
| random rule_s mimic_flood TPR 0.01 | 0.9319488610929224 | 0.9319488610929224 | да |
| random rule_s fpr_at_fpr1 | 0.23060144545426348 | 0.23060144545426348 | да |
| random rule_s slow_http TPR 0.001 | 0.990429127023142 | 0.990429127023142 | да |
| random rule_s slow_post TPR 0.001 | 0.9927212554860344 | 0.9927212554860344 | да |
| random rule_s slow_read TPR 0.001 | 0.9985253029882505 | 0.9985253029882505 | да |
| random rule_s http_flood TPR 0.001 | 0.4454981570068404 | 0.4454981570068404 | да |
| random rule_s reflection_np TPR 0.001 | 0.1724107719638243 | 0.1724107719638243 | да |
| random rule_s pulse_feint TPR 0.001 | 0.17359375 | 0.17359375 | да |
| random rule_s mimic_flood TPR 0.001 | 0.9319488610929224 | 0.9319488610929224 | да |
| random rule_s fpr_at_fpr0.1 | 0.23060144545426348 | 0.23060144545426348 | да |
| random rule_s flash alarms flash_crowd | 0.21237088683098002 | 0.21237088683098002 | да |
| random rule_s flash alarms flash_half | 0.1981499903077513 | 0.1981499903077513 | да |
| random rule_s flash alarms flash_sessions | 0.9570818020322963 | 0.9570818020322963 | да |
| random rule_s flash alarms all | 0.4558289469091274 | 0.4558289469091274 | да |
| random rule_refl slow_http TPR 0.01 | 0.0 | 0.0 | да |
| random rule_refl slow_post TPR 0.01 | 0.0 | 0.0 | да |
| random rule_refl slow_read TPR 0.01 | 0.0 | 0.0 | да |
| random rule_refl http_flood TPR 0.01 | 0.0 | 0.0 | да |
| random rule_refl reflection_np TPR 0.01 | 0.9992908744232106 | 0.9992908744232106 | да |
| random rule_refl pulse_feint TPR 0.01 | 0.0 | 0.0 | да |
| random rule_refl mimic_flood TPR 0.01 | 0.0 | 0.0 | да |
| random rule_refl fpr_at_fpr1 | 7.320326312850896e-05 | 7.320326312850896e-05 | да |
| random rule_refl slow_http TPR 0.001 | 0.0 | 0.0 | да |
| random rule_refl slow_post TPR 0.001 | 0.0 | 0.0 | да |
| random rule_refl slow_read TPR 0.001 | 0.0 | 0.0 | да |
| random rule_refl http_flood TPR 0.001 | 0.0 | 0.0 | да |
| random rule_refl reflection_np TPR 0.001 | 0.9992908744232106 | 0.9992908744232106 | да |
| random rule_refl pulse_feint TPR 0.001 | 0.0 | 0.0 | да |
| random rule_refl mimic_flood TPR 0.001 | 0.0 | 0.0 | да |
| random rule_refl fpr_at_fpr0.1 | 7.320326312850896e-05 | 7.320326312850896e-05 | да |
| random rule_refl flash alarms flash_crowd | 0.0 | 0.0 | да |
| random rule_refl flash alarms flash_half | 0.0 | 0.0 | да |
| random rule_refl flash alarms flash_sessions | 0.0 | 0.0 | да |
| random rule_refl flash alarms all | 0.0 | 0.0 | да |
| random rule_s_val slow_http TPR 0.01 | 0.26120681405541674 | 0.26120681405541674 | да |
| random rule_s_val slow_post TPR 0.01 | 0.4665715009760454 | 0.4665715009760454 | да |
| random rule_s_val slow_read TPR 0.01 | 0.5048881454340143 | 0.5048881454340143 | да |
| random rule_s_val http_flood TPR 0.01 | 0.0 | 0.0 | да |
| random rule_s_val reflection_np TPR 0.01 | 0.0 | 0.0 | да |
| random rule_s_val pulse_feint TPR 0.01 | 0.0 | 0.0 | да |
| random rule_s_val mimic_flood TPR 0.01 | 0.007041273802921057 | 0.007041273802921057 | да |
| random rule_s_val slow_http TPR 0.001 | 0.26120681405541674 | 0.26120681405541674 | да |
| random rule_s_val slow_post TPR 0.001 | 0.4665715009760454 | 0.4665715009760454 | да |
| random rule_s_val slow_read TPR 0.001 | 0.5048881454340143 | 0.5048881454340143 | да |
| random rule_s_val http_flood TPR 0.001 | 0.0 | 0.0 | да |
| random rule_s_val reflection_np TPR 0.001 | 0.0 | 0.0 | да |
| random rule_s_val pulse_feint TPR 0.001 | 0.0 | 0.0 | да |
| random rule_s_val mimic_flood TPR 0.001 | 0.007041273802921057 | 0.007041273802921057 | да |
| random rule_s_val slow_http TPR matched | 0.26120681405541674 | 0.26120681405541674 | да |
| random rule_s_val slow_post TPR matched | 0.4665715009760454 | 0.4665715009760454 | да |
| random rule_s_val slow_read TPR matched | 0.5048881454340143 | 0.5048881454340143 | да |
| random rule_s_val http_flood TPR matched | 0.0 | 0.0 | да |
| random rule_s_val reflection_np TPR matched | 0.0 | 0.0 | да |
| random rule_s_val pulse_feint TPR matched | 0.0 | 0.0 | да |
| random rule_s_val mimic_flood TPR matched | 0.007041273802921057 | 0.007041273802921057 | да |
| random rule_s_val flash alarms flash_crowd | 0.0 | 0.0 | да |
| random rule_s_val flash alarms flash_half | 0.0 | 0.0 | да |
| random rule_s_val flash alarms flash_sessions | 0.010158329866888518 | 0.010158329866888518 | да |
| random rule_s_val flash alarms all | 0.0033876228327543606 | 0.0033876228327543606 | да |
| d2s rule_s: window ends | True | True | да |
| d2s rule_s: p_0 = 1 - score | True | True | да |
| d2s rule_refl: window ends | True | True | да |
| d2s rule_refl: p_0 = 1 - score | True | True | да |
| d2s rule_s from host values | True | True | да |
| d2s rule_s DDoS:syn TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s DDoS:syn_spoof TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s DDoS:udp TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s DDoS:udp_fixed TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s DDoS:icmp TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s DDoS:http_flood TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s DDoS:slow_http TPR 0.01 | 0.9849716796248892 | 0.9849716796248892 | да |
| d2s rule_s DDoS:pulse TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s DDoS:reflection TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s FlowTableSaturation:burst TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s FlowTableSaturation:keepalive TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s ControlPlaneFlood:unknown_dst TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s ControlPlaneFlood:arp TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s PolicyViolation:acl_bypass TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s PolicyViolation:rewrite_tunnel TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s PolicyViolation:acl_tamper TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s PolicyViolation:mirror TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s PolicyViolation:hijack TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s PolicyViolation:blackhole TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s DDoS:slow_post TPR 0.01 | None | None | да |
| d2s rule_s DDoS:slow_read TPR 0.01 | None | None | да |
| d2s rule_s DDoS:reflection_np TPR 0.01 | None | None | да |
| d2s rule_s DDoS:pulse_feint TPR 0.01 | None | None | да |
| d2s rule_s slow_http TPR 0.01 | 0.9849716796248892 | 0.9849716796248892 | да |
| d2s rule_s http_flood TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s floods TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s reflection TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s pulse TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_s fpr_at_fpr1 | 5.755130699018175e-05 | 5.755130699018175e-05 | да |
| d2s rule_s DDoS:syn TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s DDoS:syn_spoof TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s DDoS:udp TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s DDoS:udp_fixed TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s DDoS:icmp TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s DDoS:http_flood TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s DDoS:slow_http TPR 0.001 | 0.9849716796248892 | 0.9849716796248892 | да |
| d2s rule_s DDoS:pulse TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s DDoS:reflection TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s FlowTableSaturation:burst TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s FlowTableSaturation:keepalive TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s ControlPlaneFlood:unknown_dst TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s ControlPlaneFlood:arp TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s PolicyViolation:acl_bypass TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s PolicyViolation:rewrite_tunnel TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s PolicyViolation:acl_tamper TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s PolicyViolation:mirror TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s PolicyViolation:hijack TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s PolicyViolation:blackhole TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s DDoS:slow_post TPR 0.001 | None | None | да |
| d2s rule_s DDoS:slow_read TPR 0.001 | None | None | да |
| d2s rule_s DDoS:reflection_np TPR 0.001 | None | None | да |
| d2s rule_s DDoS:pulse_feint TPR 0.001 | None | None | да |
| d2s rule_s slow_http TPR 0.001 | 0.9849716796248892 | 0.9849716796248892 | да |
| d2s rule_s http_flood TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s floods TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s reflection TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s pulse TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_s fpr_at_fpr0.1 | 5.755130699018175e-05 | 5.755130699018175e-05 | да |
| d2s rule_refl DDoS:syn TPR 0.01 | 0.06676374432892505 | 0.06676374432892505 | да |
| d2s rule_refl DDoS:syn_spoof TPR 0.01 | 0.17106397971996923 | 0.17106397971996923 | да |
| d2s rule_refl DDoS:udp TPR 0.01 | 0.9991666666666666 | 0.9991666666666666 | да |
| d2s rule_refl DDoS:udp_fixed TPR 0.01 | 0.9966831140350877 | 0.9966831140350877 | да |
| d2s rule_refl DDoS:icmp TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_refl DDoS:http_flood TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_refl DDoS:slow_http TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_refl DDoS:pulse TPR 0.01 | 0.17855837287415818 | 0.17855837287415818 | да |
| d2s rule_refl DDoS:reflection TPR 0.01 | 0.997376275080305 | 0.997376275080305 | да |
| d2s rule_refl FlowTableSaturation:burst TPR 0.01 | 0.001638216413006765 | 0.001638216413006765 | да |
| d2s rule_refl FlowTableSaturation:keepalive TPR 0.01 | 0.9982628642945269 | 0.9982628642945269 | да |
| d2s rule_refl ControlPlaneFlood:unknown_dst TPR 0.01 | 0.016030533426724912 | 0.016030533426724912 | да |
| d2s rule_refl ControlPlaneFlood:arp TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_refl PolicyViolation:acl_bypass TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_refl PolicyViolation:rewrite_tunnel TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_refl PolicyViolation:acl_tamper TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_refl PolicyViolation:mirror TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_refl PolicyViolation:hijack TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_refl PolicyViolation:blackhole TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_refl DDoS:slow_post TPR 0.01 | None | None | да |
| d2s rule_refl DDoS:slow_read TPR 0.01 | None | None | да |
| d2s rule_refl DDoS:reflection_np TPR 0.01 | None | None | да |
| d2s rule_refl DDoS:pulse_feint TPR 0.01 | None | None | да |
| d2s rule_refl slow_http TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_refl http_flood TPR 0.01 | 0.0 | 0.0 | да |
| d2s rule_refl floods TPR 0.01 | 0.355654435879506 | 0.355654435879506 | да |
| d2s rule_refl reflection TPR 0.01 | 0.997376275080305 | 0.997376275080305 | да |
| d2s rule_refl pulse TPR 0.01 | 0.17855837287415818 | 0.17855837287415818 | да |
| d2s rule_refl fpr_at_fpr1 | 0.0007711875136684354 | 0.0007711875136684354 | да |
| d2s rule_refl DDoS:syn TPR 0.001 | 0.06676374432892505 | 0.06676374432892505 | да |
| d2s rule_refl DDoS:syn_spoof TPR 0.001 | 0.17106397971996923 | 0.17106397971996923 | да |
| d2s rule_refl DDoS:udp TPR 0.001 | 0.9991666666666666 | 0.9991666666666666 | да |
| d2s rule_refl DDoS:udp_fixed TPR 0.001 | 0.9966831140350877 | 0.9966831140350877 | да |
| d2s rule_refl DDoS:icmp TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_refl DDoS:http_flood TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_refl DDoS:slow_http TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_refl DDoS:pulse TPR 0.001 | 0.17855837287415818 | 0.17855837287415818 | да |
| d2s rule_refl DDoS:reflection TPR 0.001 | 0.997376275080305 | 0.997376275080305 | да |
| d2s rule_refl FlowTableSaturation:burst TPR 0.001 | 0.001638216413006765 | 0.001638216413006765 | да |
| d2s rule_refl FlowTableSaturation:keepalive TPR 0.001 | 0.9982628642945269 | 0.9982628642945269 | да |
| d2s rule_refl ControlPlaneFlood:unknown_dst TPR 0.001 | 0.016030533426724912 | 0.016030533426724912 | да |
| d2s rule_refl ControlPlaneFlood:arp TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_refl PolicyViolation:acl_bypass TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_refl PolicyViolation:rewrite_tunnel TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_refl PolicyViolation:acl_tamper TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_refl PolicyViolation:mirror TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_refl PolicyViolation:hijack TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_refl PolicyViolation:blackhole TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_refl DDoS:slow_post TPR 0.001 | None | None | да |
| d2s rule_refl DDoS:slow_read TPR 0.001 | None | None | да |
| d2s rule_refl DDoS:reflection_np TPR 0.001 | None | None | да |
| d2s rule_refl DDoS:pulse_feint TPR 0.001 | None | None | да |
| d2s rule_refl slow_http TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_refl http_flood TPR 0.001 | 0.0 | 0.0 | да |
| d2s rule_refl floods TPR 0.001 | 0.355654435879506 | 0.355654435879506 | да |
| d2s rule_refl reflection TPR 0.001 | 0.997376275080305 | 0.997376275080305 | да |
| d2s rule_refl pulse TPR 0.001 | 0.17855837287415818 | 0.17855837287415818 | да |
| d2s rule_refl fpr_at_fpr0.1 | 0.0007711875136684354 | 0.0007711875136684354 | да |


---
Код: d2posthoc1 (4271682107f4); режим main; 2026-11-13 17:28:57 +0500; входов со сверкой sha256: 555 (список — `summary.json`, `meta.inputs`).
