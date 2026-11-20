# [П] 9. Задержка обнаружения по видам (main)

Пометка: post hoc. Отсчёт от первого окна эпизода до первого окна с тревогой, номер окна × 0,1 с; медиана и 95-й процентиль по найденным эпизодам; рядом доля найденных. 95 % интервалы бутстрепа.

## `fresh`

| Модель | Уровень | Вид | Эпизодов | Найдено, % | Медиана, с | p95, с | На первом окне, % | Тревога до эпизода, % |
|---|---|---|---|---|---|---|---|---|
| dtcatgard_S | argmax | DDoS:syn | 8 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.1 | 25.0 | 0.0 |
| dtcatgard_S | argmax | DDoS:syn_spoof | 8 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.1 | 75.0 | 0.0 |
| dtcatgard_S | argmax | DDoS:udp | 9 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 0.0 |
| dtcatgard_S | argmax | DDoS:udp_fixed | 8 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.1 | 75.0 | 0.0 |
| dtcatgard_S | argmax | DDoS:icmp | 8 | 98.8 [92.5; 100.0] | 0.1 [0.1; 0.3] | 2.4 | 16.2 | 0.0 |
| dtcatgard_S | argmax | DDoS:http_flood | 26 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 84.6 | 0.0 |
| dtcatgard_S | argmax | DDoS:slow_http | 27 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.2 | 34.4 | 0.0 |
| dtcatgard_S | argmax | DDoS:pulse | 27 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 81.5 | 0.0 |
| dtcatgard_S | argmax | DDoS:reflection | 28 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 75.0 | 0.0 |
| dtcatgard_S | argmax | FlowTableSaturation:burst | 41 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.1 | 50.2 | 0.0 |
| dtcatgard_S | argmax | FlowTableSaturation:keepalive | 35 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.1 | 51.4 | 0.0 |
| dtcatgard_S | argmax | ControlPlaneFlood:unknown_dst | 37 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.1 | 38.1 | 0.0 |
| dtcatgard_S | argmax | ControlPlaneFlood:arp | 33 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.1] | 0.1 | 32.7 | 0.0 |
| dtcatgard_S | argmax | PolicyViolation:acl_bypass | 14 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 90.7 | 76.4 |
| dtcatgard_S | argmax | PolicyViolation:rewrite_tunnel | 12 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 93.3 | 84.2 |
| dtcatgard_S | argmax | PolicyViolation:acl_tamper | 12 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 96.7 | 90.8 |
| dtcatgard_S | argmax | PolicyViolation:mirror | 12 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.2] | 0.3 | 15.8 | 0.0 |
| dtcatgard_S | argmax | PolicyViolation:hijack | 15 | 100.0 [100.0; 100.0] | 0.4 [0.3; 0.4] | 0.5 | 0.7 | 0.0 |
| dtcatgard_S | argmax | PolicyViolation:blackhole | 12 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.2] | 0.4 | 20.0 | 0.0 |
| dtcatgard_S | argmax | all | 372 | 100.0 [99.8; 100.0] | 0.0 [0.0; 0.1] | 0.3 | 54.3 | 8.5 |
| dtcatgard_S | 0.01 | DDoS:syn | 8 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.1 | 42.5 | 1.2 |
| dtcatgard_S | 0.01 | DDoS:syn_spoof | 8 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.1 | 76.2 | 2.5 |
| dtcatgard_S | 0.01 | DDoS:udp | 9 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 0.0 |
| dtcatgard_S | 0.01 | DDoS:udp_fixed | 8 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.1 | 75.0 | 0.0 |
| dtcatgard_S | 0.01 | DDoS:icmp | 8 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.2] | 0.7 | 25.0 | 0.0 |
| dtcatgard_S | 0.01 | DDoS:http_flood | 26 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 88.1 | 0.0 |
| dtcatgard_S | 0.01 | DDoS:slow_http | 27 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.2 | 37.8 | 0.0 |
| dtcatgard_S | 0.01 | DDoS:pulse | 27 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 81.5 | 0.4 |
| dtcatgard_S | 0.01 | DDoS:reflection | 28 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 75.0 | 0.7 |
| dtcatgard_S | 0.01 | FlowTableSaturation:burst | 41 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.1 | 62.7 | 1.0 |
| dtcatgard_S | 0.01 | FlowTableSaturation:keepalive | 35 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.1 | 51.7 | 0.6 |
| dtcatgard_S | 0.01 | ControlPlaneFlood:unknown_dst | 37 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.1 | 47.8 | 1.6 |
| dtcatgard_S | 0.01 | ControlPlaneFlood:arp | 33 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.1 | 36.7 | 0.3 |
| dtcatgard_S | 0.01 | PolicyViolation:acl_bypass | 14 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 99.3 |
| dtcatgard_S | 0.01 | PolicyViolation:rewrite_tunnel | 12 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 100.0 |
| dtcatgard_S | 0.01 | PolicyViolation:acl_tamper | 12 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 100.0 |
| dtcatgard_S | 0.01 | PolicyViolation:mirror | 12 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.2 | 30.0 | 0.8 |
| dtcatgard_S | 0.01 | PolicyViolation:hijack | 15 | 100.0 [100.0; 100.0] | 0.2 [0.2; 0.3] | 0.3 | 4.0 | 1.3 |
| dtcatgard_S | 0.01 | PolicyViolation:blackhole | 12 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.3 | 36.7 | 0.0 |
| dtcatgard_S | 0.01 | all | 372 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.2 | 59.9 | 10.8 |
| dtcatgard_S | 0.001 | DDoS:syn | 8 | 100.0 [100.0; 100.0] | 0.2 [0.1; 0.5] | 5.1 | 8.8 | 0.0 |
| dtcatgard_S | 0.001 | DDoS:syn_spoof | 8 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.2] | 0.3 | 27.5 | 0.0 |
| dtcatgard_S | 0.001 | DDoS:udp | 9 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.2 | 34.4 | 0.0 |
| dtcatgard_S | 0.001 | DDoS:udp_fixed | 8 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.3] | 0.5 | 23.8 | 0.0 |
| dtcatgard_S | 0.001 | DDoS:icmp | 8 | 88.8 [67.5; 100.0] | 0.7 [0.4; 1.3] | 9.2 | 1.2 | 0.0 |
| dtcatgard_S | 0.001 | DDoS:http_flood | 26 | 100.0 [100.0; 100.0] | 0.2 [0.1; 0.3] | 1.0 | 15.4 | 0.0 |
| dtcatgard_S | 0.001 | DDoS:slow_http | 27 | 100.0 [100.0; 100.0] | 0.3 [0.2; 0.4] | 1.3 | 0.7 | 0.0 |
| dtcatgard_S | 0.001 | DDoS:pulse | 27 | 100.0 [100.0; 100.0] | 0.3 [0.1; 0.7] | 2.5 | 25.6 | 0.0 |
| dtcatgard_S | 0.001 | DDoS:reflection | 28 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.2] | 0.5 | 32.9 | 0.0 |
| dtcatgard_S | 0.001 | FlowTableSaturation:burst | 41 | 100.0 [100.0; 100.0] | 0.2 [0.1; 0.2] | 0.3 | 14.6 | 0.0 |
| dtcatgard_S | 0.001 | FlowTableSaturation:keepalive | 35 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.2] | 0.3 | 30.0 | 0.0 |
| dtcatgard_S | 0.001 | ControlPlaneFlood:unknown_dst | 37 | 100.0 [100.0; 100.0] | 0.2 [0.1; 0.3] | 1.1 | 9.5 | 0.0 |
| dtcatgard_S | 0.001 | ControlPlaneFlood:arp | 33 | 100.0 [100.0; 100.0] | 0.2 [0.1; 0.5] | 1.0 | 12.7 | 0.0 |
| dtcatgard_S | 0.001 | PolicyViolation:acl_bypass | 14 | 100.0 [100.0; 100.0] | 1.1 [0.9; 1.4] | 2.7 | 1.4 | 1.4 |
| dtcatgard_S | 0.001 | PolicyViolation:rewrite_tunnel | 12 | 98.3 [92.5; 100.0] | 1.1 [0.9; 1.3] | 1.5 | 0.0 | 0.0 |
| dtcatgard_S | 0.001 | PolicyViolation:acl_tamper | 12 | 95.0 [82.5; 100.0] | 1.0 [0.8; 1.2] | 1.3 | 0.0 | 0.0 |
| dtcatgard_S | 0.001 | PolicyViolation:mirror | 12 | 95.8 [85.0; 100.0] | 0.7 [0.4; 1.2] | 1.9 | 0.0 | 0.0 |
| dtcatgard_S | 0.001 | PolicyViolation:hijack | 15 | 100.0 [100.0; 100.0] | 1.6 [1.5; 1.8] | 2.0 | 0.0 | 0.0 |
| dtcatgard_S | 0.001 | PolicyViolation:blackhole | 12 | 95.8 [85.0; 100.0] | 0.9 [0.6; 1.2] | 1.7 | 0.0 | 0.0 |
| dtcatgard_S | 0.001 | all | 372 | 99.3 [98.2; 100.0] | 0.2 [0.1; 0.2] | 1.7 | 14.2 | 0.1 |
| dtcatgard_noS | argmax | DDoS:syn | 8 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.1 | 28.7 | 0.0 |
| dtcatgard_noS | argmax | DDoS:syn_spoof | 8 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.1 | 75.0 | 0.0 |
| dtcatgard_noS | argmax | DDoS:udp | 9 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.1 | 70.0 | 0.0 |
| dtcatgard_noS | argmax | DDoS:udp_fixed | 8 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.2] | 0.4 | 23.8 | 0.0 |
| dtcatgard_noS | argmax | DDoS:icmp | 8 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.3] | 2.2 | 25.0 | 0.0 |
| dtcatgard_noS | argmax | DDoS:http_flood | 26 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.4 | 78.8 | 0.4 |
| dtcatgard_noS | argmax | DDoS:slow_http | 27 | 91.1 [80.8; 98.6] | 0.3 [0.2; 0.4] | 2.3 | 3.3 | 0.7 |
| dtcatgard_noS | argmax | DDoS:pulse | 27 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.2 | 44.1 | 0.7 |
| dtcatgard_noS | argmax | DDoS:reflection | 28 | 76.1 [61.9; 89.2] | 0.2 [0.0; 1.4] | 18.8 | 30.0 | 0.4 |
| dtcatgard_noS | argmax | FlowTableSaturation:burst | 41 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.1 | 46.1 | 0.0 |
| dtcatgard_noS | argmax | FlowTableSaturation:keepalive | 35 | 100.0 [100.0; 100.0] | 0.2 [0.1; 0.2] | 0.5 | 1.4 | 0.0 |
| dtcatgard_noS | argmax | ControlPlaneFlood:unknown_dst | 37 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.2 | 36.2 | 1.1 |
| dtcatgard_noS | argmax | ControlPlaneFlood:arp | 33 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.1] | 0.2 | 30.3 | 0.0 |
| dtcatgard_noS | argmax | PolicyViolation:acl_bypass | 14 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 91.4 | 78.6 |
| dtcatgard_noS | argmax | PolicyViolation:rewrite_tunnel | 12 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 97.5 | 90.0 |
| dtcatgard_noS | argmax | PolicyViolation:acl_tamper | 12 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 95.8 | 90.0 |
| dtcatgard_noS | argmax | PolicyViolation:mirror | 12 | 100.0 [100.0; 100.0] | 0.2 [0.1; 0.3] | 0.4 | 3.3 | 0.0 |
| dtcatgard_noS | argmax | PolicyViolation:hijack | 15 | 100.0 [100.0; 100.0] | 0.3 [0.2; 0.4] | 0.4 | 1.3 | 0.0 |
| dtcatgard_noS | argmax | PolicyViolation:blackhole | 12 | 100.0 [100.0; 100.0] | 0.2 [0.1; 0.3] | 0.5 | 0.0 | 0.0 |
| dtcatgard_noS | argmax | all | 372 | 97.6 [96.1; 98.8] | 0.1 [0.1; 0.1] | 0.5 | 37.5 | 9.0 |
| dtcatgard_noS | 0.01 | DDoS:syn | 8 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.1 | 30.0 | 1.2 |
| dtcatgard_noS | 0.01 | DDoS:syn_spoof | 8 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.1 | 75.0 | 0.0 |
| dtcatgard_noS | 0.01 | DDoS:udp | 9 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.1 | 73.3 | 0.0 |
| dtcatgard_noS | 0.01 | DDoS:udp_fixed | 8 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.3 | 31.2 | 0.0 |
| dtcatgard_noS | 0.01 | DDoS:icmp | 8 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.3] | 2.2 | 27.5 | 0.0 |
| dtcatgard_noS | 0.01 | DDoS:http_flood | 26 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.2 | 82.3 | 0.4 |
| dtcatgard_noS | 0.01 | DDoS:slow_http | 27 | 93.0 [83.5; 99.3] | 0.3 [0.2; 0.4] | 5.5 | 3.3 | 0.7 |
| dtcatgard_noS | 0.01 | DDoS:pulse | 27 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.2 | 48.9 | 0.7 |
| dtcatgard_noS | 0.01 | DDoS:reflection | 28 | 79.6 [66.8; 91.5] | 0.2 [0.0; 1.0] | 23.8 | 32.9 | 0.4 |
| dtcatgard_noS | 0.01 | FlowTableSaturation:burst | 41 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.1 | 51.2 | 0.0 |
| dtcatgard_noS | 0.01 | FlowTableSaturation:keepalive | 35 | 100.0 [100.0; 100.0] | 0.2 [0.1; 0.2] | 0.4 | 2.3 | 0.0 |
| dtcatgard_noS | 0.01 | ControlPlaneFlood:unknown_dst | 37 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.1 | 39.7 | 1.4 |
| dtcatgard_noS | 0.01 | ControlPlaneFlood:arp | 33 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.1] | 0.1 | 31.5 | 0.6 |
| dtcatgard_noS | 0.01 | PolicyViolation:acl_bypass | 14 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 95.0 | 83.6 |
| dtcatgard_noS | 0.01 | PolicyViolation:rewrite_tunnel | 12 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 98.3 | 93.3 |
| dtcatgard_noS | 0.01 | PolicyViolation:acl_tamper | 12 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 95.8 | 92.5 |
| dtcatgard_noS | 0.01 | PolicyViolation:mirror | 12 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.2] | 0.4 | 8.3 | 0.0 |
| dtcatgard_noS | 0.01 | PolicyViolation:hijack | 15 | 100.0 [100.0; 100.0] | 0.3 [0.2; 0.4] | 0.4 | 1.3 | 0.0 |
| dtcatgard_noS | 0.01 | PolicyViolation:blackhole | 12 | 100.0 [100.0; 100.0] | 0.2 [0.1; 0.3] | 0.5 | 0.0 | 0.0 |
| dtcatgard_noS | 0.01 | all | 372 | 98.0 [96.6; 99.1] | 0.1 [0.1; 0.1] | 0.5 | 40.1 | 9.5 |
| dtcatgard_noS | 0.001 | DDoS:syn | 8 | 95.0 [83.8; 100.0] | 0.5 [0.3; 1.0] | 2.4 | 0.0 | 0.0 |
| dtcatgard_noS | 0.001 | DDoS:syn_spoof | 8 | 81.2 [56.2; 100.0] | 0.3 [0.2; 1.1] | 1.5 | 5.0 | 0.0 |
| dtcatgard_noS | 0.001 | DDoS:udp | 9 | 88.9 [70.0; 100.0] | 0.6 [0.3; 1.1] | 3.9 | 1.1 | 0.0 |
| dtcatgard_noS | 0.001 | DDoS:udp_fixed | 8 | 78.8 [55.0; 97.5] | 0.8 [0.3; 1.7] | 2.4 | 0.0 | 0.0 |
| dtcatgard_noS | 0.001 | DDoS:icmp | 8 | 77.5 [53.8; 96.2] | 4.1 [0.6; 9.8] | 14.0 | 0.0 | 0.0 |
| dtcatgard_noS | 0.001 | DDoS:http_flood | 26 | 70.4 [51.1; 87.1] | 1.1 [0.5; 3.5] | 23.0 | 0.0 | 0.0 |
| dtcatgard_noS | 0.001 | DDoS:slow_http | 27 | 81.9 [68.0; 93.8] | 0.9 [0.6; 1.6] | 6.8 | 0.0 | 0.0 |
| dtcatgard_noS | 0.001 | DDoS:pulse | 27 | 81.1 [58.4; 98.6] | 0.9 [0.3; 2.0] | 4.2 | 0.7 | 0.0 |
| dtcatgard_noS | 0.001 | DDoS:reflection | 28 | 50.0 [31.3; 70.0] | 2.4 [1.2; 9.4] | 38.8 | 0.4 | 0.0 |
| dtcatgard_noS | 0.001 | FlowTableSaturation:burst | 41 | 99.5 [98.0; 100.0] | 0.3 [0.2; 0.3] | 0.8 | 1.7 | 0.0 |
| dtcatgard_noS | 0.001 | FlowTableSaturation:keepalive | 35 | 99.7 [98.3; 100.0] | 0.6 [0.4; 0.8] | 2.2 | 0.0 | 0.0 |
| dtcatgard_noS | 0.001 | ControlPlaneFlood:unknown_dst | 37 | 95.4 [85.4; 100.0] | 0.3 [0.2; 0.5] | 1.4 | 0.3 | 0.0 |
| dtcatgard_noS | 0.001 | ControlPlaneFlood:arp | 33 | 99.7 [98.2; 100.0] | 0.3 [0.2; 0.4] | 6.0 | 1.5 | 0.0 |
| dtcatgard_noS | 0.001 | PolicyViolation:acl_bypass | 14 | 88.6 [68.6; 100.0] | 1.0 [0.6; 1.3] | 3.7 | 2.1 | 1.4 |
| dtcatgard_noS | 0.001 | PolicyViolation:rewrite_tunnel | 12 | 87.5 [67.5; 100.0] | 0.9 [0.5; 1.2] | 3.4 | 5.0 | 1.7 |
| dtcatgard_noS | 0.001 | PolicyViolation:acl_tamper | 12 | 86.7 [65.0; 100.0] | 0.9 [0.6; 1.3] | 3.7 | 2.5 | 1.7 |
| dtcatgard_noS | 0.001 | PolicyViolation:mirror | 12 | 84.2 [63.3; 100.0] | 1.5 [1.1; 1.8] | 1.9 | 0.0 | 0.0 |
| dtcatgard_noS | 0.001 | PolicyViolation:hijack | 15 | 88.7 [69.3; 100.0] | 1.5 [1.2; 2.0] | 5.4 | 0.0 | 0.0 |
| dtcatgard_noS | 0.001 | PolicyViolation:blackhole | 12 | 85.0 [69.2; 98.3] | 1.5 [1.2; 1.8] | 3.3 | 0.0 | 0.0 |
| dtcatgard_noS | 0.001 | all | 372 | 86.5 [79.8; 92.1] | 0.6 [0.4; 0.7] | 4.8 | 0.9 | 0.2 |
| rule_s | argmax | DDoS:syn | 8 | 12.5 [0.0; 37.5] | 0.0 [0.0; 0.0] | 0.0 | 12.5 | 12.5 |
| rule_s | argmax | DDoS:syn_spoof | 8 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| rule_s | argmax | DDoS:udp | 9 | 11.1 [0.0; 33.3] | 0.0 [0.0; 0.0] | 0.0 | 11.1 | 11.1 |
| rule_s | argmax | DDoS:udp_fixed | 8 | 12.5 [0.0; 37.5] | 0.0 [0.0; 0.0] | 0.0 | 12.5 | 12.5 |
| rule_s | argmax | DDoS:icmp | 8 | 12.5 [0.0; 37.5] | 0.0 [0.0; 0.0] | 0.0 | 12.5 | 12.5 |
| rule_s | argmax | DDoS:http_flood | 26 | 38.5 [20.7; 60.0] | 0.0 [0.0; 1.3] | 18.3 | 23.1 | 7.7 |
| rule_s | argmax | DDoS:slow_http | 27 | 100.0 [100.0; 100.0] | 0.7 [0.5; 0.8] | 2.9 | 11.1 | 11.1 |
| rule_s | argmax | DDoS:pulse | 27 | 14.8 [0.0; 33.3] | 0.0 [0.0; 14.8] | 14.8 | 7.4 | 7.4 |
| rule_s | argmax | DDoS:reflection | 28 | 14.3 [3.2; 29.6] | 0.0 [0.0; 3.9] | 3.9 | 10.7 | 10.7 |
| rule_s | argmax | FlowTableSaturation:burst | 41 | 7.3 [0.0; 16.3] | 0.0 [0.0; 0.0] | 0.0 | 7.3 | 7.3 |
| rule_s | argmax | FlowTableSaturation:keepalive | 35 | 8.6 [0.0; 17.2] | 0.0 [0.0; 2.2] | 2.2 | 5.7 | 5.7 |
| rule_s | argmax | ControlPlaneFlood:unknown_dst | 37 | 10.8 [2.6; 22.2] | 0.0 [0.0; 1.2] | 1.2 | 8.1 | 8.1 |
| rule_s | argmax | ControlPlaneFlood:arp | 33 | 9.1 [0.0; 21.2] | 0.0 [0.0; 0.0] | 0.0 | 9.1 | 9.1 |
| rule_s | argmax | PolicyViolation:acl_bypass | 14 | 14.3 [0.0; 35.7] | 0.0 [0.0; 0.0] | 0.0 | 14.3 | 14.3 |
| rule_s | argmax | PolicyViolation:rewrite_tunnel | 12 | 16.7 [0.0; 41.7] | 0.0 [0.0; 0.0] | 0.0 | 16.7 | 16.7 |
| rule_s | argmax | PolicyViolation:acl_tamper | 12 | 8.3 [0.0; 25.0] | 0.0 [0.0; 0.0] | 0.0 | 8.3 | 8.3 |
| rule_s | argmax | PolicyViolation:mirror | 12 | 8.3 [0.0; 25.0] | 0.0 [0.0; 0.0] | 0.0 | 8.3 | 8.3 |
| rule_s | argmax | PolicyViolation:hijack | 15 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| rule_s | argmax | PolicyViolation:blackhole | 12 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| rule_s | argmax | all | 372 | 18.3 [10.7; 27.4] | 0.0 [0.0; 0.8] | 3.9 | 9.4 | 8.3 |
| rule_s | 0.01 | DDoS:syn | 8 | 12.5 [0.0; 37.5] | 0.0 [0.0; 0.0] | 0.0 | 12.5 | 12.5 |
| rule_s | 0.01 | DDoS:syn_spoof | 8 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| rule_s | 0.01 | DDoS:udp | 9 | 11.1 [0.0; 33.3] | 0.0 [0.0; 0.0] | 0.0 | 11.1 | 11.1 |
| rule_s | 0.01 | DDoS:udp_fixed | 8 | 12.5 [0.0; 37.5] | 0.0 [0.0; 0.0] | 0.0 | 12.5 | 12.5 |
| rule_s | 0.01 | DDoS:icmp | 8 | 12.5 [0.0; 37.5] | 0.0 [0.0; 0.0] | 0.0 | 12.5 | 12.5 |
| rule_s | 0.01 | DDoS:http_flood | 26 | 38.5 [20.0; 60.0] | 0.0 [0.0; 1.3] | 18.3 | 23.1 | 7.7 |
| rule_s | 0.01 | DDoS:slow_http | 27 | 100.0 [100.0; 100.0] | 0.7 [0.5; 0.8] | 2.9 | 11.1 | 11.1 |
| rule_s | 0.01 | DDoS:pulse | 27 | 14.8 [0.0; 33.3] | 0.0 [0.0; 14.8] | 14.8 | 7.4 | 7.4 |
| rule_s | 0.01 | DDoS:reflection | 28 | 14.3 [3.2; 29.6] | 0.0 [0.0; 3.9] | 3.9 | 10.7 | 10.7 |
| rule_s | 0.01 | FlowTableSaturation:burst | 41 | 7.3 [0.0; 16.2] | 0.0 [0.0; 0.0] | 0.0 | 7.3 | 7.3 |
| rule_s | 0.01 | FlowTableSaturation:keepalive | 35 | 8.6 [0.0; 20.0] | 0.0 [0.0; 2.2] | 2.2 | 5.7 | 5.7 |
| rule_s | 0.01 | ControlPlaneFlood:unknown_dst | 37 | 10.8 [2.6; 22.2] | 0.0 [0.0; 1.2] | 1.2 | 8.1 | 8.1 |
| rule_s | 0.01 | ControlPlaneFlood:arp | 33 | 9.1 [0.0; 21.2] | 0.0 [0.0; 0.0] | 0.0 | 9.1 | 9.1 |
| rule_s | 0.01 | PolicyViolation:acl_bypass | 14 | 14.3 [0.0; 35.7] | 0.0 [0.0; 0.0] | 0.0 | 14.3 | 14.3 |
| rule_s | 0.01 | PolicyViolation:rewrite_tunnel | 12 | 16.7 [0.0; 41.7] | 0.0 [0.0; 0.0] | 0.0 | 16.7 | 16.7 |
| rule_s | 0.01 | PolicyViolation:acl_tamper | 12 | 8.3 [0.0; 25.0] | 0.0 [0.0; 0.0] | 0.0 | 8.3 | 8.3 |
| rule_s | 0.01 | PolicyViolation:mirror | 12 | 8.3 [0.0; 25.0] | 0.0 [0.0; 0.0] | 0.0 | 8.3 | 8.3 |
| rule_s | 0.01 | PolicyViolation:hijack | 15 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| rule_s | 0.01 | PolicyViolation:blackhole | 12 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| rule_s | 0.01 | all | 372 | 18.3 [11.0; 27.4] | 0.0 [0.0; 0.7] | 3.9 | 9.4 | 8.3 |
| rule_s | 0.001 | DDoS:syn | 8 | 12.5 [0.0; 37.5] | 0.0 [0.0; 0.0] | 0.0 | 12.5 | 12.5 |
| rule_s | 0.001 | DDoS:syn_spoof | 8 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| rule_s | 0.001 | DDoS:udp | 9 | 11.1 [0.0; 33.3] | 0.0 [0.0; 0.0] | 0.0 | 11.1 | 11.1 |
| rule_s | 0.001 | DDoS:udp_fixed | 8 | 12.5 [0.0; 37.5] | 0.0 [0.0; 0.0] | 0.0 | 12.5 | 12.5 |
| rule_s | 0.001 | DDoS:icmp | 8 | 12.5 [0.0; 37.5] | 0.0 [0.0; 0.0] | 0.0 | 12.5 | 12.5 |
| rule_s | 0.001 | DDoS:http_flood | 26 | 38.5 [20.0; 59.1] | 0.0 [0.0; 1.3] | 18.3 | 23.1 | 7.7 |
| rule_s | 0.001 | DDoS:slow_http | 27 | 100.0 [100.0; 100.0] | 0.7 [0.5; 0.8] | 2.9 | 11.1 | 11.1 |
| rule_s | 0.001 | DDoS:pulse | 27 | 14.8 [0.0; 32.1] | 0.0 [0.0; 14.8] | 14.8 | 7.4 | 7.4 |
| rule_s | 0.001 | DDoS:reflection | 28 | 14.3 [3.3; 29.6] | 0.0 [0.0; 3.9] | 3.9 | 10.7 | 10.7 |
| rule_s | 0.001 | FlowTableSaturation:burst | 41 | 7.3 [0.0; 16.3] | 0.0 [0.0; 0.0] | 0.0 | 7.3 | 7.3 |
| rule_s | 0.001 | FlowTableSaturation:keepalive | 35 | 8.6 [0.0; 20.0] | 0.0 [0.0; 2.2] | 2.2 | 5.7 | 5.7 |
| rule_s | 0.001 | ControlPlaneFlood:unknown_dst | 37 | 10.8 [2.6; 21.6] | 0.0 [0.0; 1.2] | 1.2 | 8.1 | 8.1 |
| rule_s | 0.001 | ControlPlaneFlood:arp | 33 | 9.1 [0.0; 21.2] | 0.0 [0.0; 0.0] | 0.0 | 9.1 | 9.1 |
| rule_s | 0.001 | PolicyViolation:acl_bypass | 14 | 14.3 [0.0; 35.7] | 0.0 [0.0; 0.0] | 0.0 | 14.3 | 14.3 |
| rule_s | 0.001 | PolicyViolation:rewrite_tunnel | 12 | 16.7 [0.0; 41.7] | 0.0 [0.0; 0.0] | 0.0 | 16.7 | 16.7 |
| rule_s | 0.001 | PolicyViolation:acl_tamper | 12 | 8.3 [0.0; 25.0] | 0.0 [0.0; 0.0] | 0.0 | 8.3 | 8.3 |
| rule_s | 0.001 | PolicyViolation:mirror | 12 | 8.3 [0.0; 25.0] | 0.0 [0.0; 0.0] | 0.0 | 8.3 | 8.3 |
| rule_s | 0.001 | PolicyViolation:hijack | 15 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| rule_s | 0.001 | PolicyViolation:blackhole | 12 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| rule_s | 0.001 | all | 372 | 18.3 [10.8; 27.6] | 0.0 [0.0; 0.7] | 3.9 | 9.4 | 8.3 |

