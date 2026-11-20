# Post hoc, волна 2, пункт 7m

Описательно (post hoc): точечное значение и двусторонний 95 % интервал; все значения, разности и все seed — в `summary.json`. Доля окон выше порога при FPR 1 % (пороги — по валидации данных разработки).

## Калибровка по паре r1701, r1702; оценка на 8 прогонах

Схема основной пары [П] 7: интервал — бутстреп по прогонам оценки и seed с пересчётом порога на выборке повтора (пара калибровки с возвращением); «фикс.» — порог пары без пересчёта.

| Модель | Строка | FPR | Мера | Значение | 95 % интервал | фикс. |
|---|---|---|---|---|---|---|
| dtcatgard_S | renormalised | fpr1 | DDoS:syn | 70.4 | [48.0; 89.5] | [48.4; 89.1] |
| dtcatgard_S | renormalised | fpr1 | DDoS:syn_spoof | 68.9 | [45.8; 91.7] | [45.3; 90.2] |
| dtcatgard_S | renormalised | fpr1 | DDoS:udp | 81.4 | [58.3; 98.2] | [59.0; 98.4] |
| dtcatgard_S | renormalised | fpr1 | DDoS:udp_fixed | 84.7 | [61.3; 97.5] | [64.9; 97.7] |
| dtcatgard_S | renormalised | fpr1 | DDoS:icmp | 67.4 | [44.3; 89.6] | [43.6; 88.3] |
| dtcatgard_S | renormalised | fpr1 | DDoS:http_flood | 82.4 | [60.6; 99.7] | [58.7; 99.7] |
| dtcatgard_S | renormalised | fpr1 | DDoS:slow_http | 89.5 | [69.5; 99.7] | [69.5; 99.7] |
| dtcatgard_S | renormalised | fpr1 | DDoS:pulse | 23.2 | [9.0; 43.2] | [8.6; 40.6] |
| dtcatgard_S | renormalised | fpr1 | DDoS:reflection | 89.2 | [69.2; 99.7] | [69.2; 99.7] |
| dtcatgard_S | renormalised | fpr1 | FlowTableSaturation:burst | 57.8 | [35.0; 80.2] | [34.9; 78.7] |
| dtcatgard_S | renormalised | fpr1 | FlowTableSaturation:keepalive | 78.7 | [54.0; 98.1] | [53.9; 98.1] |
| dtcatgard_S | renormalised | fpr1 | ControlPlaneFlood:unknown_dst | 38.3 | [16.7; 64.9] | [16.1; 63.5] |
| dtcatgard_S | renormalised | fpr1 | ControlPlaneFlood:arp | 32.9 | [12.3; 59.4] | [11.8; 57.0] |
| dtcatgard_S | renormalised | fpr1 | PolicyViolation:acl_bypass | 56.4 | [23.0; 85.4] | [27.8; 85.2] |
| dtcatgard_S | renormalised | fpr1 | PolicyViolation:rewrite_tunnel | 51.9 | [19.8; 79.3] | [21.8; 79.0] |
| dtcatgard_S | renormalised | fpr1 | PolicyViolation:acl_tamper | 53.6 | [19.9; 79.1] | [24.6; 79.0] |
| dtcatgard_S | renormalised | fpr1 | PolicyViolation:mirror | 56.7 | [19.9; 85.5] | [27.9; 86.1] |
| dtcatgard_S | renormalised | fpr1 | PolicyViolation:hijack | 57.8 | [24.4; 87.1] | [29.0; 87.3] |
| dtcatgard_S | renormalised | fpr1 | PolicyViolation:blackhole | 49.4 | [19.5; 78.1] | [20.2; 77.9] |
| dtcatgard_S | renormalised | fpr1 | slow_http | 89.5 | [69.5; 99.7] | [69.5; 99.7] |
| dtcatgard_S | renormalised | fpr1 | http_flood | 82.4 | [60.7; 99.7] | [60.3; 99.8] |
| dtcatgard_S | renormalised | fpr1 | floods | 72.4 | [50.8; 90.2] | [50.7; 89.4] |
| dtcatgard_S | renormalised | fpr1 | reflection | 89.2 | [69.1; 99.7] | [69.2; 99.7] |
| dtcatgard_S | renormalised | fpr1 | pulse | 23.2 | [9.1; 43.4] | [8.7; 40.3] |
| dtcatgard_S | renormalised | fpr1 | fpr_pooled | 22.9 | [7.5; 45.5] | [6.9; 44.0] |
| dtcatgard_S | renormalised | fpr1 | fpr_per_run | 22.8 | [7.3; 45.9] | [6.7; 43.9] |
| dtcatgard_S | renormalised | fpr01 | DDoS:syn | 39.2 | [17.7; 67.6] | [18.1; 60.6] |
| dtcatgard_S | renormalised | fpr01 | DDoS:syn_spoof | 44.2 | [19.7; 76.1] | [20.2; 73.6] |
| dtcatgard_S | renormalised | fpr01 | DDoS:udp | 52.8 | [26.0; 83.3] | [24.0; 81.3] |
| dtcatgard_S | renormalised | fpr01 | DDoS:udp_fixed | 57.3 | [29.0; 86.8] | [28.7; 85.8] |
| dtcatgard_S | renormalised | fpr01 | DDoS:icmp | 40.1 | [16.5; 67.6] | [17.8; 63.4] |
| dtcatgard_S | renormalised | fpr01 | DDoS:http_flood | 65.3 | [39.1; 90.6] | [37.7; 89.6] |
| dtcatgard_S | renormalised | fpr01 | DDoS:slow_http | 76.7 | [52.1; 98.2] | [52.5; 98.3] |
| dtcatgard_S | renormalised | fpr01 | DDoS:pulse | 3.4 | [0.7; 16.0] | [0.7; 7.6] |
| dtcatgard_S | renormalised | fpr01 | DDoS:reflection | 68.4 | [44.7; 91.9] | [44.1; 89.4] |
| dtcatgard_S | renormalised | fpr01 | FlowTableSaturation:burst | 27.9 | [10.3; 52.7] | [10.3; 49.2] |
| dtcatgard_S | renormalised | fpr01 | FlowTableSaturation:keepalive | 61.7 | [35.5; 88.7] | [34.4; 86.9] |
| dtcatgard_S | renormalised | fpr01 | ControlPlaneFlood:unknown_dst | 12.6 | [2.3; 31.8] | [2.5; 28.2] |
| dtcatgard_S | renormalised | fpr01 | ControlPlaneFlood:arp | 8.7 | [0.7; 26.1] | [1.1; 22.2] |
| dtcatgard_S | renormalised | fpr01 | PolicyViolation:acl_bypass | 38.3 | [9.6; 70.7] | [9.6; 67.5] |
| dtcatgard_S | renormalised | fpr01 | PolicyViolation:rewrite_tunnel | 26.9 | [6.7; 60.7] | [2.0; 55.2] |
| dtcatgard_S | renormalised | fpr01 | PolicyViolation:acl_tamper | 19.3 | [0.0; 53.3] | [0.0; 48.1] |
| dtcatgard_S | renormalised | fpr01 | PolicyViolation:mirror | 28.4 | [8.5; 60.9] | [0.4; 57.2] |
| dtcatgard_S | renormalised | fpr01 | PolicyViolation:hijack | 38.3 | [9.6; 67.6] | [9.6; 67.0] |
| dtcatgard_S | renormalised | fpr01 | PolicyViolation:blackhole | 19.3 | [0.3; 51.6] | [0.2; 46.7] |
| dtcatgard_S | renormalised | fpr01 | slow_http | 76.7 | [51.3; 98.3] | [51.9; 98.4] |
| dtcatgard_S | renormalised | fpr01 | http_flood | 65.3 | [39.4; 90.5] | [37.5; 89.6] |
| dtcatgard_S | renormalised | fpr01 | floods | 44.4 | [24.7; 69.1] | [24.4; 63.9] |
| dtcatgard_S | renormalised | fpr01 | reflection | 68.4 | [45.1; 92.0] | [43.9; 89.5] |
| dtcatgard_S | renormalised | fpr01 | pulse | 3.4 | [0.6; 15.9] | [0.7; 7.6] |
| dtcatgard_S | renormalised | fpr01 | fpr_pooled | 8.5 | [1.4; 21.9] | [1.4; 21.0] |
| dtcatgard_S | renormalised | fpr01 | fpr_per_run | 8.5 | [1.4; 21.5] | [1.3; 20.8] |
| dtcatgard_S | without_renormalisation | fpr1 | DDoS:syn | 2.6 | [0.0; 9.9] | [0.0; 9.9] |
| dtcatgard_S | without_renormalisation | fpr1 | DDoS:syn_spoof | 4.1 | [0.0; 11.1] | [0.0; 11.1] |
| dtcatgard_S | without_renormalisation | fpr1 | DDoS:udp | 4.2 | [0.0; 10.2] | [0.0; 10.5] |
| dtcatgard_S | without_renormalisation | fpr1 | DDoS:udp_fixed | 16.5 | [0.1; 39.8] | [0.1; 39.9] |
| dtcatgard_S | without_renormalisation | fpr1 | DDoS:icmp | 6.3 | [0.0; 24.0] | [0.0; 25.0] |
| dtcatgard_S | without_renormalisation | fpr1 | DDoS:http_flood | 13.7 | [0.8; 33.7] | [0.8; 33.5] |
| dtcatgard_S | without_renormalisation | fpr1 | DDoS:slow_http | 14.0 | [1.3; 31.6] | [1.2; 31.4] |
| dtcatgard_S | without_renormalisation | fpr1 | DDoS:pulse | 1.6 | [0.1; 6.2] | [0.1; 6.1] |
| dtcatgard_S | without_renormalisation | fpr1 | DDoS:reflection | 7.8 | [0.0; 22.1] | [0.0; 22.2] |
| dtcatgard_S | without_renormalisation | fpr1 | FlowTableSaturation:burst | 0.1 | [0.0; 0.6] | [0.0; 0.3] |
| dtcatgard_S | without_renormalisation | fpr1 | FlowTableSaturation:keepalive | 1.1 | [0.0; 4.4] | [0.0; 4.4] |
| dtcatgard_S | without_renormalisation | fpr1 | ControlPlaneFlood:unknown_dst | 0.1 | [0.0; 0.4] | [0.0; 0.4] |
| dtcatgard_S | without_renormalisation | fpr1 | ControlPlaneFlood:arp | 0.1 | [0.0; 1.3] | [0.0; 0.7] |
| dtcatgard_S | without_renormalisation | fpr1 | PolicyViolation:acl_bypass | 48.3 | [21.4; 76.3] | [22.5; 73.9] |
| dtcatgard_S | without_renormalisation | fpr1 | PolicyViolation:rewrite_tunnel | 44.0 | [18.6; 72.1] | [18.9; 69.4] |
| dtcatgard_S | without_renormalisation | fpr1 | PolicyViolation:acl_tamper | 24.3 | [3.7; 50.7] | [3.6; 49.3] |
| dtcatgard_S | without_renormalisation | fpr1 | PolicyViolation:mirror | 44.7 | [19.1; 72.6] | [20.3; 69.9] |
| dtcatgard_S | without_renormalisation | fpr1 | PolicyViolation:hijack | 47.2 | [19.8; 76.9] | [21.5; 74.3] |
| dtcatgard_S | without_renormalisation | fpr1 | PolicyViolation:blackhole | 43.0 | [18.2; 69.9] | [19.1; 68.2] |
| dtcatgard_S | without_renormalisation | fpr1 | slow_http | 14.0 | [1.2; 31.8] | [1.1; 31.5] |
| dtcatgard_S | without_renormalisation | fpr1 | http_flood | 13.7 | [0.8; 32.9] | [0.8; 32.7] |
| dtcatgard_S | without_renormalisation | fpr1 | floods | 5.3 | [0.1; 14.4] | [0.1; 14.4] |
| dtcatgard_S | without_renormalisation | fpr1 | reflection | 7.8 | [0.0; 22.9] | [0.0; 22.8] |
| dtcatgard_S | without_renormalisation | fpr1 | pulse | 1.6 | [0.1; 6.1] | [0.1; 5.9] |
| dtcatgard_S | without_renormalisation | fpr1 | fpr_pooled | 1.9 | [0.4; 6.8] | [0.4; 6.2] |
| dtcatgard_S | without_renormalisation | fpr1 | fpr_per_run | 1.9 | [0.4; 6.3] | [0.4; 6.0] |
| dtcatgard_S | without_renormalisation | fpr01 | DDoS:syn | 0.1 | [0.0; 0.4] | [0.0; 0.3] |
| dtcatgard_S | without_renormalisation | fpr01 | DDoS:syn_spoof | 0.0 | [0.0; 0.0] | [0.0; 0.0] |
| dtcatgard_S | without_renormalisation | fpr01 | DDoS:udp | 0.0 | [0.0; 0.0] | [0.0; 0.0] |
| dtcatgard_S | without_renormalisation | fpr01 | DDoS:udp_fixed | 0.6 | [0.0; 2.4] | [0.0; 1.8] |
| dtcatgard_S | without_renormalisation | fpr01 | DDoS:icmp | 3.5 | [0.0; 14.3] | [0.0; 13.9] |
| dtcatgard_S | without_renormalisation | fpr01 | DDoS:http_flood | 6.9 | [0.0; 21.1] | [0.0; 21.2] |
| dtcatgard_S | without_renormalisation | fpr01 | DDoS:slow_http | 1.5 | [0.0; 5.7] | [0.0; 5.5] |
| dtcatgard_S | without_renormalisation | fpr01 | DDoS:pulse | 0.0 | [0.0; 0.1] | [0.0; 0.1] |
| dtcatgard_S | without_renormalisation | fpr01 | DDoS:reflection | 2.3 | [0.0; 10.2] | [0.0; 10.2] |
| dtcatgard_S | without_renormalisation | fpr01 | FlowTableSaturation:burst | 0.0 | [0.0; 0.0] | [0.0; 0.0] |
| dtcatgard_S | without_renormalisation | fpr01 | FlowTableSaturation:keepalive | 0.0 | [0.0; 0.0] | [0.0; 0.0] |
| dtcatgard_S | without_renormalisation | fpr01 | ControlPlaneFlood:unknown_dst | 0.0 | [0.0; 0.1] | [0.0; 0.1] |
| dtcatgard_S | without_renormalisation | fpr01 | ControlPlaneFlood:arp | 0.0 | [0.0; 0.1] | [0.0; 0.1] |
| dtcatgard_S | without_renormalisation | fpr01 | PolicyViolation:acl_bypass | 26.0 | [6.2; 51.6] | [5.7; 50.2] |
| dtcatgard_S | without_renormalisation | fpr01 | PolicyViolation:rewrite_tunnel | 13.5 | [1.4; 33.9] | [1.4; 31.8] |
| dtcatgard_S | without_renormalisation | fpr01 | PolicyViolation:acl_tamper | 2.0 | [0.0; 10.7] | [0.0; 6.5] |
| dtcatgard_S | without_renormalisation | fpr01 | PolicyViolation:mirror | 9.4 | [0.4; 29.0] | [0.3; 25.7] |
| dtcatgard_S | without_renormalisation | fpr01 | PolicyViolation:hijack | 29.8 | [7.6; 55.7] | [7.5; 55.7] |
| dtcatgard_S | without_renormalisation | fpr01 | PolicyViolation:blackhole | 6.2 | [1.1; 18.9] | [1.4; 12.5] |
| dtcatgard_S | without_renormalisation | fpr01 | slow_http | 1.5 | [0.0; 5.7] | [0.0; 5.5] |
| dtcatgard_S | without_renormalisation | fpr01 | http_flood | 6.9 | [0.0; 21.5] | [0.0; 21.5] |
| dtcatgard_S | without_renormalisation | fpr01 | floods | 0.7 | [0.0; 3.5] | [0.0; 3.5] |
| dtcatgard_S | without_renormalisation | fpr01 | reflection | 2.3 | [0.0; 10.2] | [0.0; 10.2] |
| dtcatgard_S | without_renormalisation | fpr01 | pulse | 0.0 | [0.0; 0.1] | [0.0; 0.1] |
| dtcatgard_S | without_renormalisation | fpr01 | fpr_pooled | 0.6 | [0.1; 2.6] | [0.0; 2.6] |
| dtcatgard_S | without_renormalisation | fpr01 | fpr_per_run | 0.5 | [0.1; 2.5] | [0.0; 2.5] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | DDoS:syn | 67.8 | [44.9; 88.2] | [45.1; 87.9] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | DDoS:syn_spoof | 64.8 | [42.1; 88.2] | [41.2; 86.4] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | DDoS:udp | 77.2 | [53.0; 95.9] | [53.5; 95.8] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | DDoS:udp_fixed | 68.2 | [35.6; 91.8] | [39.2; 93.0] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | DDoS:icmp | 61.0 | [32.4; 87.5] | [32.0; 85.8] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | DDoS:http_flood | 68.7 | [38.5; 93.7] | [37.1; 92.9] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | DDoS:slow_http | 75.4 | [49.5; 96.2] | [48.0; 95.5] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | DDoS:pulse | 21.7 | [6.5; 42.3] | [6.4; 39.8] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | DDoS:reflection | 81.4 | [56.5; 99.0] | [56.7; 99.1] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | FlowTableSaturation:burst | 57.7 | [34.8; 80.4] | [34.6; 79.2] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | FlowTableSaturation:keepalive | 77.6 | [54.5; 97.3] | [53.9; 97.2] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | ControlPlaneFlood:unknown_dst | 38.3 | [15.9; 65.1] | [15.5; 63.1] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | ControlPlaneFlood:arp | 32.8 | [12.0; 59.2] | [11.3; 57.1] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | PolicyViolation:acl_bypass | 8.1 | [-34.7; 45.1] | [-32.2; 46.6] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | PolicyViolation:rewrite_tunnel | 7.9 | [-33.6; 45.2] | [-30.8; 46.6] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | PolicyViolation:acl_tamper | 29.3 | [-13.0; 66.5] | [-11.8; 67.2] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | PolicyViolation:mirror | 12.0 | [-32.2; 47.4] | [-26.8; 49.5] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | PolicyViolation:hijack | 10.6 | [-33.6; 47.4] | [-29.0; 49.0] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | PolicyViolation:blackhole | 6.3 | [-32.2; 45.8] | [-31.9; 45.2] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | slow_http | 75.4 | [50.0; 96.4] | [48.7; 95.8] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | http_flood | 68.7 | [38.0; 93.7] | [36.6; 93.0] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | floods | 67.1 | [45.1; 86.4] | [44.5; 85.6] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | reflection | 81.4 | [56.1; 99.0] | [56.1; 99.1] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | pulse | 21.7 | [6.8; 42.0] | [6.6; 39.4] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | fpr_pooled | 21.0 | [3.8; 43.9] | [3.5; 42.5] |
| dtcatgard_S | renormalised - without_renormalisation | fpr1 | fpr_per_run | 20.9 | [3.9; 45.0] | [3.6; 43.2] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | DDoS:syn | 39.2 | [17.6; 66.9] | [18.0; 60.7] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | DDoS:syn_spoof | 44.2 | [19.7; 75.5] | [20.4; 72.7] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | DDoS:udp | 52.8 | [25.8; 83.4] | [24.0; 81.2] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | DDoS:udp_fixed | 56.7 | [28.4; 86.4] | [27.8; 85.2] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | DDoS:icmp | 36.6 | [12.1; 65.7] | [13.1; 61.7] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | DDoS:http_flood | 58.4 | [27.9; 87.7] | [26.6; 85.6] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | DDoS:slow_http | 75.2 | [50.0; 95.8] | [50.3; 95.8] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | DDoS:pulse | 3.3 | [0.6; 16.1] | [0.6; 7.6] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | DDoS:reflection | 66.1 | [42.0; 90.5] | [40.6; 87.7] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | FlowTableSaturation:burst | 27.9 | [10.3; 52.4] | [10.1; 49.2] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | FlowTableSaturation:keepalive | 61.7 | [34.8; 88.4] | [34.3; 86.6] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | ControlPlaneFlood:unknown_dst | 12.6 | [2.3; 31.8] | [2.5; 28.1] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | ControlPlaneFlood:arp | 8.7 | [0.7; 26.5] | [1.0; 22.4] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | PolicyViolation:acl_bypass | 12.4 | [-23.8; 49.2] | [-24.7; 48.6] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | PolicyViolation:rewrite_tunnel | 13.4 | [-15.2; 48.2] | [-16.0; 44.9] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | PolicyViolation:acl_tamper | 17.3 | [-2.5; 48.7] | [-2.9; 45.6] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | PolicyViolation:mirror | 19.0 | [-10.1; 52.7] | [-9.2; 48.8] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | PolicyViolation:hijack | 8.5 | [-29.5; 48.2] | [-29.6; 47.3] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | PolicyViolation:blackhole | 13.1 | [-7.4; 42.5] | [-7.6; 40.8] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | slow_http | 75.2 | [50.6; 96.4] | [50.7; 96.4] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | http_flood | 58.4 | [29.0; 87.5] | [28.0; 85.7] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | floods | 43.7 | [24.2; 68.8] | [23.9; 63.8] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | reflection | 66.1 | [41.5; 89.8] | [41.0; 87.5] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | pulse | 3.3 | [0.6; 15.7] | [0.6; 7.7] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | fpr_pooled | 7.9 | [0.5; 21.0] | [0.5; 20.3] |
| dtcatgard_S | renormalised - without_renormalisation | fpr01 | fpr_per_run | 8.0 | [0.5; 21.5] | [0.4; 20.3] |
| dtcatgard_noS | renormalised | fpr1 | DDoS:syn | 51.9 | [26.4; 79.9] | [25.8; 76.8] |
| dtcatgard_noS | renormalised | fpr1 | DDoS:syn_spoof | 44.1 | [20.5; 79.2] | [17.0; 71.9] |
| dtcatgard_noS | renormalised | fpr1 | DDoS:udp | 61.9 | [35.5; 88.9] | [32.5; 88.4] |
| dtcatgard_noS | renormalised | fpr1 | DDoS:udp_fixed | 67.0 | [45.3; 86.4] | [46.2; 85.5] |
| dtcatgard_noS | renormalised | fpr1 | DDoS:icmp | 62.2 | [29.5; 91.7] | [27.9; 91.4] |
| dtcatgard_noS | renormalised | fpr1 | DDoS:http_flood | 28.4 | [9.1; 56.7] | [8.0; 52.8] |
| dtcatgard_noS | renormalised | fpr1 | DDoS:slow_http | 7.4 | [1.0; 22.3] | [0.8; 21.8] |
| dtcatgard_noS | renormalised | fpr1 | DDoS:pulse | 6.9 | [1.7; 14.6] | [1.5; 14.3] |
| dtcatgard_noS | renormalised | fpr1 | DDoS:reflection | 26.5 | [10.1; 53.7] | [9.0; 49.4] |
| dtcatgard_noS | renormalised | fpr1 | FlowTableSaturation:burst | 57.2 | [32.0; 83.7] | [31.6; 81.7] |
| dtcatgard_noS | renormalised | fpr1 | FlowTableSaturation:keepalive | 57.1 | [36.3; 78.2] | [36.4; 76.4] |
| dtcatgard_noS | renormalised | fpr1 | ControlPlaneFlood:unknown_dst | 27.6 | [10.4; 50.3] | [9.2; 48.1] |
| dtcatgard_noS | renormalised | fpr1 | ControlPlaneFlood:arp | 21.2 | [5.7; 42.0] | [5.4; 41.8] |
| dtcatgard_noS | renormalised | fpr1 | PolicyViolation:acl_bypass | 74.8 | [49.0; 97.8] | [48.3; 97.3] |
| dtcatgard_noS | renormalised | fpr1 | PolicyViolation:rewrite_tunnel | 66.5 | [39.8; 94.8] | [38.6; 90.4] |
| dtcatgard_noS | renormalised | fpr1 | PolicyViolation:acl_tamper | 60.1 | [31.0; 89.7] | [30.7; 88.9] |
| dtcatgard_noS | renormalised | fpr1 | PolicyViolation:mirror | 62.6 | [36.6; 91.0] | [33.3; 88.3] |
| dtcatgard_noS | renormalised | fpr1 | PolicyViolation:hijack | 76.1 | [49.4; 97.8] | [48.7; 97.5] |
| dtcatgard_noS | renormalised | fpr1 | PolicyViolation:blackhole | 62.6 | [35.4; 92.1] | [33.8; 88.1] |
| dtcatgard_noS | renormalised | fpr1 | slow_http | 7.4 | [1.0; 22.7] | [0.7; 22.5] |
| dtcatgard_noS | renormalised | fpr1 | http_flood | 28.4 | [9.7; 57.6] | [8.8; 53.0] |
| dtcatgard_noS | renormalised | fpr1 | floods | 54.1 | [31.8; 80.3] | [30.6; 76.6] |
| dtcatgard_noS | renormalised | fpr1 | reflection | 26.5 | [9.9; 53.8] | [8.9; 49.2] |
| dtcatgard_noS | renormalised | fpr1 | pulse | 6.9 | [1.7; 15.3] | [1.5; 14.9] |
| dtcatgard_noS | renormalised | fpr1 | fpr_pooled | 6.2 | [0.7; 15.5] | [0.6; 15.1] |
| dtcatgard_noS | renormalised | fpr1 | fpr_per_run | 6.1 | [0.6; 15.8] | [0.6; 15.6] |
| dtcatgard_noS | renormalised | fpr01 | DDoS:syn | 21.5 | [4.4; 48.4] | [2.6; 44.7] |
| dtcatgard_noS | renormalised | fpr01 | DDoS:syn_spoof | 12.0 | [0.1; 33.6] | [0.0; 32.3] |
| dtcatgard_noS | renormalised | fpr01 | DDoS:udp | 32.8 | [10.9; 63.8] | [9.7; 58.4] |
| dtcatgard_noS | renormalised | fpr01 | DDoS:udp_fixed | 27.0 | [12.5; 45.7] | [11.7; 43.4] |
| dtcatgard_noS | renormalised | fpr01 | DDoS:icmp | 22.6 | [0.2; 63.0] | [0.2; 60.4] |
| dtcatgard_noS | renormalised | fpr01 | DDoS:http_flood | 3.3 | [0.0; 15.7] | [0.0; 12.3] |
| dtcatgard_noS | renormalised | fpr01 | DDoS:slow_http | 1.9 | [0.0; 7.0] | [0.0; 5.9] |
| dtcatgard_noS | renormalised | fpr01 | DDoS:pulse | 0.7 | [0.0; 2.9] | [0.0; 2.2] |
| dtcatgard_noS | renormalised | fpr01 | DDoS:reflection | 2.0 | [0.1; 9.2] | [0.1; 6.9] |
| dtcatgard_noS | renormalised | fpr01 | FlowTableSaturation:burst | 21.8 | [4.9; 50.2] | [3.6; 45.2] |
| dtcatgard_noS | renormalised | fpr01 | FlowTableSaturation:keepalive | 21.1 | [6.9; 40.3] | [6.1; 39.9] |
| dtcatgard_noS | renormalised | fpr01 | ControlPlaneFlood:unknown_dst | 7.3 | [0.3; 17.7] | [0.2; 16.2] |
| dtcatgard_noS | renormalised | fpr01 | ControlPlaneFlood:arp | 9.7 | [0.0; 26.8] | [0.0; 26.8] |
| dtcatgard_noS | renormalised | fpr01 | PolicyViolation:acl_bypass | 45.0 | [17.4; 75.1] | [16.2; 74.6] |
| dtcatgard_noS | renormalised | fpr01 | PolicyViolation:rewrite_tunnel | 45.5 | [16.3; 74.6] | [17.6; 74.5] |
| dtcatgard_noS | renormalised | fpr01 | PolicyViolation:acl_tamper | 52.9 | [21.6; 81.5] | [23.0; 81.7] |
| dtcatgard_noS | renormalised | fpr01 | PolicyViolation:mirror | 44.4 | [15.9; 73.0] | [16.4; 72.9] |
| dtcatgard_noS | renormalised | fpr01 | PolicyViolation:hijack | 39.9 | [10.7; 69.5] | [10.7; 69.1] |
| dtcatgard_noS | renormalised | fpr01 | PolicyViolation:blackhole | 49.6 | [21.1; 76.9] | [22.2; 76.7] |
| dtcatgard_noS | renormalised | fpr01 | slow_http | 1.9 | [0.1; 7.1] | [0.0; 5.9] |
| dtcatgard_noS | renormalised | fpr01 | http_flood | 3.3 | [0.0; 14.9] | [0.0; 11.8] |
| dtcatgard_noS | renormalised | fpr01 | floods | 19.7 | [5.4; 41.3] | [4.5; 38.4] |
| dtcatgard_noS | renormalised | fpr01 | reflection | 2.0 | [0.1; 8.8] | [0.1; 6.9] |
| dtcatgard_noS | renormalised | fpr01 | pulse | 0.7 | [0.0; 2.8] | [0.0; 2.2] |
| dtcatgard_noS | renormalised | fpr01 | fpr_pooled | 0.4 | [0.1; 1.6] | [0.1; 1.2] |
| dtcatgard_noS | renormalised | fpr01 | fpr_per_run | 0.4 | [0.1; 1.7] | [0.1; 1.2] |
| dtcatgard_noS | without_renormalisation | fpr1 | DDoS:syn | 17.4 | [1.4; 37.3] | [1.3; 37.0] |
| dtcatgard_noS | without_renormalisation | fpr1 | DDoS:syn_spoof | 21.3 | [0.4; 46.6] | [0.4; 46.4] |
| dtcatgard_noS | without_renormalisation | fpr1 | DDoS:udp | 21.7 | [2.2; 44.5] | [1.4; 44.2] |
| dtcatgard_noS | without_renormalisation | fpr1 | DDoS:udp_fixed | 17.8 | [3.7; 38.0] | [3.7; 37.5] |
| dtcatgard_noS | without_renormalisation | fpr1 | DDoS:icmp | 15.6 | [0.7; 36.3] | [0.6; 36.0] |
| dtcatgard_noS | without_renormalisation | fpr1 | DDoS:http_flood | 11.9 | [0.6; 30.1] | [0.6; 30.0] |
| dtcatgard_noS | without_renormalisation | fpr1 | DDoS:slow_http | 2.1 | [0.4; 7.1] | [0.4; 5.7] |
| dtcatgard_noS | without_renormalisation | fpr1 | DDoS:pulse | 5.8 | [0.5; 17.0] | [0.5; 16.3] |
| dtcatgard_noS | without_renormalisation | fpr1 | DDoS:reflection | 11.3 | [0.3; 30.4] | [0.3; 30.3] |
| dtcatgard_noS | without_renormalisation | fpr1 | FlowTableSaturation:burst | 15.5 | [2.4; 35.9] | [2.2; 35.5] |
| dtcatgard_noS | without_renormalisation | fpr1 | FlowTableSaturation:keepalive | 9.9 | [1.9; 21.4] | [1.9; 20.2] |
| dtcatgard_noS | without_renormalisation | fpr1 | ControlPlaneFlood:unknown_dst | 3.6 | [0.2; 12.2] | [0.1; 11.1] |
| dtcatgard_noS | without_renormalisation | fpr1 | ControlPlaneFlood:arp | 4.0 | [0.4; 12.5] | [0.4; 11.3] |
| dtcatgard_noS | without_renormalisation | fpr1 | PolicyViolation:acl_bypass | 50.6 | [24.1; 77.1] | [23.5; 76.6] |
| dtcatgard_noS | without_renormalisation | fpr1 | PolicyViolation:rewrite_tunnel | 40.5 | [15.2; 67.8] | [15.1; 67.1] |
| dtcatgard_noS | without_renormalisation | fpr1 | PolicyViolation:acl_tamper | 27.2 | [7.1; 52.1] | [6.9; 50.5] |
| dtcatgard_noS | without_renormalisation | fpr1 | PolicyViolation:mirror | 34.8 | [12.9; 61.7] | [11.9; 61.1] |
| dtcatgard_noS | without_renormalisation | fpr1 | PolicyViolation:hijack | 43.9 | [18.4; 70.0] | [18.1; 69.3] |
| dtcatgard_noS | without_renormalisation | fpr1 | PolicyViolation:blackhole | 38.1 | [16.1; 62.4] | [16.2; 61.6] |
| dtcatgard_noS | without_renormalisation | fpr1 | slow_http | 2.1 | [0.4; 6.9] | [0.4; 5.6] |
| dtcatgard_noS | without_renormalisation | fpr1 | http_flood | 11.9 | [0.5; 30.5] | [0.5; 30.0] |
| dtcatgard_noS | without_renormalisation | fpr1 | floods | 18.0 | [3.6; 36.8] | [3.4; 36.2] |
| dtcatgard_noS | without_renormalisation | fpr1 | reflection | 11.3 | [0.3; 29.3] | [0.3; 28.9] |
| dtcatgard_noS | without_renormalisation | fpr1 | pulse | 5.8 | [0.5; 17.3] | [0.5; 16.6] |
| dtcatgard_noS | without_renormalisation | fpr1 | fpr_pooled | 2.3 | [0.7; 5.9] | [0.7; 4.9] |
| dtcatgard_noS | without_renormalisation | fpr1 | fpr_per_run | 2.3 | [0.7; 6.1] | [0.7; 5.0] |
| dtcatgard_noS | without_renormalisation | fpr01 | DDoS:syn | 1.5 | [0.0; 6.0] | [0.0; 5.4] |
| dtcatgard_noS | without_renormalisation | fpr01 | DDoS:syn_spoof | 5.4 | [0.0; 18.3] | [0.0; 16.5] |
| dtcatgard_noS | without_renormalisation | fpr01 | DDoS:udp | 1.7 | [0.0; 5.6] | [0.0; 3.9] |
| dtcatgard_noS | without_renormalisation | fpr01 | DDoS:udp_fixed | 4.2 | [0.0; 13.0] | [0.0; 12.6] |
| dtcatgard_noS | without_renormalisation | fpr01 | DDoS:icmp | 5.1 | [0.0; 17.8] | [0.0; 17.8] |
| dtcatgard_noS | without_renormalisation | fpr01 | DDoS:http_flood | 3.5 | [0.0; 13.2] | [0.0; 13.0] |
| dtcatgard_noS | without_renormalisation | fpr01 | DDoS:slow_http | 0.0 | [0.0; 0.2] | [0.0; 0.1] |
| dtcatgard_noS | without_renormalisation | fpr01 | DDoS:pulse | 0.6 | [0.0; 2.9] | [0.0; 2.9] |
| dtcatgard_noS | without_renormalisation | fpr01 | DDoS:reflection | 5.8 | [0.0; 19.4] | [0.0; 19.4] |
| dtcatgard_noS | without_renormalisation | fpr01 | FlowTableSaturation:burst | 0.4 | [0.0; 2.7] | [0.0; 1.1] |
| dtcatgard_noS | without_renormalisation | fpr01 | FlowTableSaturation:keepalive | 0.3 | [0.0; 1.6] | [0.0; 1.0] |
| dtcatgard_noS | without_renormalisation | fpr01 | ControlPlaneFlood:unknown_dst | 0.0 | [0.0; 0.4] | [0.0; 0.1] |
| dtcatgard_noS | without_renormalisation | fpr01 | ControlPlaneFlood:arp | 0.1 | [0.0; 0.3] | [0.0; 0.3] |
| dtcatgard_noS | without_renormalisation | fpr01 | PolicyViolation:acl_bypass | 23.9 | [2.9; 49.3] | [2.8; 49.1] |
| dtcatgard_noS | without_renormalisation | fpr01 | PolicyViolation:rewrite_tunnel | 18.9 | [0.0; 45.2] | [0.0; 45.3] |
| dtcatgard_noS | without_renormalisation | fpr01 | PolicyViolation:acl_tamper | 12.3 | [0.0; 33.6] | [0.0; 33.4] |
| dtcatgard_noS | without_renormalisation | fpr01 | PolicyViolation:mirror | 18.3 | [0.0; 45.1] | [0.0; 45.3] |
| dtcatgard_noS | without_renormalisation | fpr01 | PolicyViolation:hijack | 19.5 | [0.1; 46.5] | [0.0; 46.6] |
| dtcatgard_noS | without_renormalisation | fpr01 | PolicyViolation:blackhole | 14.6 | [0.1; 35.7] | [0.1; 36.4] |
| dtcatgard_noS | without_renormalisation | fpr01 | slow_http | 0.0 | [0.0; 0.2] | [0.0; 0.1] |
| dtcatgard_noS | without_renormalisation | fpr01 | http_flood | 3.5 | [0.0; 13.1] | [0.0; 12.8] |
| dtcatgard_noS | without_renormalisation | fpr01 | floods | 3.4 | [0.2; 9.5] | [0.2; 9.2] |
| dtcatgard_noS | without_renormalisation | fpr01 | reflection | 5.8 | [0.0; 18.9] | [0.0; 19.0] |
| dtcatgard_noS | without_renormalisation | fpr01 | pulse | 0.6 | [0.0; 3.1] | [0.0; 2.9] |
| dtcatgard_noS | without_renormalisation | fpr01 | fpr_pooled | 0.1 | [0.0; 0.3] | [0.0; 0.2] |
| dtcatgard_noS | without_renormalisation | fpr01 | fpr_per_run | 0.1 | [0.0; 0.3] | [0.0; 0.2] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | DDoS:syn | 34.5 | [3.1; 67.4] | [1.9; 64.2] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | DDoS:syn_spoof | 22.9 | [-10.2; 64.4] | [-14.0; 57.6] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | DDoS:udp | 40.2 | [6.8; 75.6] | [4.8; 73.2] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | DDoS:udp_fixed | 49.3 | [20.1; 73.3] | [20.8; 73.3] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | DDoS:icmp | 46.6 | [14.1; 78.0] | [12.9; 77.8] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | DDoS:http_flood | 16.5 | [-4.1; 45.8] | [-5.4; 41.9] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | DDoS:slow_http | 5.4 | [-3.0; 19.5] | [-2.8; 19.6] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | DDoS:pulse | 1.1 | [-11.2; 11.8] | [-11.0; 11.6] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | DDoS:reflection | 15.2 | [-7.9; 45.9] | [-10.0; 40.9] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | FlowTableSaturation:burst | 41.7 | [10.0; 72.5] | [9.2; 70.6] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | FlowTableSaturation:keepalive | 47.2 | [23.6; 69.9] | [24.0; 68.7] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | ControlPlaneFlood:unknown_dst | 23.9 | [5.6; 47.5] | [4.7; 45.0] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | ControlPlaneFlood:arp | 17.3 | [0.1; 38.1] | [0.4; 38.0] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | PolicyViolation:acl_bypass | 24.3 | [-10.5; 60.9] | [-12.3; 59.2] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | PolicyViolation:rewrite_tunnel | 26.0 | [-9.6; 63.5] | [-11.3; 60.9] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | PolicyViolation:acl_tamper | 32.9 | [-2.3; 71.8] | [-4.5; 67.8] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | PolicyViolation:mirror | 27.8 | [-9.5; 64.6] | [-11.4; 63.4] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | PolicyViolation:hijack | 32.3 | [-2.6; 67.5] | [-4.4; 66.5] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | PolicyViolation:blackhole | 24.5 | [-9.4; 61.3] | [-11.5; 58.8] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | slow_http | 5.4 | [-2.9; 19.1] | [-2.8; 19.1] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | http_flood | 16.5 | [-3.9; 45.5] | [-5.1; 41.8] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | floods | 36.1 | [7.8; 66.4] | [6.7; 63.3] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | reflection | 15.2 | [-8.4; 45.5] | [-9.9; 41.0] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | pulse | 1.1 | [-10.9; 12.0] | [-10.8; 11.8] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | fpr_pooled | 3.8 | [-2.1; 13.1] | [-1.8; 13.1] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr1 | fpr_per_run | 3.8 | [-2.2; 13.0] | [-1.9; 13.1] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | DDoS:syn | 20.0 | [2.7; 46.8] | [1.3; 42.8] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | DDoS:syn_spoof | 6.6 | [-10.0; 28.3] | [-10.2; 28.4] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | DDoS:udp | 31.0 | [8.9; 61.7] | [7.7; 57.1] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | DDoS:udp_fixed | 22.7 | [6.4; 42.8] | [5.3; 40.1] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | DDoS:icmp | 17.6 | [-2.1; 56.3] | [-2.3; 53.4] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | DDoS:http_flood | -0.2 | [-8.9; 10.9] | [-9.5; 8.7] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | DDoS:slow_http | 1.8 | [0.0; 7.1] | [0.0; 5.8] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | DDoS:pulse | 0.1 | [-2.6; 2.6] | [-2.5; 2.0] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | DDoS:reflection | -3.8 | [-17.6; 6.4] | [-17.9; 4.7] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | FlowTableSaturation:burst | 21.5 | [3.9; 49.7] | [3.0; 45.3] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | FlowTableSaturation:keepalive | 20.9 | [7.0; 39.2] | [6.2; 38.8] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | ControlPlaneFlood:unknown_dst | 7.3 | [0.2; 17.8] | [0.2; 16.5] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | ControlPlaneFlood:arp | 9.6 | [0.0; 27.1] | [0.0; 27.0] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | PolicyViolation:acl_bypass | 21.1 | [-17.1; 57.4] | [-17.1; 57.4] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | PolicyViolation:rewrite_tunnel | 26.6 | [-10.3; 60.4] | [-9.3; 61.4] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | PolicyViolation:acl_tamper | 40.6 | [4.8; 73.5] | [5.2; 73.6] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | PolicyViolation:mirror | 26.1 | [-10.7; 61.9] | [-11.0; 60.4] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | PolicyViolation:hijack | 20.4 | [-17.2; 58.6] | [-17.6; 58.4] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | PolicyViolation:blackhole | 35.1 | [0.7; 67.1] | [1.1; 67.2] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | slow_http | 1.8 | [0.0; 7.1] | [0.0; 5.8] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | http_flood | -0.2 | [-8.7; 11.5] | [-9.4; 9.5] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | floods | 16.3 | [2.2; 37.1] | [1.2; 35.2] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | reflection | -3.8 | [-17.6; 6.2] | [-17.8; 4.6] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | pulse | 0.1 | [-2.6; 2.6] | [-2.5; 2.1] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | fpr_pooled | 0.3 | [-0.1; 1.6] | [-0.1; 1.1] |
| dtcatgard_noS | renormalised - without_renormalisation | fpr01 | fpr_per_run | 0.3 | [-0.1; 1.6] | [-0.1; 1.1] |


---
Код: d2posthoc2-3-g1870c80 (1870c80bac7f); режим main; 2026-11-15 14:45:11 +0500; входов со сверкой sha256: 1296 (список — `summary.json`, `meta.inputs`).
