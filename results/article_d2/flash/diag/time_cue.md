# Разбор после итога: признак времени rule_age (данные разработки)

Три валидационных прогона `d2fdev` с флеш-толпами (r1902, r1908, r1912); вскрытые серии не использованы. Варианты: `orig` — без изменений; `shift` — с 1320 с `rule_age` каждого коммутатора снижен до уровня начала прогона (разность медиан спокойной нормы 1350–1410 с и первых 390 с), динамика флеш-толп сохранена. Пороги — FPR 1 % и 0,1 % по валидации каждой модели. Доля окон с тревогой, среднее по 10 (новые) или 10 (прежние) seed.

| Модели | Данные | Флеш-толпы, FPR 1 % | Норма после 1330 с, FPR 1 % | Флеш-толпы, FPR 0,1 % | Норма после 1330 с, FPR 0,1 % |
|---|---|---|---|---|---|
| dtcatgard_Sf | orig | 0.3 (от 0.0 до 0.6) | 0.2 | 0.0 | 0.0 |
| dtcatgard_Sf | shift | 0.3 (от 0.0 до 1.3) | 0.2 | 0.0 | 0.0 |
| dtcatgard_Sf | shift_all | 89.0 (от 68.8 до 100.0) | 2.3 | 48.2 | 0.0 |
| dtcatgard_noSf | orig | 0.0 (от 0.0 до 0.1) | 0.0 | 0.0 | 0.0 |
| dtcatgard_noSf | shift | 0.3 (от 0.0 до 3.1) | 1.0 | 0.0 | 0.0 |
| dtcatgard_noSf | shift_all | 31.1 (от 13.9 до 45.0) | 1.7 | 0.0 | 0.0 |
| dtcatgard_S | orig | 94.1 (от 83.6 до 100.0) | 1.0 | 65.2 | 0.0 |
| dtcatgard_S | shift | 97.1 (от 87.1 до 100.0) | 0.9 | 72.0 | 0.0 |
| dtcatgard_S | shift_all | 95.4 (от 85.5 до 100.0) | 1.4 | 65.7 | 0.0 |
| dtcatgard_noS | orig | 17.9 (от 8.8 до 33.7) | 0.2 | 1.2 | 0.0 |
| dtcatgard_noS | shift | 41.3 (от 18.2 до 66.3) | 9.6 | 3.4 | 0.0 |
| dtcatgard_noS | shift_all | 23.8 (от 14.7 до 35.0) | 1.7 | 0.0 | 0.0 |

По прогонам (флеш-толпы, FPR 1 %, среднее по seed):

| Модели | Данные | r1902 | r1908 | r1912 |
|---|---|---|---|---|
| dtcatgard_Sf | orig | 0.3 | 0.2 | 0.3 |
| dtcatgard_Sf | shift | 0.4 | 0.3 | 0.2 |
| dtcatgard_Sf | shift_all | 77.3 | 100.0 | 89.6 |
| dtcatgard_noSf | orig | 0.0 | 0.0 | 0.0 |
| dtcatgard_noSf | shift | 0.1 | 0.9 | 0.0 |
| dtcatgard_noSf | shift_all | 45.2 | 32.9 | 15.3 |
| dtcatgard_S | orig | 82.7 | 99.9 | 99.8 |
| dtcatgard_S | shift | 91.6 | 99.9 | 99.9 |
| dtcatgard_S | shift_all | 86.2 | 100.0 | 99.9 |
| dtcatgard_noS | orig | 28.1 | 24.7 | 1.0 |
| dtcatgard_noS | shift | 42.3 | 66.3 | 15.3 |
| dtcatgard_noS | shift_all | 37.4 | 16.3 | 17.7 |

Признаки с наибольшей по модулю корреляцией со временем прогона (норма всех прогонов `d2fdev`):

| Признак | r |
|---|---|
| edge.flow_duration | +0.920 |
| edge.packets_per_flow | +0.835 |
| node.rule_age | +0.802 |
| edge.bytes_per_flow | +0.562 |
| node.mem_util | +0.457 |
| node.failed_handshake_share | -0.117 |
| edge.delay_residual | +0.104 |
| node.new_flow_share | -0.079 |
| node.packet_in_rate | -0.072 |
| node.tcam_util | -0.059 |
| node.flow_mod_rate | -0.042 |
| node.version_divergence | -0.038 |