## `d2u`

| Модель | Уровень | Вид | Эпизодов | Найдено, % | Медиана, с | p95, с | На первом окне, % | Тревога до эпизода, % |
|---|---|---|---|---|---|---|---|---|
| dtcatgard_S | argmax | DDoS:slow_http | 24 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.1] | 0.2 | 30.8 | 0.4 |
| dtcatgard_S | argmax | DDoS:slow_post | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.2 | 51.3 | 0.0 |
| dtcatgard_S | argmax | DDoS:slow_read | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 0.0 |
| dtcatgard_S | argmax | DDoS:reflection_np | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 95.8 | 0.0 |
| dtcatgard_S | argmax | DDoS:pulse_feint | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.2 | 70.8 | 0.0 |
| dtcatgard_S | argmax | all | 120 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.2 | 69.8 | 0.1 |
| dtcatgard_S | 0.01 | DDoS:slow_http | 24 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.1 | 46.2 | 1.2 |
| dtcatgard_S | 0.01 | DDoS:slow_post | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.2 | 62.1 | 0.4 |
| dtcatgard_S | 0.01 | DDoS:slow_read | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 0.4 |
| dtcatgard_S | 0.01 | DDoS:reflection_np | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 95.8 | 0.4 |
| dtcatgard_S | 0.01 | DDoS:pulse_feint | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 90.8 | 0.4 |
| dtcatgard_S | 0.01 | all | 120 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 79.0 | 0.6 |
| dtcatgard_S | 0.001 | DDoS:slow_http | 24 | 100.0 [100.0; 100.0] | 0.3 [0.2; 0.4] | 1.1 | 2.1 | 0.0 |
| dtcatgard_S | 0.001 | DDoS:slow_post | 24 | 100.0 [100.0; 100.0] | 0.2 [0.2; 0.3] | 1.0 | 5.0 | 0.0 |
| dtcatgard_S | 0.001 | DDoS:slow_read | 24 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.2] | 0.8 | 33.3 | 0.0 |
| dtcatgard_S | 0.001 | DDoS:reflection_np | 24 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.4 | 41.2 | 0.0 |
| dtcatgard_S | 0.001 | DDoS:pulse_feint | 24 | 85.0 [65.4; 98.8] | 3.7 [0.5; 14.5] | 30.1 | 1.7 | 0.0 |
| dtcatgard_S | 0.001 | all | 120 | 97.0 [92.9; 99.7] | 0.2 [0.1; 0.3] | 6.2 | 16.7 | 0.0 |
| dtcatgard_noS | argmax | DDoS:slow_http | 24 | 94.6 [86.2; 100.0] | 0.5 [0.2; 3.5] | 51.9 | 1.7 | 0.8 |
| dtcatgard_noS | argmax | DDoS:slow_post | 24 | 96.7 [88.8; 100.0] | 0.3 [0.2; 0.6] | 13.1 | 8.8 | 0.0 |
| dtcatgard_noS | argmax | DDoS:slow_read | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 0.0 |
| dtcatgard_noS | argmax | DDoS:reflection_np | 24 | 86.2 [75.0; 95.4] | 6.5 [0.4; 22.5] | 51.6 | 20.4 | 0.0 |
| dtcatgard_noS | argmax | DDoS:pulse_feint | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.2 | 72.9 | 0.8 |
| dtcatgard_noS | argmax | all | 120 | 95.5 [92.8; 97.9] | 0.1 [0.1; 0.2] | 40.1 | 40.8 | 0.3 |
| dtcatgard_noS | 0.01 | DDoS:slow_http | 24 | 95.8 [88.8; 100.0] | 0.4 [0.2; 1.4] | 39.6 | 4.2 | 1.7 |
| dtcatgard_noS | 0.01 | DDoS:slow_post | 24 | 97.5 [91.2; 100.0] | 0.3 [0.2; 0.5] | 12.2 | 10.0 | 0.0 |
| dtcatgard_noS | 0.01 | DDoS:slow_read | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 0.0 |
| dtcatgard_noS | 0.01 | DDoS:reflection_np | 24 | 88.3 [77.9; 96.3] | 4.7 [0.3; 18.2] | 44.0 | 23.8 | 0.0 |
| dtcatgard_noS | 0.01 | DDoS:pulse_feint | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.2 | 77.1 | 1.2 |
| dtcatgard_noS | 0.01 | all | 120 | 96.3 [93.8; 98.4] | 0.1 [0.1; 0.2] | 32.9 | 43.0 | 0.6 |
| dtcatgard_noS | 0.001 | DDoS:slow_http | 24 | 55.8 [37.9; 73.3] | 1.0 [0.7; 5.7] | 73.9 | 0.0 | 0.0 |
| dtcatgard_noS | 0.001 | DDoS:slow_post | 24 | 82.9 [69.6; 93.8] | 1.2 [0.8; 2.4] | 53.1 | 0.0 | 0.0 |
| dtcatgard_noS | 0.001 | DDoS:slow_read | 24 | 82.1 [67.5; 93.3] | 17.5 [0.3; 42.7] | 71.7 | 4.6 | 0.0 |
| dtcatgard_noS | 0.001 | DDoS:reflection_np | 24 | 44.2 [25.8; 63.3] | 5.8 [1.4; 17.3] | 44.1 | 0.0 | 0.0 |
| dtcatgard_noS | 0.001 | DDoS:pulse_feint | 24 | 83.8 [60.8; 99.6] | 1.4 [0.2; 5.5] | 11.1 | 1.7 | 0.0 |
| dtcatgard_noS | 0.001 | all | 120 | 69.8 [59.4; 79.0] | 1.1 [0.6; 4.1] | 64.5 | 1.2 | 0.0 |
| rule_s | argmax | DDoS:slow_http | 24 | 95.8 [87.5; 100.0] | 0.8 [0.6; 1.5] | 2.5 | 4.2 | 4.2 |
| rule_s | argmax | DDoS:slow_post | 24 | 100.0 [100.0; 100.0] | 0.7 [0.5; 1.1] | 3.6 | 4.2 | 4.2 |
| rule_s | argmax | DDoS:slow_read | 24 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.1] | 0.3 | 16.7 | 4.2 |
| rule_s | argmax | DDoS:reflection_np | 24 | 8.3 [0.0; 20.8] | 0.0 [0.0; 4.5] | 4.5 | 4.2 | 4.2 |
| rule_s | argmax | DDoS:pulse_feint | 24 | 8.3 [0.0; 20.8] | 0.0 [0.0; 3.7] | 3.7 | 4.2 | 4.2 |
| rule_s | argmax | all | 120 | 62.5 [58.3; 67.5] | 0.5 [0.2; 0.6] | 3.6 | 6.7 | 4.2 |
| rule_s | 0.01 | DDoS:slow_http | 24 | 95.8 [87.5; 100.0] | 0.8 [0.6; 1.5] | 2.5 | 4.2 | 4.2 |
| rule_s | 0.01 | DDoS:slow_post | 24 | 100.0 [100.0; 100.0] | 0.7 [0.5; 1.1] | 3.6 | 4.2 | 4.2 |
| rule_s | 0.01 | DDoS:slow_read | 24 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.1] | 0.3 | 16.7 | 4.2 |
| rule_s | 0.01 | DDoS:reflection_np | 24 | 8.3 [0.0; 20.8] | 0.0 [0.0; 4.5] | 4.5 | 4.2 | 4.2 |
| rule_s | 0.01 | DDoS:pulse_feint | 24 | 8.3 [0.0; 20.8] | 0.0 [0.0; 3.7] | 3.7 | 4.2 | 4.2 |
| rule_s | 0.01 | all | 120 | 62.5 [58.3; 68.3] | 0.5 [0.2; 0.6] | 3.6 | 6.7 | 4.2 |
| rule_s | 0.001 | DDoS:slow_http | 24 | 95.8 [87.5; 100.0] | 0.8 [0.6; 1.5] | 2.5 | 4.2 | 4.2 |
| rule_s | 0.001 | DDoS:slow_post | 24 | 100.0 [100.0; 100.0] | 0.7 [0.5; 1.1] | 3.6 | 4.2 | 4.2 |
| rule_s | 0.001 | DDoS:slow_read | 24 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.1] | 0.3 | 16.7 | 4.2 |
| rule_s | 0.001 | DDoS:reflection_np | 24 | 8.3 [0.0; 20.8] | 0.0 [0.0; 4.5] | 4.5 | 4.2 | 4.2 |
| rule_s | 0.001 | DDoS:pulse_feint | 24 | 8.3 [0.0; 20.8] | 0.0 [0.0; 3.7] | 3.7 | 4.2 | 4.2 |
| rule_s | 0.001 | all | 120 | 62.5 [58.3; 68.3] | 0.5 [0.2; 0.6] | 3.6 | 6.7 | 4.2 |

## `flash`

| Модель | Уровень | Вид | Эпизодов | Найдено, % | Медиана, с | p95, с | На первом окне, % | Тревога до эпизода, % |
|---|---|---|---|---|---|---|---|---|
| dtcatgard_Sf | argmax | DDoS:http_flood | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 91.3 | 0.0 |
| dtcatgard_Sf | argmax | DDoS:slow_http | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.2 | 62.5 | 0.0 |
| dtcatgard_Sf | argmax | DDoS:slow_post | 24 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.3 | 37.5 | 0.0 |
| dtcatgard_Sf | argmax | DDoS:slow_read | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 99.2 | 0.0 |
| dtcatgard_Sf | argmax | DDoS:reflection_np | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 98.8 | 0.0 |
| dtcatgard_Sf | argmax | DDoS:pulse_feint | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.2 | 52.5 | 0.0 |
| dtcatgard_Sf | argmax | all | 144 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.2 | 73.6 | 0.0 |
| dtcatgard_Sf | 0.01 | DDoS:http_flood | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 99.6 | 0.0 |
| dtcatgard_Sf | 0.01 | DDoS:slow_http | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 80.4 | 0.8 |
| dtcatgard_Sf | 0.01 | DDoS:slow_post | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.2 | 56.7 | 0.0 |
| dtcatgard_Sf | 0.01 | DDoS:slow_read | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 0.4 |
| dtcatgard_Sf | 0.01 | DDoS:reflection_np | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 1.2 |
| dtcatgard_Sf | 0.01 | DDoS:pulse_feint | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 87.5 | 0.4 |
| dtcatgard_Sf | 0.01 | all | 144 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 87.4 | 0.5 |
| dtcatgard_Sf | 0.001 | DDoS:http_flood | 24 | 99.2 [96.2; 100.0] | 0.2 [0.1; 0.3] | 1.3 | 10.8 | 0.0 |
| dtcatgard_Sf | 0.001 | DDoS:slow_http | 24 | 100.0 [100.0; 100.0] | 0.2 [0.2; 0.4] | 0.8 | 2.1 | 0.0 |
| dtcatgard_Sf | 0.001 | DDoS:slow_post | 24 | 100.0 [100.0; 100.0] | 0.3 [0.2; 0.4] | 0.8 | 0.8 | 0.0 |
| dtcatgard_Sf | 0.001 | DDoS:slow_read | 24 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.4] | 0.9 | 21.7 | 0.0 |
| dtcatgard_Sf | 0.001 | DDoS:reflection_np | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.2 | 43.8 | 0.0 |
| dtcatgard_Sf | 0.001 | DDoS:pulse_feint | 24 | 95.4 [87.1; 100.0] | 2.1 [0.7; 4.8] | 20.0 | 0.4 | 0.0 |
| dtcatgard_Sf | 0.001 | all | 144 | 99.1 [97.7; 100.0] | 0.2 [0.1; 0.3] | 5.1 | 13.3 | 0.0 |
| dtcatgard_noSf | argmax | DDoS:http_flood | 24 | 96.7 [88.8; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 89.6 | 0.0 |
| dtcatgard_noSf | argmax | DDoS:slow_http | 24 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.3] | 6.2 | 11.7 | 0.0 |
| dtcatgard_noSf | argmax | DDoS:slow_post | 24 | 100.0 [100.0; 100.0] | 0.2 [0.1; 0.5] | 13.8 | 7.5 | 0.4 |
| dtcatgard_noSf | argmax | DDoS:slow_read | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 99.6 | 1.2 |
| dtcatgard_noSf | argmax | DDoS:reflection_np | 24 | 84.2 [71.2; 94.2] | 4.1 [0.1; 11.2] | 41.0 | 27.1 | 0.0 |
| dtcatgard_noSf | argmax | DDoS:pulse_feint | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.2 | 55.0 | 4.2 |
| dtcatgard_noSf | argmax | all | 144 | 96.8 [94.5; 98.7] | 0.1 [0.0; 0.1] | 17.6 | 48.4 | 1.0 |
| dtcatgard_noSf | 0.01 | DDoS:http_flood | 24 | 97.1 [90.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 92.5 | 0.0 |
| dtcatgard_noSf | 0.01 | DDoS:slow_http | 24 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.3] | 5.2 | 13.3 | 0.0 |
| dtcatgard_noSf | 0.01 | DDoS:slow_post | 24 | 100.0 [100.0; 100.0] | 0.2 [0.1; 0.4] | 7.1 | 10.0 | 0.4 |
| dtcatgard_noSf | 0.01 | DDoS:slow_read | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 1.2 |
| dtcatgard_noSf | 0.01 | DDoS:reflection_np | 24 | 86.7 [74.2; 95.8] | 2.5 [0.0; 8.6] | 37.9 | 33.3 | 0.0 |
| dtcatgard_noSf | 0.01 | DDoS:pulse_feint | 24 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.2 | 60.4 | 4.2 |
| dtcatgard_noSf | 0.01 | all | 144 | 97.3 [95.1; 99.0] | 0.0 [0.0; 0.1] | 12.6 | 51.6 | 1.0 |
| dtcatgard_noSf | 0.001 | DDoS:http_flood | 24 | 81.7 [66.7; 93.8] | 0.8 [0.3; 2.0] | 11.4 | 4.6 | 0.0 |
| dtcatgard_noSf | 0.001 | DDoS:slow_http | 24 | 88.8 [77.1; 97.5] | 0.6 [0.4; 1.1] | 14.6 | 0.0 | 0.0 |
| dtcatgard_noSf | 0.001 | DDoS:slow_post | 24 | 82.9 [67.9; 95.8] | 1.2 [0.6; 2.4] | 33.0 | 0.0 | 0.0 |
| dtcatgard_noSf | 0.001 | DDoS:slow_read | 24 | 77.1 [58.3; 92.1] | 11.1 [0.3; 29.1] | 43.1 | 8.3 | 0.0 |
| dtcatgard_noSf | 0.001 | DDoS:reflection_np | 24 | 37.1 [20.8; 55.0] | 7.8 [1.6; 19.4] | 34.4 | 0.0 | 0.0 |
| dtcatgard_noSf | 0.001 | DDoS:pulse_feint | 24 | 97.9 [92.5; 100.0] | 0.9 [0.3; 2.1] | 5.5 | 0.0 | 0.0 |
| dtcatgard_noSf | 0.001 | all | 144 | 77.6 [69.9; 84.4] | 0.7 [0.4; 1.2] | 31.4 | 2.2 | 0.0 |
| rule_s | argmax | DDoS:http_flood | 24 | 62.5 [41.7; 83.3] | 0.1 [0.0; 1.3] | 21.9 | 25.0 | 12.5 |
| rule_s | argmax | DDoS:slow_http | 24 | 100.0 [100.0; 100.0] | 0.3 [0.2; 0.7] | 2.0 | 25.0 | 25.0 |
| rule_s | argmax | DDoS:slow_post | 24 | 100.0 [100.0; 100.0] | 0.6 [0.3; 1.1] | 1.9 | 16.7 | 16.7 |
| rule_s | argmax | DDoS:slow_read | 24 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.2] | 0.4 | 20.8 | 16.7 |
| rule_s | argmax | DDoS:reflection_np | 24 | 29.2 [12.5; 50.0] | 0.0 [0.0; 29.7] | 48.8 | 16.7 | 16.7 |
| rule_s | argmax | DDoS:pulse_feint | 24 | 33.3 [16.7; 54.2] | 0.0 [0.0; 47.7] | 52.0 | 16.7 | 16.7 |
| rule_s | argmax | all | 144 | 70.8 [63.2; 78.5] | 0.3 [0.1; 0.4] | 20.2 | 20.1 | 17.4 |
| rule_s | 0.01 | DDoS:http_flood | 24 | 62.5 [41.7; 83.3] | 0.1 [0.0; 1.3] | 21.9 | 25.0 | 12.5 |
| rule_s | 0.01 | DDoS:slow_http | 24 | 100.0 [100.0; 100.0] | 0.3 [0.1; 0.7] | 2.0 | 25.0 | 25.0 |
| rule_s | 0.01 | DDoS:slow_post | 24 | 100.0 [100.0; 100.0] | 0.6 [0.3; 1.1] | 1.9 | 16.7 | 16.7 |
| rule_s | 0.01 | DDoS:slow_read | 24 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.2] | 0.4 | 20.8 | 16.7 |
| rule_s | 0.01 | DDoS:reflection_np | 24 | 29.2 [12.5; 50.0] | 0.0 [0.0; 29.7] | 48.8 | 16.7 | 16.7 |
| rule_s | 0.01 | DDoS:pulse_feint | 24 | 33.3 [16.7; 54.2] | 0.0 [0.0; 47.7] | 52.0 | 16.7 | 16.7 |
| rule_s | 0.01 | all | 144 | 70.8 [63.2; 79.2] | 0.3 [0.1; 0.4] | 20.2 | 20.1 | 17.4 |
| rule_s | 0.001 | DDoS:http_flood | 24 | 62.5 [41.7; 83.3] | 0.1 [0.0; 1.3] | 21.9 | 25.0 | 12.5 |
| rule_s | 0.001 | DDoS:slow_http | 24 | 100.0 [100.0; 100.0] | 0.3 [0.2; 0.7] | 2.0 | 25.0 | 25.0 |
| rule_s | 0.001 | DDoS:slow_post | 24 | 100.0 [100.0; 100.0] | 0.6 [0.3; 1.1] | 1.9 | 16.7 | 16.7 |
| rule_s | 0.001 | DDoS:slow_read | 24 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.2] | 0.4 | 20.8 | 16.7 |
| rule_s | 0.001 | DDoS:reflection_np | 24 | 29.2 [12.5; 50.0] | 0.0 [0.0; 29.7] | 48.8 | 16.7 | 16.7 |
| rule_s | 0.001 | DDoS:pulse_feint | 24 | 33.3 [16.7; 54.2] | 0.0 [0.0; 47.7] | 52.0 | 16.7 | 16.7 |
| rule_s | 0.001 | all | 144 | 70.8 [63.2; 79.2] | 0.3 [0.1; 0.4] | 20.2 | 20.1 | 17.4 |

## `random`

| Модель | Уровень | Вид | Эпизодов | Найдено, % | Медиана, с | p95, с | На первом окне, % | Тревога до эпизода, % |
|---|---|---|---|---|---|---|---|---|
| dtcatgard_Sr | argmax | DDoS:http_flood | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 80.1 | 0.0 |
| dtcatgard_Sr | argmax | DDoS:slow_http | 96 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.3 | 37.6 | 0.0 |
| dtcatgard_Sr | argmax | DDoS:slow_post | 96 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.2 | 37.8 | 0.0 |
| dtcatgard_Sr | argmax | DDoS:slow_read | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 1.2 | 87.9 | 0.0 |
| dtcatgard_Sr | argmax | DDoS:reflection_np | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 0.0 |
| dtcatgard_Sr | argmax | DDoS:pulse_feint | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.2 | 52.6 | 0.0 |
| dtcatgard_Sr | argmax | DDoS:mimic_flood | 96 | 79.9 [67.5; 90.7] | 1.6 [0.4; 3.1] | 13.9 | 6.7 | 0.0 |
| dtcatgard_Sr | argmax | all | 672 | 97.1 [95.4; 98.7] | 0.0 [0.0; 0.0] | 2.5 | 57.5 | 0.0 |
| dtcatgard_Sr | 0.01 | DDoS:http_flood | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 95.3 | 0.2 |
| dtcatgard_Sr | 0.01 | DDoS:slow_http | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.2 | 56.5 | 0.2 |
| dtcatgard_Sr | 0.01 | DDoS:slow_post | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.2 | 59.9 | 0.7 |
| dtcatgard_Sr | 0.01 | DDoS:slow_read | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 98.0 | 0.1 |
| dtcatgard_Sr | 0.01 | DDoS:reflection_np | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 0.2 |
| dtcatgard_Sr | 0.01 | DDoS:pulse_feint | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 93.5 | 0.0 |
| dtcatgard_Sr | 0.01 | DDoS:mimic_flood | 96 | 94.4 [89.0; 98.4] | 0.1 [0.1; 0.1] | 4.2 | 34.1 | 0.1 |
| dtcatgard_Sr | 0.01 | all | 672 | 99.2 [98.4; 99.8] | 0.0 [0.0; 0.0] | 0.4 | 76.8 | 0.2 |
| dtcatgard_Sr | 0.001 | DDoS:http_flood | 96 | 99.8 [99.1; 100.0] | 0.6 [0.3; 0.9] | 3.8 | 2.0 | 0.0 |
| dtcatgard_Sr | 0.001 | DDoS:slow_http | 96 | 100.0 [100.0; 100.0] | 0.6 [0.4; 0.9] | 1.7 | 0.0 | 0.0 |
| dtcatgard_Sr | 0.001 | DDoS:slow_post | 96 | 100.0 [100.0; 100.0] | 0.6 [0.4; 0.8] | 1.3 | 0.0 | 0.0 |
| dtcatgard_Sr | 0.001 | DDoS:slow_read | 96 | 82.9 [61.7; 98.2] | 9.9 [1.4; 32.6] | 45.0 | 11.5 | 0.0 |
| dtcatgard_Sr | 0.001 | DDoS:reflection_np | 96 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.2] | 0.3 | 29.2 | 0.0 |
| dtcatgard_Sr | 0.001 | DDoS:pulse_feint | 96 | 81.1 [55.5; 99.1] | 8.1 [1.5; 17.8] | 25.9 | 0.6 | 0.0 |
| dtcatgard_Sr | 0.001 | DDoS:mimic_flood | 96 | 27.2 [9.0; 49.2] | 10.6 [7.9; 26.7] | 28.6 | 0.0 | 0.0 |
| dtcatgard_Sr | 0.001 | all | 672 | 84.4 [78.2; 89.2] | 0.6 [0.3; 0.9] | 24.2 | 6.2 | 0.0 |
| dtcatgard_Sr | matched | DDoS:http_flood | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 99.7 | 58.1 |
| dtcatgard_Sr | matched | DDoS:slow_http | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 87.9 | 57.4 |
| dtcatgard_Sr | matched | DDoS:slow_post | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 88.9 | 55.4 |
| dtcatgard_Sr | matched | DDoS:slow_read | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 55.7 |
| dtcatgard_Sr | matched | DDoS:reflection_np | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 49.7 |
| dtcatgard_Sr | matched | DDoS:pulse_feint | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 99.7 | 57.4 |
| dtcatgard_Sr | matched | DDoS:mimic_flood | 96 | 99.4 [97.9; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 82.0 | 52.1 |
| dtcatgard_Sr | matched | all | 672 | 99.9 [99.7; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 94.0 | 55.1 |
| dtcatgard_noSr | argmax | DDoS:http_flood | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 1.5 | 76.9 | 0.2 |
| dtcatgard_noSr | argmax | DDoS:slow_http | 96 | 97.2 [94.1; 99.3] | 0.4 [0.3; 0.6] | 25.0 | 3.6 | 0.1 |
| dtcatgard_noSr | argmax | DDoS:slow_post | 96 | 98.5 [96.2; 100.0] | 0.4 [0.3; 0.7] | 9.3 | 3.6 | 0.1 |
| dtcatgard_noSr | argmax | DDoS:slow_read | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 98.8 | 0.1 |
| dtcatgard_noSr | argmax | DDoS:reflection_np | 96 | 73.2 [64.6; 81.1] | 0.5 [0.2; 1.9] | 40.8 | 24.5 | 0.1 |
| dtcatgard_noSr | argmax | DDoS:pulse_feint | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.2 | 58.6 | 0.0 |
| dtcatgard_noSr | argmax | DDoS:mimic_flood | 96 | 82.0 [74.0; 89.0] | 0.1 [0.1; 0.2] | 5.6 | 13.2 | 0.2 |
| dtcatgard_noSr | argmax | all | 672 | 93.0 [91.2; 94.6] | 0.1 [0.1; 0.1] | 11.3 | 39.9 | 0.1 |
| dtcatgard_noSr | 0.01 | DDoS:http_flood | 96 | 99.9 [99.4; 100.0] | 0.0 [0.0; 0.0] | 0.8 | 81.5 | 0.2 |
| dtcatgard_noSr | 0.01 | DDoS:slow_http | 96 | 98.0 [95.2; 99.8] | 0.4 [0.3; 0.6] | 20.0 | 4.8 | 0.1 |
| dtcatgard_noSr | 0.01 | DDoS:slow_post | 96 | 98.5 [96.1; 100.0] | 0.4 [0.3; 0.6] | 9.0 | 4.6 | 0.1 |
| dtcatgard_noSr | 0.01 | DDoS:slow_read | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 99.6 | 0.0 |
| dtcatgard_noSr | 0.01 | DDoS:reflection_np | 96 | 74.7 [65.6; 82.7] | 0.4 [0.1; 1.6] | 39.8 | 29.2 | 0.1 |
| dtcatgard_noSr | 0.01 | DDoS:pulse_feint | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.2 | 62.0 | 0.0 |
| dtcatgard_noSr | 0.01 | DDoS:mimic_flood | 96 | 83.0 [74.6; 90.0] | 0.1 [0.1; 0.1] | 6.9 | 16.7 | 0.2 |
| dtcatgard_noSr | 0.01 | all | 672 | 93.5 [91.6; 95.1] | 0.1 [0.1; 0.1] | 10.2 | 42.6 | 0.1 |
| dtcatgard_noSr | 0.001 | DDoS:http_flood | 96 | 82.9 [72.6; 91.2] | 0.8 [0.5; 1.3] | 13.9 | 0.1 | 0.0 |
| dtcatgard_noSr | 0.001 | DDoS:slow_http | 96 | 79.0 [70.8; 86.6] | 2.4 [1.9; 3.3] | 23.1 | 0.0 | 0.0 |
| dtcatgard_noSr | 0.001 | DDoS:slow_post | 96 | 91.6 [86.1; 96.0] | 2.8 [2.0; 4.1] | 27.9 | 0.0 | 0.0 |
| dtcatgard_noSr | 0.001 | DDoS:slow_read | 96 | 73.0 [61.1; 83.6] | 9.8 [1.6; 26.3] | 98.7 | 0.3 | 0.0 |
| dtcatgard_noSr | 0.001 | DDoS:reflection_np | 96 | 49.1 [39.1; 59.4] | 2.4 [1.3; 7.9] | 42.6 | 0.1 | 0.0 |
| dtcatgard_noSr | 0.001 | DDoS:pulse_feint | 96 | 98.0 [94.1; 100.0] | 0.7 [0.3; 1.6] | 7.9 | 0.2 | 0.0 |
| dtcatgard_noSr | 0.001 | DDoS:mimic_flood | 96 | 14.0 [7.9; 21.0] | 10.9 [4.1; 21.0] | 40.0 | 0.0 | 0.0 |
| dtcatgard_noSr | 0.001 | all | 672 | 69.6 [64.9; 73.8] | 1.4 [0.9; 2.1] | 42.5 | 0.1 | 0.0 |
| dtcatgard_noSr | matched | DDoS:http_flood | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 96.5 | 2.7 |
| dtcatgard_noSr | matched | DDoS:slow_http | 96 | 99.6 [98.3; 100.0] | 0.1 [0.1; 0.2] | 4.9 | 23.6 | 3.4 |
| dtcatgard_noSr | matched | DDoS:slow_post | 96 | 99.3 [97.5; 100.0] | 0.1 [0.1; 0.2] | 3.8 | 21.0 | 2.5 |
| dtcatgard_noSr | matched | DDoS:slow_read | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 3.0 |
| dtcatgard_noSr | matched | DDoS:reflection_np | 96 | 94.5 [90.4; 97.6] | 0.1 [0.0; 0.3] | 30.7 | 50.5 | 1.8 |
| dtcatgard_noSr | matched | DDoS:pulse_feint | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 81.8 | 2.8 |
| dtcatgard_noSr | matched | DDoS:mimic_flood | 96 | 94.6 [89.7; 98.3] | 0.1 [0.0; 0.1] | 0.6 | 45.2 | 2.9 |
| dtcatgard_noSr | matched | all | 672 | 98.3 [97.1; 99.2] | 0.0 [0.0; 0.0] | 3.1 | 59.8 | 2.7 |
| ens_Sr | argmax | DDoS:http_flood | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 86.5 | 0.0 |
| ens_Sr | argmax | DDoS:slow_http | 96 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.3 | 40.6 | 0.0 |
| ens_Sr | argmax | DDoS:slow_post | 96 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.1] | 0.2 | 37.5 | 0.0 |
| ens_Sr | argmax | DDoS:slow_read | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 97.9 | 0.0 |
| ens_Sr | argmax | DDoS:reflection_np | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 0.0 |
| ens_Sr | argmax | DDoS:pulse_feint | 96 | 100.0 [100.0; 100.0] | 0.1 [0.0; 0.1] | 0.2 | 43.8 | 0.0 |
| ens_Sr | argmax | DDoS:mimic_flood | 96 | 65.6 [56.2; 75.0] | 5.2 [0.9; 6.3] | 12.6 | 1.0 | 0.0 |
| ens_Sr | argmax | all | 672 | 95.1 [93.8; 96.4] | 0.0 [0.0; 0.0] | 5.2 | 58.2 | 0.0 |
| ens_Sr | 0.01 | DDoS:http_flood | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 99.0 | 0.0 |
| ens_Sr | 0.01 | DDoS:slow_http | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.2 | 62.5 | 0.0 |
| ens_Sr | 0.01 | DDoS:slow_post | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 68.8 | 0.0 |
| ens_Sr | 0.01 | DDoS:slow_read | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 0.0 |
| ens_Sr | 0.01 | DDoS:reflection_np | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 0.0 |
| ens_Sr | 0.01 | DDoS:pulse_feint | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 99.0 | 0.0 |
| ens_Sr | 0.01 | DDoS:mimic_flood | 96 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.1] | 0.2 | 36.5 | 0.0 |
| ens_Sr | 0.01 | all | 672 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 80.8 | 0.0 |
| ens_Sr | 0.001 | DDoS:http_flood | 96 | 99.0 [96.9; 100.0] | 0.3 [0.3; 0.4] | 3.0 | 0.0 | 0.0 |
| ens_Sr | 0.001 | DDoS:slow_http | 96 | 100.0 [100.0; 100.0] | 0.5 [0.5; 0.7] | 1.8 | 0.0 | 0.0 |
| ens_Sr | 0.001 | DDoS:slow_post | 96 | 100.0 [100.0; 100.0] | 0.5 [0.4; 0.5] | 1.3 | 0.0 | 0.0 |
| ens_Sr | 0.001 | DDoS:slow_read | 96 | 32.3 [22.9; 41.7] | 61.0 [0.3; 80.6] | 113.3 | 0.0 | 0.0 |
| ens_Sr | 0.001 | DDoS:reflection_np | 96 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.1] | 0.1 | 22.9 | 0.0 |
| ens_Sr | 0.001 | DDoS:pulse_feint | 96 | 100.0 [100.0; 100.0] | 2.0 [0.6; 2.7] | 8.6 | 0.0 | 0.0 |
| ens_Sr | 0.001 | DDoS:mimic_flood | 96 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| ens_Sr | 0.001 | all | 672 | 75.9 [74.6; 77.2] | 0.4 [0.4; 0.4] | 8.6 | 3.3 | 0.0 |
| ens_Sr | matched | DDoS:http_flood | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 46.9 |
| ens_Sr | matched | DDoS:slow_http | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 93.8 | 49.0 |
| ens_Sr | matched | DDoS:slow_post | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 90.6 | 43.8 |
| ens_Sr | matched | DDoS:slow_read | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 51.0 |
| ens_Sr | matched | DDoS:reflection_np | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 33.3 |
| ens_Sr | matched | DDoS:pulse_feint | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 47.9 |
| ens_Sr | matched | DDoS:mimic_flood | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 86.5 | 36.5 |
| ens_Sr | matched | all | 672 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 95.8 | 44.0 |
| ens_noSr | argmax | DDoS:http_flood | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.4 | 74.0 | 0.0 |
| ens_noSr | argmax | DDoS:slow_http | 96 | 94.8 [89.6; 99.0] | 0.4 [0.3; 0.6] | 25.0 | 1.0 | 0.0 |
| ens_noSr | argmax | DDoS:slow_post | 96 | 97.9 [94.8; 100.0] | 0.4 [0.3; 0.7] | 8.0 | 0.0 | 0.0 |
| ens_noSr | argmax | DDoS:slow_read | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 0.0 |
| ens_noSr | argmax | DDoS:reflection_np | 96 | 66.7 [57.3; 76.0] | 0.4 [0.1; 2.0] | 38.7 | 21.9 | 0.0 |
| ens_noSr | argmax | DDoS:pulse_feint | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.1] | 0.2 | 57.3 | 0.0 |
| ens_noSr | argmax | DDoS:mimic_flood | 96 | 72.9 [63.5; 81.2] | 0.1 [0.1; 0.2] | 4.0 | 8.3 | 0.0 |
| ens_noSr | argmax | all | 672 | 90.3 [88.4; 92.3] | 0.1 [0.1; 0.1] | 8.9 | 37.5 | 0.0 |
| ens_noSr | 0.01 | DDoS:http_flood | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.2 | 93.8 | 0.0 |
| ens_noSr | 0.01 | DDoS:slow_http | 96 | 99.0 [96.9; 100.0] | 0.2 [0.2; 0.3] | 9.4 | 6.2 | 0.0 |
| ens_noSr | 0.01 | DDoS:slow_post | 96 | 99.0 [96.9; 100.0] | 0.2 [0.2; 0.4] | 7.3 | 7.3 | 0.0 |
| ens_noSr | 0.01 | DDoS:slow_read | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 0.0 |
| ens_noSr | 0.01 | DDoS:reflection_np | 96 | 78.1 [69.8; 86.5] | 0.3 [0.0; 1.2] | 41.8 | 35.4 | 0.0 |
| ens_noSr | 0.01 | DDoS:pulse_feint | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 69.8 | 0.0 |
| ens_noSr | 0.01 | DDoS:mimic_flood | 96 | 90.6 [84.4; 95.8] | 0.1 [0.1; 0.1] | 0.4 | 18.8 | 0.0 |
| ens_noSr | 0.01 | all | 672 | 95.2 [93.8; 96.6] | 0.1 [0.0; 0.1] | 7.9 | 47.3 | 0.0 |
| ens_noSr | 0.001 | DDoS:http_flood | 96 | 83.3 [76.0; 90.6] | 0.6 [0.5; 1.9] | 19.5 | 0.0 | 0.0 |
| ens_noSr | 0.001 | DDoS:slow_http | 96 | 69.8 [60.4; 79.2] | 2.6 [2.0; 3.8] | 20.3 | 0.0 | 0.0 |
| ens_noSr | 0.001 | DDoS:slow_post | 96 | 87.5 [80.2; 93.8] | 3.3 [2.1; 5.0] | 35.4 | 0.0 | 0.0 |
| ens_noSr | 0.001 | DDoS:slow_read | 96 | 81.2 [72.9; 88.5] | 0.4 [0.3; 0.4] | 100.4 | 0.0 | 0.0 |
| ens_noSr | 0.001 | DDoS:reflection_np | 96 | 36.5 [27.1; 45.8] | 1.7 [0.7; 8.1] | 35.3 | 0.0 | 0.0 |
| ens_noSr | 0.001 | DDoS:pulse_feint | 96 | 100.0 [100.0; 100.0] | 0.2 [0.2; 0.3] | 0.5 | 0.0 | 0.0 |
| ens_noSr | 0.001 | DDoS:mimic_flood | 96 | 1.0 [0.0; 3.1] | 38.6 [38.6; 38.6] | 38.6 | 0.0 | 0.0 |
| ens_noSr | 0.001 | all | 672 | 65.6 [62.9; 68.3] | 0.8 [0.6; 1.1] | 29.0 | 0.0 | 0.0 |
| ens_noSr | matched | DDoS:http_flood | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 3.1 |
| ens_noSr | matched | DDoS:slow_http | 96 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.1] | 4.5 | 21.9 | 1.0 |
| ens_noSr | matched | DDoS:slow_post | 96 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.1] | 2.2 | 22.9 | 0.0 |
| ens_noSr | matched | DDoS:slow_read | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.0 | 100.0 | 0.0 |
| ens_noSr | matched | DDoS:reflection_np | 96 | 93.8 [88.5; 97.9] | 0.0 [0.0; 0.0] | 27.3 | 56.2 | 0.0 |
| ens_noSr | matched | DDoS:pulse_feint | 96 | 100.0 [100.0; 100.0] | 0.0 [0.0; 0.0] | 0.1 | 90.6 | 1.0 |
| ens_noSr | matched | DDoS:mimic_flood | 96 | 97.9 [94.8; 100.0] | 0.1 [0.0; 0.1] | 0.3 | 47.9 | 1.0 |
| ens_noSr | matched | all | 672 | 98.8 [97.9; 99.6] | 0.0 [0.0; 0.0] | 1.1 | 62.8 | 0.9 |
| rule_s | argmax | DDoS:http_flood | 96 | 55.2 [44.8; 64.6] | 0.0 [0.0; 0.0] | 20.0 | 36.5 | 17.7 |
| rule_s | argmax | DDoS:slow_http | 96 | 100.0 [100.0; 100.0] | 0.7 [0.5; 0.9] | 3.3 | 16.7 | 16.7 |
| rule_s | argmax | DDoS:slow_post | 96 | 100.0 [100.0; 100.0] | 0.7 [0.5; 0.9] | 2.3 | 15.6 | 15.6 |
| rule_s | argmax | DDoS:slow_read | 96 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.1] | 0.4 | 20.8 | 17.7 |
| rule_s | argmax | DDoS:reflection_np | 96 | 21.9 [13.5; 30.2] | 0.0 [0.0; 0.0] | 18.1 | 16.7 | 16.7 |
| rule_s | argmax | DDoS:pulse_feint | 96 | 20.8 [12.5; 29.2] | 0.0 [0.0; 0.0] | 9.6 | 17.7 | 15.6 |
| rule_s | argmax | DDoS:mimic_flood | 96 | 95.8 [91.7; 99.0] | 0.4 [0.4; 0.5] | 1.4 | 17.7 | 17.7 |
| rule_s | argmax | all | 672 | 70.5 [67.3; 74.1] | 0.3 [0.2; 0.4] | 2.8 | 20.2 | 16.8 |
| rule_s | 0.01 | DDoS:http_flood | 96 | 55.2 [44.8; 65.6] | 0.0 [0.0; 0.0] | 20.0 | 36.5 | 17.7 |
| rule_s | 0.01 | DDoS:slow_http | 96 | 100.0 [100.0; 100.0] | 0.7 [0.5; 0.9] | 3.3 | 16.7 | 16.7 |
| rule_s | 0.01 | DDoS:slow_post | 96 | 100.0 [100.0; 100.0] | 0.7 [0.5; 0.9] | 2.3 | 15.6 | 15.6 |
| rule_s | 0.01 | DDoS:slow_read | 96 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.1] | 0.4 | 20.8 | 17.7 |
| rule_s | 0.01 | DDoS:reflection_np | 96 | 21.9 [13.5; 30.2] | 0.0 [0.0; 0.0] | 18.1 | 16.7 | 16.7 |
| rule_s | 0.01 | DDoS:pulse_feint | 96 | 20.8 [13.5; 29.2] | 0.0 [0.0; 0.0] | 9.6 | 17.7 | 15.6 |
| rule_s | 0.01 | DDoS:mimic_flood | 96 | 95.8 [91.7; 99.0] | 0.4 [0.4; 0.5] | 1.4 | 17.7 | 17.7 |
| rule_s | 0.01 | all | 672 | 70.5 [67.3; 74.0] | 0.3 [0.2; 0.4] | 2.8 | 20.2 | 16.8 |
| rule_s | 0.001 | DDoS:http_flood | 96 | 55.2 [44.8; 64.6] | 0.0 [0.0; 0.0] | 20.0 | 36.5 | 17.7 |
| rule_s | 0.001 | DDoS:slow_http | 96 | 100.0 [100.0; 100.0] | 0.7 [0.5; 0.8] | 3.3 | 16.7 | 16.7 |
| rule_s | 0.001 | DDoS:slow_post | 96 | 100.0 [100.0; 100.0] | 0.7 [0.5; 0.9] | 2.3 | 15.6 | 15.6 |
| rule_s | 0.001 | DDoS:slow_read | 96 | 100.0 [100.0; 100.0] | 0.1 [0.1; 0.1] | 0.4 | 20.8 | 17.7 |
| rule_s | 0.001 | DDoS:reflection_np | 96 | 21.9 [13.5; 30.2] | 0.0 [0.0; 0.0] | 18.1 | 16.7 | 16.7 |
| rule_s | 0.001 | DDoS:pulse_feint | 96 | 20.8 [12.5; 29.2] | 0.0 [0.0; 0.0] | 9.6 | 17.7 | 15.6 |
| rule_s | 0.001 | DDoS:mimic_flood | 96 | 95.8 [91.7; 99.0] | 0.4 [0.4; 0.5] | 1.4 | 17.7 | 17.7 |
| rule_s | 0.001 | all | 672 | 70.5 [67.3; 74.0] | 0.3 [0.2; 0.4] | 2.8 | 20.2 | 16.8 |
| rule_s_val | argmax | DDoS:http_flood | 96 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| rule_s_val | argmax | DDoS:slow_http | 96 | 39.6 [30.2; 49.0] | 8.4 [7.2; 9.5] | 35.4 | 0.0 | 0.0 |
| rule_s_val | argmax | DDoS:slow_post | 96 | 67.7 [58.3; 77.1] | 6.8 [5.5; 9.1] | 33.1 | 0.0 | 0.0 |
| rule_s_val | argmax | DDoS:slow_read | 96 | 80.2 [71.9; 87.5] | 3.6 [2.3; 3.8] | 66.8 | 0.0 | 0.0 |
| rule_s_val | argmax | DDoS:reflection_np | 96 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| rule_s_val | argmax | DDoS:pulse_feint | 96 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| rule_s_val | argmax | DDoS:mimic_flood | 96 | 5.2 [1.0; 10.4] | 12.2 [4.5; 12.7] | 12.7 | 0.0 | 0.0 |
| rule_s_val | argmax | all | 672 | 27.5 [25.4; 29.8] | 5.9 [5.1; 7.3] | 53.3 | 0.0 | 0.0 |
| rule_s_val | 0.01 | DDoS:http_flood | 96 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| rule_s_val | 0.01 | DDoS:slow_http | 96 | 39.6 [30.2; 49.0] | 8.4 [7.2; 9.5] | 35.4 | 0.0 | 0.0 |
| rule_s_val | 0.01 | DDoS:slow_post | 96 | 67.7 [58.3; 77.1] | 6.8 [5.5; 9.1] | 33.1 | 0.0 | 0.0 |
| rule_s_val | 0.01 | DDoS:slow_read | 96 | 80.2 [71.9; 87.5] | 3.6 [2.3; 3.8] | 66.8 | 0.0 | 0.0 |
| rule_s_val | 0.01 | DDoS:reflection_np | 96 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| rule_s_val | 0.01 | DDoS:pulse_feint | 96 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| rule_s_val | 0.01 | DDoS:mimic_flood | 96 | 5.2 [1.0; 10.4] | 12.2 [4.5; 12.7] | 12.7 | 0.0 | 0.0 |
| rule_s_val | 0.01 | all | 672 | 27.5 [25.4; 29.6] | 5.9 [5.1; 7.3] | 53.3 | 0.0 | 0.0 |
| rule_s_val | 0.001 | DDoS:http_flood | 96 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| rule_s_val | 0.001 | DDoS:slow_http | 96 | 39.6 [30.2; 50.0] | 8.4 [7.2; 9.5] | 35.4 | 0.0 | 0.0 |
| rule_s_val | 0.001 | DDoS:slow_post | 96 | 67.7 [58.3; 77.1] | 6.8 [5.5; 9.1] | 33.1 | 0.0 | 0.0 |
| rule_s_val | 0.001 | DDoS:slow_read | 96 | 80.2 [71.9; 87.5] | 3.6 [2.3; 3.8] | 66.8 | 0.0 | 0.0 |
| rule_s_val | 0.001 | DDoS:reflection_np | 96 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| rule_s_val | 0.001 | DDoS:pulse_feint | 96 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| rule_s_val | 0.001 | DDoS:mimic_flood | 96 | 5.2 [1.0; 10.4] | 12.2 [4.5; 12.7] | 12.7 | 0.0 | 0.0 |
| rule_s_val | 0.001 | all | 672 | 27.5 [25.3; 29.6] | 5.9 [5.1; 7.3] | 53.3 | 0.0 | 0.0 |
| rule_s_val | matched | DDoS:http_flood | 96 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| rule_s_val | matched | DDoS:slow_http | 96 | 39.6 [29.2; 49.0] | 8.4 [7.2; 9.5] | 35.4 | 0.0 | 0.0 |
| rule_s_val | matched | DDoS:slow_post | 96 | 67.7 [58.3; 77.1] | 6.8 [5.5; 9.1] | 33.1 | 0.0 | 0.0 |
| rule_s_val | matched | DDoS:slow_read | 96 | 80.2 [71.9; 87.5] | 3.6 [2.3; 3.8] | 66.8 | 0.0 | 0.0 |
| rule_s_val | matched | DDoS:reflection_np | 96 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| rule_s_val | matched | DDoS:pulse_feint | 96 | 0.0 [0.0; 0.0] | — [—; —] | — | 0.0 | 0.0 |
| rule_s_val | matched | DDoS:mimic_flood | 96 | 5.2 [1.0; 10.4] | 12.2 [4.5; 12.7] | 12.7 | 0.0 | 0.0 |
| rule_s_val | matched | all | 672 | 27.5 [25.4; 29.6] | 5.9 [5.1; 7.3] | 53.3 | 0.0 | 0.0 |


## Сверка: [П] 9: задержка и эпизоды при решении модели (таблицы вскрытий)

Сравнено 46, не совпало 0.

| Что | Получено | В сводке | Совпало |
|---|---|---|---|
| fresh: windows of the episodes == attack windows | True | True | да |
| fresh dtcatgard_S delay_median_s | 0.0 | 0.0 | да |
| fresh dtcatgard_S delay_p95_s | 0.25999999999999995 | 0.25999999999999995 | да |
| fresh dtcatgard_S episodes_detected_any | 0.9997311827956988 | 0.9997311827956988 | да |
| fresh dtcatgard_noS delay_median_s | 0.1 | 0.1 | да |
| fresh dtcatgard_noS delay_p95_s | 0.5200000000000001 | 0.5200000000000001 | да |
| fresh dtcatgard_noS episodes_detected_any | 0.9755376344086022 | 0.9755376344086022 | да |
| fresh rule_s delay_median_s | 0.0 | 0.0 | да |
| fresh rule_s delay_p95_s | 3.9000000000000004 | 3.9000000000000004 | да |
| fresh rule_s episodes_detected_any | 0.1827956989247312 | 0.1827956989247312 | да |
| d2u: windows of the episodes == attack windows | True | True | да |
| d2u dtcatgard_S delay_median_s | 0.0 | 0.0 | да |
| d2u dtcatgard_S delay_p95_s | 0.15000000000000002 | 0.15000000000000002 | да |
| d2u dtcatgard_S episodes_detected_any | 1.0 | 1.0 | да |
| d2u dtcatgard_noS delay_median_s | 0.11000000000000001 | 0.11000000000000001 | да |
| d2u dtcatgard_noS delay_p95_s | 40.13 | 40.13 | да |
| d2u dtcatgard_noS episodes_detected_any | 0.9550000000000001 | 0.9550000000000001 | да |
| d2u rule_s delay_median_s | 0.5 | 0.5 | да |
| d2u rule_s delay_p95_s | 3.6 | 3.6 | да |
| d2u rule_s episodes_detected_any | 0.625 | 0.625 | да |
| flash: windows of the episodes == attack windows | True | True | да |
| flash dtcatgard_Sf delay_median_s | 0.0 | 0.0 | да |
| flash dtcatgard_Sf delay_p95_s | 0.18 | 0.18 | да |
| flash dtcatgard_Sf episodes_detected_any | 1.0 | 1.0 | да |
| flash dtcatgard_noSf delay_median_s | 0.05 | 0.05 | да |
| flash dtcatgard_noSf delay_p95_s | 17.64 | 17.64 | да |
| flash dtcatgard_noSf episodes_detected_any | 0.9680555555555557 | 0.9680555555555557 | да |
| flash rule_s delay_median_s | 0.30000000000000004 | 0.30000000000000004 | да |
| flash rule_s delay_p95_s | 20.200000000000003 | 20.200000000000003 | да |
| flash rule_s episodes_detected_any | 0.7083333333333334 | 0.7083333333333334 | да |
| random: windows of the episodes == attack windows | True | True | да |
| random dtcatgard_Sr delay_median_s | 0.01 | 0.01 | да |
| random dtcatgard_Sr delay_p95_s | 2.5400000000000005 | 2.5400000000000005 | да |
| random dtcatgard_Sr episodes_detected_any | 0.9712797619047618 | 0.9712797619047618 | да |
| random dtcatgard_noSr delay_median_s | 0.1 | 0.1 | да |
| random dtcatgard_noSr delay_p95_s | 11.31 | 11.31 | да |
| random dtcatgard_noSr episodes_detected_any | 0.9299107142857143 | 0.9299107142857143 | да |
| random ens_Sr delay_median_s | 0.0 | 0.0 | да |
| random ens_Sr delay_p95_s | 5.2 | 5.2 | да |
| random ens_Sr episodes_detected_any | 0.9508928571428571 | 0.9508928571428571 | да |
| random ens_noSr delay_median_s | 0.1 | 0.1 | да |
| random ens_noSr delay_p95_s | 8.9 | 8.9 | да |
| random ens_noSr episodes_detected_any | 0.9032738095238095 | 0.9032738095238095 | да |
| random rule_s delay_median_s | 0.30000000000000004 | 0.30000000000000004 | да |
| random rule_s delay_p95_s | 2.8000000000000003 | 2.8000000000000003 | да |
| random rule_s episodes_detected_any | 0.7053571428571429 | 0.7053571428571429 | да |


---
Код: d2posthoc1b (7e32fc259767); режим main; 2026-11-13 18:21:42 +0500; входов со сверкой sha256: 665 (список — `summary.json`, `meta.inputs`).
