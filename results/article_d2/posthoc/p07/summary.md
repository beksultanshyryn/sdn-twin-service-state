# [П] 7. 61 узел (`d2s`), часть без применения моделей (main)

Пометка: post hoc. A — AUC и pAUC (площадь, делённая на f) по видам и группам на всех прогонах; B — пороги по нормальным окнам двух прогонов, оценка на остальных восьми.

## A. AUC, pAUC ≤ 1 %, pAUC ≤ 0,1 %

Те же AUC и pAUC для пар dtcatgard и lowo считает и [П] 4 (то же определение, другой способ счёта: точечные значения совпадают примерно до 1e-7, интервалы разные). Источник этих чисел для статьи — этот пункт, [П] 7 (`summary.json`, `note_auc`).

| Модель | Вид / группа | Прогонов | AUC | pAUC 1 % | pAUC 0,1 % |
|---|---|---|---|---|---|
| dtcatgard_S | DDoS:syn | 3 | 0.175 [0.050; 0.360] | 0.069 [0.000; 0.201] | 0.026 [0.000; 0.094] |
| dtcatgard_S | DDoS:syn_spoof | 3 | 0.176 [0.047; 0.355] | 0.038 [0.000; 0.113] | 0.000 [0.000; 0.002] |
| dtcatgard_S | DDoS:udp | 2 | 0.196 [0.046; 0.399] | 0.060 [0.000; 0.205] | 0.024 [0.000; 0.114] |
| dtcatgard_S | DDoS:udp_fixed | 2 | 0.288 [0.082; 0.534] | 0.126 [0.000; 0.308] | 0.013 [0.000; 0.065] |
| dtcatgard_S | DDoS:icmp | 2 | 0.199 [0.062; 0.400] | 0.033 [0.000; 0.109] | 0.010 [0.000; 0.040] |
| dtcatgard_S | DDoS:http_flood | 8 | 0.366 [0.193; 0.552] | 0.110 [0.009; 0.277] | 0.054 [0.000; 0.174] |
| dtcatgard_S | DDoS:slow_http | 5 | 0.452 [0.262; 0.645] | 0.091 [0.008; 0.210] | 0.009 [0.000; 0.033] |
| dtcatgard_S | DDoS:pulse | 5 | 0.262 [0.180; 0.347] | 0.006 [0.000; 0.025] | 0.000 [0.000; 0.001] |
| dtcatgard_S | DDoS:reflection | 7 | 0.201 [0.055; 0.380] | 0.059 [0.000; 0.175] | 0.016 [0.000; 0.068] |
| dtcatgard_S | FlowTableSaturation:burst | 10 | 0.162 [0.074; 0.256] | 0.000 [0.000; 0.000] | 0.000 [0.000; 0.000] |
| dtcatgard_S | FlowTableSaturation:keepalive | 9 | 0.170 [0.070; 0.286] | 0.006 [0.000; 0.024] | 0.000 [0.000; 0.000] |
| dtcatgard_S | ControlPlaneFlood:unknown_dst | 10 | 0.081 [0.037; 0.135] | 0.000 [0.000; 0.002] | 0.000 [0.000; 0.000] |
| dtcatgard_S | ControlPlaneFlood:arp | 9 | 0.192 [0.111; 0.281] | 0.000 [0.000; 0.000] | 0.000 [0.000; 0.000] |
| dtcatgard_S | PolicyViolation:acl_bypass | 4 | 0.736 [0.496; 0.940] | 0.376 [0.142; 0.647] | 0.142 [0.029; 0.314] |
| dtcatgard_S | PolicyViolation:rewrite_tunnel | 4 | 0.749 [0.529; 0.935] | 0.309 [0.116; 0.542] | 0.059 [0.005; 0.162] |
| dtcatgard_S | PolicyViolation:acl_tamper | 3 | 0.776 [0.630; 0.905] | 0.146 [0.017; 0.316] | 0.009 [0.000; 0.037] |
| dtcatgard_S | PolicyViolation:mirror | 3 | 0.739 [0.517; 0.925] | 0.300 [0.108; 0.555] | 0.063 [0.001; 0.237] |
| dtcatgard_S | PolicyViolation:hijack | 3 | 0.740 [0.505; 0.940] | 0.373 [0.135; 0.653] | 0.178 [0.030; 0.381] |
| dtcatgard_S | PolicyViolation:blackhole | 3 | 0.822 [0.669; 0.937] | 0.303 [0.113; 0.531] | 0.016 [0.003; 0.068] |
| dtcatgard_S | slow_http | 5 | 0.452 [0.262; 0.645] | 0.091 [0.008; 0.210] | 0.009 [0.000; 0.033] |
| dtcatgard_S | http_flood | 8 | 0.366 [0.193; 0.552] | 0.110 [0.009; 0.277] | 0.054 [0.000; 0.174] |
| dtcatgard_S | floods | 7 | 0.195 [0.067; 0.361] | 0.060 [0.004; 0.154] | 0.014 [0.000; 0.048] |
| dtcatgard_S | reflection | 7 | 0.201 [0.055; 0.380] | 0.059 [0.000; 0.175] | 0.016 [0.000; 0.068] |
| dtcatgard_S | pulse | 5 | 0.262 [0.180; 0.347] | 0.006 [0.000; 0.025] | 0.000 [0.000; 0.001] |
| dtcatgard_noS | DDoS:syn | 3 | 0.466 [0.274; 0.663] | 0.134 [0.007; 0.312] | 0.039 [0.000; 0.113] |
| dtcatgard_noS | DDoS:syn_spoof | 3 | 0.472 [0.267; 0.696] | 0.147 [0.009; 0.373] | 0.054 [0.000; 0.189] |
| dtcatgard_noS | DDoS:udp | 2 | 0.505 [0.296; 0.708] | 0.151 [0.011; 0.355] | 0.035 [0.000; 0.154] |
| dtcatgard_noS | DDoS:udp_fixed | 2 | 0.510 [0.293; 0.718] | 0.101 [0.010; 0.257] | 0.018 [0.000; 0.064] |
| dtcatgard_noS | DDoS:icmp | 2 | 0.496 [0.304; 0.680] | 0.081 [0.002; 0.256] | 0.023 [0.000; 0.091] |
| dtcatgard_noS | DDoS:http_flood | 8 | 0.451 [0.284; 0.627] | 0.074 [0.003; 0.212] | 0.020 [0.000; 0.084] |
| dtcatgard_noS | DDoS:slow_http | 5 | 0.531 [0.472; 0.590] | 0.004 [0.001; 0.009] | 0.000 [0.000; 0.001] |
| dtcatgard_noS | DDoS:pulse | 5 | 0.494 [0.398; 0.576] | 0.018 [0.003; 0.057] | 0.002 [0.000; 0.012] |
| dtcatgard_noS | DDoS:reflection | 7 | 0.424 [0.247; 0.592] | 0.090 [0.002; 0.241] | 0.039 [0.000; 0.114] |
| dtcatgard_noS | FlowTableSaturation:burst | 10 | 0.530 [0.376; 0.692] | 0.095 [0.006; 0.266] | 0.009 [0.000; 0.043] |
| dtcatgard_noS | FlowTableSaturation:keepalive | 9 | 0.545 [0.454; 0.645] | 0.040 [0.009; 0.083] | 0.002 [0.000; 0.010] |
| dtcatgard_noS | ControlPlaneFlood:unknown_dst | 10 | 0.402 [0.288; 0.518] | 0.003 [0.001; 0.010] | 0.000 [0.000; 0.001] |
| dtcatgard_noS | ControlPlaneFlood:arp | 9 | 0.494 [0.425; 0.570] | 0.005 [0.002; 0.011] | 0.000 [0.000; 0.001] |
| dtcatgard_noS | PolicyViolation:acl_bypass | 4 | 0.717 [0.499; 0.908] | 0.370 [0.147; 0.637] | 0.197 [0.027; 0.408] |
| dtcatgard_noS | PolicyViolation:rewrite_tunnel | 4 | 0.698 [0.488; 0.889] | 0.302 [0.098; 0.543] | 0.144 [0.004; 0.332] |
| dtcatgard_noS | PolicyViolation:acl_tamper | 3 | 0.709 [0.536; 0.857] | 0.186 [0.020; 0.420] | 0.067 [0.000; 0.177] |
| dtcatgard_noS | PolicyViolation:mirror | 3 | 0.704 [0.500; 0.886] | 0.275 [0.073; 0.551] | 0.153 [0.005; 0.354] |
| dtcatgard_noS | PolicyViolation:hijack | 3 | 0.712 [0.511; 0.896] | 0.302 [0.097; 0.566] | 0.156 [0.001; 0.357] |
| dtcatgard_noS | PolicyViolation:blackhole | 3 | 0.708 [0.524; 0.875] | 0.244 [0.063; 0.480] | 0.094 [0.001; 0.241] |
| dtcatgard_noS | slow_http | 5 | 0.531 [0.472; 0.590] | 0.004 [0.001; 0.009] | 0.000 [0.000; 0.001] |
| dtcatgard_noS | http_flood | 8 | 0.451 [0.284; 0.627] | 0.074 [0.003; 0.212] | 0.020 [0.000; 0.084] |
| dtcatgard_noS | floods | 7 | 0.484 [0.293; 0.682] | 0.133 [0.022; 0.289] | 0.039 [0.001; 0.107] |
| dtcatgard_noS | reflection | 7 | 0.424 [0.247; 0.592] | 0.090 [0.002; 0.241] | 0.039 [0.000; 0.114] |
| dtcatgard_noS | pulse | 5 | 0.494 [0.398; 0.576] | 0.018 [0.003; 0.057] | 0.002 [0.000; 0.012] |
| lowo_S | DDoS:syn | 3 | 0.562 [0.261; 0.861] | 0.238 [0.002; 0.581] | 0.070 [0.000; 0.208] |
| lowo_S | DDoS:syn_spoof | 3 | 0.596 [0.228; 0.957] | 0.299 [0.046; 0.616] | 0.050 [0.000; 0.148] |
| lowo_S | DDoS:udp | 2 | 0.588 [0.228; 0.947] | 0.305 [0.044; 0.653] | 0.080 [0.000; 0.278] |
| lowo_S | DDoS:udp_fixed | 2 | 0.514 [0.173; 0.857] | 0.294 [0.001; 0.661] | 0.096 [0.000; 0.370] |
| lowo_S | DDoS:icmp | 2 | 0.583 [0.324; 0.814] | 0.090 [0.001; 0.252] | 0.001 [0.000; 0.008] |
| lowo_S | DDoS:http_flood | 8 | 0.511 [0.350; 0.667] | 0.006 [0.001; 0.030] | 0.000 [0.000; 0.001] |
| lowo_S | DDoS:slow_http | 5 | 0.479 [0.323; 0.637] | 0.010 [0.000; 0.037] | 0.000 [0.000; 0.000] |
| lowo_S | DDoS:pulse | 5 | 0.445 [0.321; 0.581] | 0.036 [0.002; 0.095] | 0.000 [0.000; 0.001] |
| lowo_S | DDoS:reflection | 7 | 0.448 [0.188; 0.735] | 0.151 [0.000; 0.406] | 0.015 [0.000; 0.053] |
| lowo_S | FlowTableSaturation:burst | 10 | 0.503 [0.344; 0.662] | 0.018 [0.000; 0.068] | 0.000 [0.000; 0.000] |
| lowo_S | FlowTableSaturation:keepalive | 9 | 0.463 [0.258; 0.690] | 0.059 [0.000; 0.169] | 0.001 [0.000; 0.002] |
| lowo_S | ControlPlaneFlood:unknown_dst | 10 | 0.415 [0.138; 0.703] | 0.017 [0.000; 0.087] | 0.001 [0.000; 0.005] |
| lowo_S | ControlPlaneFlood:arp | 9 | 0.436 [0.235; 0.647] | 0.026 [0.000; 0.104] | 0.004 [0.000; 0.018] |
| lowo_S | PolicyViolation:acl_bypass | 4 | 0.989 [0.971; 0.998] | 0.738 [0.521; 0.919] | 0.270 [0.013; 0.618] |
| lowo_S | PolicyViolation:rewrite_tunnel | 4 | 0.986 [0.966; 0.998] | 0.786 [0.529; 0.941] | 0.383 [0.103; 0.667] |
| lowo_S | PolicyViolation:acl_tamper | 3 | 0.944 [0.831; 0.996] | 0.505 [0.182; 0.843] | 0.130 [0.000; 0.386] |
| lowo_S | PolicyViolation:mirror | 3 | 0.978 [0.948; 0.993] | 0.741 [0.472; 0.928] | 0.342 [0.084; 0.655] |
| lowo_S | PolicyViolation:hijack | 3 | 0.985 [0.973; 0.994] | 0.791 [0.640; 0.919] | 0.263 [0.031; 0.579] |
| lowo_S | PolicyViolation:blackhole | 3 | 0.958 [0.884; 0.991] | 0.655 [0.324; 0.915] | 0.270 [0.010; 0.597] |
| lowo_S | slow_http | 5 | 0.479 [0.323; 0.637] | 0.010 [0.000; 0.037] | 0.000 [0.000; 0.000] |
| lowo_S | http_flood | 8 | 0.511 [0.350; 0.667] | 0.006 [0.001; 0.030] | 0.000 [0.000; 0.001] |
| lowo_S | floods | 7 | 0.575 [0.256; 0.886] | 0.265 [0.054; 0.525] | 0.062 [0.007; 0.152] |
| lowo_S | reflection | 7 | 0.448 [0.188; 0.735] | 0.151 [0.000; 0.406] | 0.015 [0.000; 0.053] |
| lowo_S | pulse | 5 | 0.445 [0.321; 0.581] | 0.036 [0.002; 0.095] | 0.000 [0.000; 0.001] |
| lowo_noS | DDoS:syn | 3 | 0.186 [0.052; 0.319] | 0.050 [0.000; 0.173] | 0.026 [0.000; 0.095] |
| lowo_noS | DDoS:syn_spoof | 3 | 0.131 [0.057; 0.210] | 0.000 [0.000; 0.000] | 0.000 [0.000; 0.000] |
| lowo_noS | DDoS:udp | 2 | 0.177 [0.076; 0.354] | 0.036 [0.000; 0.133] | 0.006 [0.000; 0.027] |
| lowo_noS | DDoS:udp_fixed | 2 | 0.105 [0.060; 0.158] | 0.001 [0.000; 0.003] | 0.000 [0.000; 0.001] |
| lowo_noS | DDoS:icmp | 2 | 0.169 [0.058; 0.299] | 0.000 [0.000; 0.001] | 0.000 [0.000; 0.000] |
| lowo_noS | DDoS:http_flood | 8 | 0.291 [0.159; 0.419] | 0.001 [0.000; 0.003] | 0.000 [0.000; 0.000] |
| lowo_noS | DDoS:slow_http | 5 | 0.484 [0.410; 0.542] | 0.003 [0.001; 0.006] | 0.000 [0.000; 0.001] |
| lowo_noS | DDoS:pulse | 5 | 0.336 [0.237; 0.424] | 0.002 [0.001; 0.004] | 0.000 [0.000; 0.001] |
| lowo_noS | DDoS:reflection | 7 | 0.362 [0.213; 0.508] | 0.019 [0.000; 0.090] | 0.000 [0.000; 0.000] |
| lowo_noS | FlowTableSaturation:burst | 10 | 0.211 [0.099; 0.328] | 0.000 [0.000; 0.001] | 0.000 [0.000; 0.001] |
| lowo_noS | FlowTableSaturation:keepalive | 9 | 0.313 [0.220; 0.400] | 0.001 [0.000; 0.003] | 0.000 [0.000; 0.001] |
| lowo_noS | ControlPlaneFlood:unknown_dst | 10 | 0.195 [0.069; 0.331] | 0.000 [0.000; 0.001] | 0.000 [0.000; 0.000] |
| lowo_noS | ControlPlaneFlood:arp | 9 | 0.364 [0.246; 0.451] | 0.001 [0.000; 0.004] | 0.000 [0.000; 0.000] |
| lowo_noS | PolicyViolation:acl_bypass | 4 | 0.760 [0.554; 0.952] | 0.382 [0.015; 0.762] | 0.160 [0.001; 0.474] |
| lowo_noS | PolicyViolation:rewrite_tunnel | 4 | 0.824 [0.643; 0.970] | 0.449 [0.068; 0.813] | 0.273 [0.023; 0.539] |
| lowo_noS | PolicyViolation:acl_tamper | 3 | 0.814 [0.610; 0.960] | 0.369 [0.049; 0.724] | 0.093 [0.000; 0.284] |
| lowo_noS | PolicyViolation:mirror | 3 | 0.788 [0.577; 0.977] | 0.430 [0.065; 0.796] | 0.245 [0.013; 0.511] |
| lowo_noS | PolicyViolation:hijack | 3 | 0.740 [0.512; 0.954] | 0.380 [0.013; 0.753] | 0.148 [0.001; 0.452] |
| lowo_noS | PolicyViolation:blackhole | 3 | 0.685 [0.336; 0.943] | 0.371 [0.025; 0.734] | 0.135 [0.001; 0.385] |
| lowo_noS | slow_http | 5 | 0.484 [0.410; 0.542] | 0.003 [0.001; 0.006] | 0.000 [0.000; 0.001] |
| lowo_noS | http_flood | 8 | 0.291 [0.159; 0.419] | 0.001 [0.000; 0.003] | 0.000 [0.000; 0.000] |
| lowo_noS | floods | 7 | 0.155 [0.095; 0.210] | 0.021 [0.000; 0.063] | 0.008 [0.000; 0.029] |
| lowo_noS | reflection | 7 | 0.362 [0.213; 0.508] | 0.019 [0.000; 0.090] | 0.000 [0.000; 0.000] |
| lowo_noS | pulse | 5 | 0.336 [0.237; 0.424] | 0.002 [0.001; 0.004] | 0.000 [0.000; 0.001] |
| article | DDoS:syn | 3 | 0.372 [0.190; 0.566] | 0.103 [0.004; 0.281] | 0.026 [0.000; 0.098] |
| article | DDoS:syn_spoof | 3 | 0.514 [0.299; 0.736] | 0.154 [0.019; 0.363] | 0.017 [0.000; 0.068] |
| article | DDoS:udp | 2 | 0.383 [0.214; 0.556] | 0.091 [0.001; 0.263] | 0.001 [0.000; 0.004] |
| article | DDoS:udp_fixed | 2 | 0.448 [0.219; 0.671] | 0.085 [0.001; 0.249] | 0.001 [0.000; 0.002] |
| article | DDoS:icmp | 2 | 0.510 [0.343; 0.679] | 0.106 [0.007; 0.327] | 0.014 [0.000; 0.055] |
| article | DDoS:http_flood | 8 | 0.367 [0.240; 0.497] | 0.008 [0.001; 0.063] | 0.000 [0.000; 0.000] |
| article | DDoS:slow_http | 5 | 0.483 [0.408; 0.548] | 0.004 [0.001; 0.010] | 0.000 [0.000; 0.000] |
| article | DDoS:pulse | 5 | 0.442 [0.315; 0.560] | 0.007 [0.002; 0.029] | 0.001 [0.000; 0.002] |
| article | DDoS:reflection | 7 | 0.381 [0.231; 0.514] | 0.019 [0.003; 0.071] | 0.000 [0.000; 0.003] |
| article | FlowTableSaturation:burst | 10 | 0.419 [0.265; 0.585] | 0.060 [0.002; 0.185] | 0.000 [0.000; 0.002] |
| article | FlowTableSaturation:keepalive | 9 | 0.415 [0.280; 0.557] | 0.016 [0.003; 0.055] | 0.000 [0.000; 0.001] |
| article | ControlPlaneFlood:unknown_dst | 10 | 0.444 [0.283; 0.614] | 0.038 [0.001; 0.113] | 0.012 [0.000; 0.046] |
| article | ControlPlaneFlood:arp | 9 | 0.486 [0.408; 0.564] | 0.007 [0.001; 0.018] | 0.001 [0.000; 0.003] |
| article | PolicyViolation:acl_bypass | 4 | 0.787 [0.541; 0.975] | 0.552 [0.317; 0.792] | 0.322 [0.137; 0.528] |
| article | PolicyViolation:rewrite_tunnel | 4 | 0.797 [0.581; 0.967] | 0.531 [0.308; 0.763] | 0.294 [0.127; 0.476] |
| article | PolicyViolation:acl_tamper | 3 | 0.708 [0.506; 0.888] | 0.276 [0.081; 0.524] | 0.108 [0.009; 0.252] |
| article | PolicyViolation:mirror | 3 | 0.783 [0.563; 0.969] | 0.506 [0.270; 0.800] | 0.313 [0.121; 0.580] |
| article | PolicyViolation:hijack | 3 | 0.781 [0.536; 0.970] | 0.538 [0.296; 0.780] | 0.316 [0.133; 0.526] |
| article | PolicyViolation:blackhole | 3 | 0.693 [0.452; 0.897] | 0.351 [0.133; 0.612] | 0.202 [0.055; 0.394] |
| article | slow_http | 5 | 0.483 [0.408; 0.548] | 0.004 [0.001; 0.010] | 0.000 [0.000; 0.000] |
| article | http_flood | 8 | 0.367 [0.240; 0.497] | 0.008 [0.001; 0.063] | 0.000 [0.000; 0.000] |
| article | floods | 7 | 0.442 [0.270; 0.614] | 0.116 [0.014; 0.271] | 0.014 [0.001; 0.052] |
| article | reflection | 7 | 0.381 [0.231; 0.514] | 0.019 [0.003; 0.071] | 0.000 [0.000; 0.003] |
| article | pulse | 5 | 0.442 [0.315; 0.560] | 0.007 [0.002; 0.029] | 0.001 [0.000; 0.002] |

## B. Калибровка по паре r1701, r1702; оценка на восьми прогонах

Интервал: бутстреп по восьми прогонам и seed с пересчётом порога на выборке повтора (пара калибровки с возвращением); рядом «фикс.» — порог пары без пересчёта. Распределение по 45 парам: медиана [минимум; максимум].

| Модель | FPR | Мера | Основная пара | 95 % интервал | фикс. | 45 пар |
|---|---|---|---|---|---|---|
| dtcatgard_S | 1 % | DDoS:syn | 2.6 | [0.0; 9.9] | [0.0; 9.9] | 7.8 [0.0; 20.1] |
| dtcatgard_S | 1 % | DDoS:syn_spoof | 4.1 | [0.0; 11.3] | [0.0; 11.2] | 7.1 [2.9; 11.5] |
| dtcatgard_S | 1 % | DDoS:udp | 4.2 | [0.0; 9.9] | [0.0; 9.9] | 10.0 [3.9; 17.7] |
| dtcatgard_S | 1 % | DDoS:udp_fixed | 16.5 | [0.1; 39.9] | [0.1; 39.9] | 17.5 [16.3; 23.0] |
| dtcatgard_S | 1 % | DDoS:icmp | 6.3 | [0.0; 25.0] | [0.0; 25.2] | 6.5 [0.0; 16.0] |
| dtcatgard_S | 1 % | DDoS:http_flood | 13.7 | [0.9; 32.9] | [0.8; 32.9] | 16.8 [11.5; 27.4] |
| dtcatgard_S | 1 % | DDoS:slow_http | 14.0 | [1.4; 32.2] | [1.2; 32.0] | 16.0 [7.4; 27.5] |
| dtcatgard_S | 1 % | DDoS:pulse | 1.6 | [0.1; 6.1] | [0.1; 6.0] | 2.0 [0.2; 8.5] |
| dtcatgard_S | 1 % | DDoS:reflection | 7.8 | [0.0; 23.3] | [0.0; 23.4] | 9.1 [4.8; 12.8] |
| dtcatgard_S | 1 % | FlowTableSaturation:burst | 0.1 | [0.0; 0.6] | [0.0; 0.3] | 0.1 [0.0; 3.2] |
| dtcatgard_S | 1 % | FlowTableSaturation:keepalive | 1.1 | [0.0; 4.5] | [0.0; 4.5] | 1.3 [0.4; 3.4] |
| dtcatgard_S | 1 % | ControlPlaneFlood:unknown_dst | 0.1 | [0.0; 0.4] | [0.0; 0.4] | 0.1 [0.0; 0.9] |
| dtcatgard_S | 1 % | ControlPlaneFlood:arp | 0.1 | [0.0; 1.3] | [0.0; 0.7] | 0.2 [0.0; 3.4] |
| dtcatgard_S | 1 % | PolicyViolation:acl_bypass | 48.3 | [21.0; 75.9] | [22.3; 73.8] | 49.9 [37.0; 62.9] |
| dtcatgard_S | 1 % | PolicyViolation:rewrite_tunnel | 44.0 | [18.1; 72.5] | [18.6; 69.7] | 45.4 [31.5; 63.8] |
| dtcatgard_S | 1 % | PolicyViolation:acl_tamper | 24.3 | [3.6; 51.0] | [3.4; 50.0] | 26.5 [13.0; 64.1] |
| dtcatgard_S | 1 % | PolicyViolation:mirror | 44.7 | [18.4; 72.6] | [19.1; 69.9] | 46.6 [33.4; 61.6] |
| dtcatgard_S | 1 % | PolicyViolation:hijack | 47.2 | [19.8; 76.6] | [21.2; 73.7] | 49.1 [37.3; 61.7] |
| dtcatgard_S | 1 % | PolicyViolation:blackhole | 43.0 | [18.3; 69.8] | [18.9; 67.8] | 44.7 [33.8; 69.5] |
| dtcatgard_S | 1 % | slow_http | 14.0 | [1.2; 32.3] | [1.1; 31.8] | 16.0 [7.4; 27.5] |
| dtcatgard_S | 1 % | http_flood | 13.7 | [0.9; 33.8] | [0.8; 33.5] | 16.8 [11.5; 27.4] |
| dtcatgard_S | 1 % | floods | 5.3 | [0.2; 14.7] | [0.2; 14.7] | 8.4 [5.3; 13.6] |
| dtcatgard_S | 1 % | reflection | 7.8 | [0.0; 22.1] | [0.0; 22.2] | 9.1 [4.8; 12.8] |
| dtcatgard_S | 1 % | pulse | 1.6 | [0.1; 6.1] | [0.1; 6.0] | 2.0 [0.2; 8.5] |
| dtcatgard_S | 1 % | fpr_pooled | 1.9 | [0.4; 6.7] | [0.4; 6.2] | 2.4 [0.7; 21.2] |
| dtcatgard_S | 1 % | fpr_per_run | 1.9 | [0.4; 6.5] | [0.4; 6.0] | 2.4 [0.7; 21.2] |
| dtcatgard_S | 0.1 % | DDoS:syn | 0.1 | [0.0; 0.5] | [0.0; 0.3] | 3.0 [0.0; 13.3] |
| dtcatgard_S | 0.1 % | DDoS:syn_spoof | 0.0 | [0.0; 0.0] | [0.0; 0.0] | 0.1 [0.0; 0.7] |
| dtcatgard_S | 0.1 % | DDoS:udp | 0.0 | [0.0; 0.0] | [0.0; 0.0] | 3.7 [0.0; 9.0] |
| dtcatgard_S | 0.1 % | DDoS:udp_fixed | 0.6 | [0.0; 2.4] | [0.0; 1.8] | 2.6 [0.5; 10.5] |
| dtcatgard_S | 0.1 % | DDoS:icmp | 3.5 | [0.0; 14.3] | [0.0; 13.9] | 3.7 [0.0; 9.8] |
| dtcatgard_S | 0.1 % | DDoS:http_flood | 6.9 | [0.0; 21.5] | [0.0; 21.6] | 8.4 [3.4; 15.5] |
| dtcatgard_S | 0.1 % | DDoS:slow_http | 1.5 | [0.0; 5.6] | [0.0; 5.5] | 1.7 [0.5; 4.7] |
| dtcatgard_S | 0.1 % | DDoS:pulse | 0.0 | [0.0; 0.1] | [0.0; 0.1] | 0.1 [0.0; 2.3] |
| dtcatgard_S | 0.1 % | DDoS:reflection | 2.3 | [0.0; 10.2] | [0.0; 10.2] | 2.4 [0.0; 3.9] |
| dtcatgard_S | 0.1 % | FlowTableSaturation:burst | 0.0 | [0.0; 0.0] | [0.0; 0.0] | 0.0 [0.0; 0.7] |
| dtcatgard_S | 0.1 % | FlowTableSaturation:keepalive | 0.0 | [0.0; 0.0] | [0.0; 0.0] | 0.0 [0.0; 0.5] |
| dtcatgard_S | 0.1 % | ControlPlaneFlood:unknown_dst | 0.0 | [0.0; 0.1] | [0.0; 0.1] | 0.0 [0.0; 0.1] |
| dtcatgard_S | 0.1 % | ControlPlaneFlood:arp | 0.0 | [0.0; 0.1] | [0.0; 0.1] | 0.0 [0.0; 1.0] |
| dtcatgard_S | 0.1 % | PolicyViolation:acl_bypass | 26.0 | [6.2; 52.0] | [6.2; 50.7] | 29.4 [20.1; 51.2] |
| dtcatgard_S | 0.1 % | PolicyViolation:rewrite_tunnel | 13.5 | [1.4; 33.8] | [1.4; 31.7] | 15.0 [4.2; 42.8] |
| dtcatgard_S | 0.1 % | PolicyViolation:acl_tamper | 2.0 | [0.0; 10.7] | [0.0; 6.4] | 3.3 [0.2; 23.6] |
| dtcatgard_S | 0.1 % | PolicyViolation:mirror | 9.4 | [0.4; 29.0] | [0.2; 25.7] | 18.1 [7.2; 45.4] |
| dtcatgard_S | 0.1 % | PolicyViolation:hijack | 29.8 | [8.0; 55.9] | [8.0; 55.7] | 30.6 [23.3; 50.7] |
| dtcatgard_S | 0.1 % | PolicyViolation:blackhole | 6.2 | [1.1; 18.9] | [1.4; 12.2] | 11.9 [1.8; 36.8] |
| dtcatgard_S | 0.1 % | slow_http | 1.5 | [0.0; 5.6] | [0.0; 5.5] | 1.7 [0.5; 4.7] |
| dtcatgard_S | 0.1 % | http_flood | 6.9 | [0.0; 21.5] | [0.0; 21.8] | 8.4 [3.4; 15.5] |
| dtcatgard_S | 0.1 % | floods | 0.7 | [0.0; 3.5] | [0.0; 3.5] | 2.2 [0.7; 5.1] |
| dtcatgard_S | 0.1 % | reflection | 2.3 | [0.0; 10.3] | [0.0; 10.2] | 2.4 [0.0; 3.9] |
| dtcatgard_S | 0.1 % | pulse | 0.0 | [0.0; 0.1] | [0.0; 0.1] | 0.1 [0.0; 2.3] |
| dtcatgard_S | 0.1 % | fpr_pooled | 0.6 | [0.1; 2.6] | [0.0; 2.6] | 0.8 [0.1; 5.3] |
| dtcatgard_S | 0.1 % | fpr_per_run | 0.5 | [0.1; 2.5] | [0.0; 2.5] | 0.8 [0.1; 5.3] |
| dtcatgard_noS | 1 % | DDoS:syn | 17.4 | [1.4; 36.5] | [1.3; 36.2] | 18.5 [11.3; 24.5] |
| dtcatgard_noS | 1 % | DDoS:syn_spoof | 21.3 | [0.3; 46.6] | [0.4; 46.3] | 20.2 [11.1; 29.0] |
| dtcatgard_noS | 1 % | DDoS:udp | 21.7 | [3.3; 44.8] | [1.7; 44.3] | 22.9 [14.7; 27.1] |
| dtcatgard_noS | 1 % | DDoS:udp_fixed | 17.8 | [3.7; 37.7] | [3.7; 37.3] | 21.2 [13.9; 25.4] |
| dtcatgard_noS | 1 % | DDoS:icmp | 15.6 | [0.6; 36.8] | [0.6; 36.1] | 14.8 [2.3; 21.7] |
| dtcatgard_noS | 1 % | DDoS:http_flood | 11.9 | [0.5; 30.1] | [0.6; 29.9] | 12.6 [8.7; 18.0] |
| dtcatgard_noS | 1 % | DDoS:slow_http | 2.1 | [0.4; 7.1] | [0.4; 5.6] | 2.6 [0.5; 12.1] |
| dtcatgard_noS | 1 % | DDoS:pulse | 5.8 | [0.5; 17.0] | [0.4; 16.4] | 5.8 [0.7; 14.9] |
| dtcatgard_noS | 1 % | DDoS:reflection | 11.3 | [0.3; 29.6] | [0.3; 29.2] | 13.8 [6.6; 18.0] |
| dtcatgard_noS | 1 % | FlowTableSaturation:burst | 15.5 | [2.3; 35.9] | [2.2; 35.4] | 16.7 [10.8; 21.5] |
| dtcatgard_noS | 1 % | FlowTableSaturation:keepalive | 9.9 | [1.8; 21.5] | [1.7; 20.4] | 9.8 [5.4; 15.0] |
| dtcatgard_noS | 1 % | ControlPlaneFlood:unknown_dst | 3.6 | [0.2; 12.3] | [0.1; 11.1] | 1.9 [0.3; 6.0] |
| dtcatgard_noS | 1 % | ControlPlaneFlood:arp | 4.0 | [0.4; 12.8] | [0.4; 11.5] | 3.8 [0.5; 9.4] |
| dtcatgard_noS | 1 % | PolicyViolation:acl_bypass | 50.6 | [24.9; 76.9] | [24.4; 76.4] | 53.2 [38.2; 55.3] |
| dtcatgard_noS | 1 % | PolicyViolation:rewrite_tunnel | 40.5 | [15.0; 68.4] | [14.8; 67.5] | 44.8 [31.0; 50.1] |
| dtcatgard_noS | 1 % | PolicyViolation:acl_tamper | 27.2 | [7.3; 52.6] | [6.8; 50.6] | 30.2 [20.0; 37.2] |
| dtcatgard_noS | 1 % | PolicyViolation:mirror | 34.8 | [12.6; 61.7] | [11.7; 60.6] | 44.4 [32.8; 53.3] |
| dtcatgard_noS | 1 % | PolicyViolation:hijack | 43.9 | [19.0; 71.3] | [18.4; 69.9] | 46.8 [33.8; 52.1] |
| dtcatgard_noS | 1 % | PolicyViolation:blackhole | 38.1 | [16.4; 62.3] | [16.3; 61.5] | 40.2 [26.8; 48.9] |
| dtcatgard_noS | 1 % | slow_http | 2.1 | [0.4; 7.0] | [0.4; 5.7] | 2.6 [0.5; 12.1] |
| dtcatgard_noS | 1 % | http_flood | 11.9 | [0.6; 30.2] | [0.6; 29.5] | 12.6 [8.7; 18.0] |
| dtcatgard_noS | 1 % | floods | 18.0 | [4.0; 35.9] | [3.9; 35.8] | 19.1 [12.0; 23.3] |
| dtcatgard_noS | 1 % | reflection | 11.3 | [0.3; 30.2] | [0.3; 29.5] | 13.8 [6.6; 18.0] |
| dtcatgard_noS | 1 % | pulse | 5.8 | [0.5; 17.5] | [0.5; 16.7] | 5.8 [0.7; 14.9] |
| dtcatgard_noS | 1 % | fpr_pooled | 2.3 | [0.8; 6.0] | [0.7; 5.0] | 2.9 [0.8; 10.5] |
| dtcatgard_noS | 1 % | fpr_per_run | 2.3 | [0.7; 5.9] | [0.7; 5.0] | 2.8 [0.8; 10.4] |
| dtcatgard_noS | 0.1 % | DDoS:syn | 1.5 | [0.0; 6.3] | [0.0; 5.5] | 8.5 [0.3; 14.0] |
| dtcatgard_noS | 0.1 % | DDoS:syn_spoof | 5.4 | [0.0; 19.0] | [0.0; 16.5] | 10.8 [1.9; 19.0] |
| dtcatgard_noS | 0.1 % | DDoS:udp | 1.7 | [0.1; 5.4] | [0.0; 3.8] | 8.3 [1.1; 15.2] |
| dtcatgard_noS | 0.1 % | DDoS:udp_fixed | 4.2 | [0.0; 13.1] | [0.0; 12.6] | 4.3 [1.5; 10.6] |
| dtcatgard_noS | 0.1 % | DDoS:icmp | 5.1 | [0.0; 17.8] | [0.0; 17.8] | 5.6 [0.0; 9.6] |
| dtcatgard_noS | 0.1 % | DDoS:http_flood | 3.5 | [0.0; 13.3] | [0.0; 13.1] | 4.5 [2.2; 9.2] |
| dtcatgard_noS | 0.1 % | DDoS:slow_http | 0.0 | [0.0; 0.1] | [0.0; 0.1] | 0.1 [0.0; 3.6] |
| dtcatgard_noS | 0.1 % | DDoS:pulse | 0.6 | [0.0; 3.0] | [0.0; 2.9] | 0.9 [0.0; 4.1] |
| dtcatgard_noS | 0.1 % | DDoS:reflection | 5.8 | [0.0; 18.6] | [0.0; 18.7] | 6.7 [2.2; 10.7] |
| dtcatgard_noS | 0.1 % | FlowTableSaturation:burst | 0.4 | [0.0; 2.7] | [0.0; 1.2] | 5.3 [0.4; 10.6] |
| dtcatgard_noS | 0.1 % | FlowTableSaturation:keepalive | 0.3 | [0.0; 1.7] | [0.0; 1.0] | 0.9 [0.0; 6.6] |
| dtcatgard_noS | 0.1 % | ControlPlaneFlood:unknown_dst | 0.0 | [0.0; 0.4] | [0.0; 0.1] | 0.1 [0.0; 1.9] |
| dtcatgard_noS | 0.1 % | ControlPlaneFlood:arp | 0.1 | [0.0; 0.3] | [0.0; 0.3] | 0.2 [0.0; 2.6] |
| dtcatgard_noS | 0.1 % | PolicyViolation:acl_bypass | 23.9 | [2.7; 48.8] | [2.8; 48.9] | 27.3 [20.6; 38.1] |
| dtcatgard_noS | 0.1 % | PolicyViolation:rewrite_tunnel | 18.9 | [0.0; 45.4] | [0.0; 45.5] | 20.9 [16.4; 31.2] |
| dtcatgard_noS | 0.1 % | PolicyViolation:acl_tamper | 12.3 | [0.0; 33.9] | [0.0; 33.9] | 14.2 [9.5; 28.2] |
| dtcatgard_noS | 0.1 % | PolicyViolation:mirror | 18.3 | [0.0; 44.9] | [0.0; 45.1] | 24.3 [18.1; 38.0] |
| dtcatgard_noS | 0.1 % | PolicyViolation:hijack | 19.5 | [0.1; 46.3] | [0.1; 46.6] | 20.7 [18.5; 32.1] |
| dtcatgard_noS | 0.1 % | PolicyViolation:blackhole | 14.6 | [0.1; 36.9] | [0.1; 36.7] | 17.1 [11.0; 29.8] |
| dtcatgard_noS | 0.1 % | slow_http | 0.0 | [0.0; 0.1] | [0.0; 0.1] | 0.1 [0.0; 3.6] |
| dtcatgard_noS | 0.1 % | http_flood | 3.5 | [0.0; 13.4] | [0.0; 13.0] | 4.5 [2.2; 9.2] |
| dtcatgard_noS | 0.1 % | floods | 3.4 | [0.2; 9.6] | [0.2; 9.3] | 7.2 [3.1; 13.2] |
| dtcatgard_noS | 0.1 % | reflection | 5.8 | [0.0; 19.0] | [0.0; 19.1] | 6.7 [2.2; 10.7] |
| dtcatgard_noS | 0.1 % | pulse | 0.6 | [0.0; 3.0] | [0.0; 2.9] | 0.9 [0.0; 4.1] |
| dtcatgard_noS | 0.1 % | fpr_pooled | 0.1 | [0.0; 0.3] | [0.0; 0.2] | 0.2 [0.1; 3.2] |
| dtcatgard_noS | 0.1 % | fpr_per_run | 0.1 | [0.0; 0.3] | [0.0; 0.2] | 0.2 [0.1; 3.1] |
| lowo_S | 1 % | DDoS:syn | 35.1 | [0.0; 70.5] | [0.0; 69.9] | 34.4 [10.0; 54.0] |
| lowo_S | 1 % | DDoS:syn_spoof | 46.0 | [10.9; 81.7] | [10.9; 81.2] | 46.0 [31.7; 55.3] |
| lowo_S | 1 % | DDoS:udp | 47.2 | [13.3; 81.0] | [13.3; 81.0] | 46.1 [35.8; 55.2] |
| lowo_S | 1 % | DDoS:udp_fixed | 35.4 | [0.0; 75.2] | [0.1; 75.2] | 38.1 [35.2; 48.9] |
| lowo_S | 1 % | DDoS:icmp | 29.0 | [1.8; 61.7] | [1.8; 59.4] | 20.6 [2.2; 37.0] |
| lowo_S | 1 % | DDoS:http_flood | 11.9 | [0.1; 36.5] | [0.1; 34.2] | 11.9 [1.7; 22.7] |
| lowo_S | 1 % | DDoS:slow_http | 9.3 | [0.3; 30.0] | [0.3; 29.5] | 7.5 [1.2; 22.5] |
| lowo_S | 1 % | DDoS:pulse | 13.2 | [2.7; 26.9] | [2.6; 25.9] | 13.5 [3.3; 24.2] |
| lowo_S | 1 % | DDoS:reflection | 24.1 | [0.5; 54.5] | [0.5; 53.8] | 26.0 [18.9; 31.0] |
| lowo_S | 1 % | FlowTableSaturation:burst | 7.8 | [0.0; 20.1] | [0.0; 17.8] | 8.6 [2.2; 21.2] |
| lowo_S | 1 % | FlowTableSaturation:keepalive | 17.5 | [1.0; 39.7] | [1.0; 38.4] | 16.5 [4.7; 22.6] |
| lowo_S | 1 % | ControlPlaneFlood:unknown_dst | 20.9 | [0.1; 55.5] | [0.1; 54.9] | 15.1 [1.2; 24.7] |
| lowo_S | 1 % | ControlPlaneFlood:arp | 11.0 | [0.0; 36.5] | [0.0; 35.3] | 11.0 [3.1; 18.8] |
| lowo_S | 1 % | PolicyViolation:acl_bypass | 92.3 | [70.1; 99.6] | [75.0; 99.6] | 94.0 [81.2; 99.0] |
| lowo_S | 1 % | PolicyViolation:rewrite_tunnel | 90.9 | [64.4; 99.3] | [69.8; 99.3] | 90.5 [77.5; 98.5] |
| lowo_S | 1 % | PolicyViolation:acl_tamper | 68.3 | [20.4; 98.2] | [24.9; 98.1] | 75.0 [58.8; 97.8] |
| lowo_S | 1 % | PolicyViolation:mirror | 86.3 | [58.1; 98.6] | [62.0; 98.6] | 88.4 [78.4; 97.5] |
| lowo_S | 1 % | PolicyViolation:hijack | 96.3 | [87.6; 98.8] | [92.9; 98.8] | 96.3 [87.7; 97.9] |
| lowo_S | 1 % | PolicyViolation:blackhole | 83.3 | [49.9; 98.2] | [56.6; 98.2] | 81.8 [66.5; 95.9] |
| lowo_S | 1 % | slow_http | 9.3 | [0.3; 30.0] | [0.3; 29.5] | 7.5 [1.2; 22.5] |
| lowo_S | 1 % | http_flood | 11.9 | [0.1; 36.1] | [0.1; 34.1] | 11.9 [1.7; 22.7] |
| lowo_S | 1 % | floods | 36.8 | [8.6; 68.0] | [8.6; 67.4] | 36.8 [27.5; 43.1] |
| lowo_S | 1 % | reflection | 24.1 | [0.5; 55.0] | [0.5; 54.3] | 26.0 [18.9; 31.0] |
| lowo_S | 1 % | pulse | 13.2 | [2.9; 26.9] | [2.7; 26.2] | 13.5 [3.3; 24.2] |
| lowo_S | 1 % | fpr_pooled | 11.6 | [0.5; 32.9] | [0.5; 32.4] | 7.2 [0.8; 15.5] |
| lowo_S | 1 % | fpr_per_run | 11.5 | [0.5; 32.3] | [0.5; 32.0] | 7.0 [0.8; 15.3] |
| lowo_S | 0.1 % | DDoS:syn | 3.8 | [0.0; 13.7] | [0.0; 12.8] | 16.7 [0.1; 28.0] |
| lowo_S | 0.1 % | DDoS:syn_spoof | 10.6 | [0.0; 38.2] | [0.0; 34.3] | 18.2 [1.2; 32.7] |
| lowo_S | 0.1 % | DDoS:udp | 5.3 | [0.0; 14.3] | [0.0; 12.7] | 19.5 [1.8; 39.2] |
| lowo_S | 0.1 % | DDoS:udp_fixed | 2.5 | [0.0; 9.1] | [0.0; 7.5] | 16.5 [1.4; 30.3] |
| lowo_S | 0.1 % | DDoS:icmp | 1.6 | [0.0; 9.9] | [0.0; 6.1] | 1.1 [0.2; 6.6] |
| lowo_S | 0.1 % | DDoS:http_flood | 0.5 | [0.0; 4.3] | [0.0; 2.1] | 0.2 [0.0; 3.6] |
| lowo_S | 0.1 % | DDoS:slow_http | 0.0 | [0.0; 0.7] | [0.0; 0.1] | 0.1 [0.0; 1.5] |
| lowo_S | 0.1 % | DDoS:pulse | 0.1 | [0.0; 1.3] | [0.0; 0.2] | 0.5 [0.0; 1.8] |
| lowo_S | 0.1 % | DDoS:reflection | 0.5 | [0.0; 2.0] | [0.0; 1.5] | 4.9 [0.5; 12.2] |
| lowo_S | 0.1 % | FlowTableSaturation:burst | 0.2 | [0.0; 0.8] | [0.0; 0.6] | 0.1 [0.0; 0.6] |
| lowo_S | 0.1 % | FlowTableSaturation:keepalive | 0.1 | [0.0; 0.8] | [0.0; 0.4] | 0.4 [0.0; 1.4] |
| lowo_S | 0.1 % | ControlPlaneFlood:unknown_dst | 3.3 | [0.0; 17.3] | [0.0; 10.4] | 0.8 [0.1; 9.7] |
| lowo_S | 0.1 % | ControlPlaneFlood:arp | 2.7 | [0.0; 12.4] | [0.0; 10.8] | 2.3 [0.4; 9.6] |
| lowo_S | 0.1 % | PolicyViolation:acl_bypass | 35.3 | [1.8; 78.1] | [1.5; 77.5] | 44.0 [31.7; 58.2] |
| lowo_S | 0.1 % | PolicyViolation:rewrite_tunnel | 50.5 | [16.2; 88.9] | [16.2; 88.5] | 59.8 [42.7; 74.6] |
| lowo_S | 0.1 % | PolicyViolation:acl_tamper | 20.7 | [0.0; 60.1] | [0.0; 60.0] | 27.9 [20.0; 40.5] |
| lowo_S | 0.1 % | PolicyViolation:mirror | 46.1 | [6.9; 85.5] | [8.2; 85.5] | 54.1 [42.5; 66.1] |
| lowo_S | 0.1 % | PolicyViolation:hijack | 34.7 | [4.4; 77.9] | [4.3; 72.2] | 46.5 [31.1; 66.7] |
| lowo_S | 0.1 % | PolicyViolation:blackhole | 35.5 | [0.9; 74.7] | [0.6; 74.5] | 46.2 [32.0; 60.7] |
| lowo_S | 0.1 % | slow_http | 0.0 | [0.0; 0.7] | [0.0; 0.1] | 0.1 [0.0; 1.5] |
| lowo_S | 0.1 % | http_flood | 0.5 | [0.0; 4.3] | [0.0; 2.1] | 0.2 [0.0; 3.6] |
| lowo_S | 0.1 % | floods | 5.2 | [0.1; 15.1] | [0.1; 13.8] | 13.5 [5.2; 22.6] |
| lowo_S | 0.1 % | reflection | 0.5 | [0.0; 2.1] | [0.0; 1.5] | 4.9 [0.5; 12.2] |
| lowo_S | 0.1 % | pulse | 0.1 | [0.0; 1.3] | [0.0; 0.2] | 0.5 [0.0; 1.8] |
| lowo_S | 0.1 % | fpr_pooled | 0.3 | [0.0; 3.3] | [0.0; 1.2] | 0.4 [0.1; 3.2] |
| lowo_S | 0.1 % | fpr_per_run | 0.3 | [0.0; 3.3] | [0.0; 1.1] | 0.4 [0.1; 3.2] |
| lowo_noS | 1 % | DDoS:syn | 0.0 | [0.0; 0.0] | [0.0; 0.0] | 4.8 [0.0; 17.5] |
| lowo_noS | 1 % | DDoS:syn_spoof | 0.0 | [0.0; 0.0] | [0.0; 0.0] | 0.0 [0.0; 0.3] |
| lowo_noS | 1 % | DDoS:udp | 0.0 | [0.0; 0.3] | [0.0; 0.1] | 5.7 [0.0; 11.7] |
| lowo_noS | 1 % | DDoS:udp_fixed | 0.1 | [0.0; 0.4] | [0.0; 0.4] | 0.3 [0.1; 0.8] |
| lowo_noS | 1 % | DDoS:icmp | 0.0 | [0.0; 0.5] | [0.0; 0.0] | 0.1 [0.0; 1.2] |
| lowo_noS | 1 % | DDoS:http_flood | 0.5 | [0.0; 1.9] | [0.0; 1.7] | 0.4 [0.2; 2.3] |
| lowo_noS | 1 % | DDoS:slow_http | 0.8 | [0.1; 5.7] | [0.1; 1.6] | 1.5 [0.3; 16.1] |
| lowo_noS | 1 % | DDoS:pulse | 0.5 | [0.1; 1.6] | [0.1; 1.0] | 0.6 [0.3; 4.0] |
| lowo_noS | 1 % | DDoS:reflection | 3.6 | [0.0; 16.4] | [0.0; 16.6] | 3.3 [0.6; 10.0] |
| lowo_noS | 1 % | FlowTableSaturation:burst | 0.0 | [0.0; 0.3] | [0.0; 0.1] | 0.1 [0.0; 1.3] |
| lowo_noS | 1 % | FlowTableSaturation:keepalive | 0.2 | [0.0; 1.6] | [0.0; 0.6] | 0.5 [0.1; 7.4] |
| lowo_noS | 1 % | ControlPlaneFlood:unknown_dst | 0.0 | [0.0; 0.1] | [0.0; 0.0] | 0.1 [0.0; 1.4] |
| lowo_noS | 1 % | ControlPlaneFlood:arp | 0.3 | [0.0; 2.7] | [0.0; 1.0] | 0.5 [0.1; 9.9] |
| lowo_noS | 1 % | PolicyViolation:acl_bypass | 42.3 | [3.0; 81.5] | [2.9; 81.3] | 43.7 [40.9; 61.7] |
| lowo_noS | 1 % | PolicyViolation:rewrite_tunnel | 49.5 | [11.5; 88.0] | [11.0; 87.5] | 49.5 [42.7; 67.0] |
| lowo_noS | 1 % | PolicyViolation:acl_tamper | 41.9 | [3.6; 81.0] | [3.6; 80.1] | 46.3 [40.3; 73.0] |
| lowo_noS | 1 % | PolicyViolation:mirror | 43.7 | [6.2; 82.2] | [6.2; 81.7] | 50.4 [42.8; 63.6] |
| lowo_noS | 1 % | PolicyViolation:hijack | 41.0 | [1.8; 80.4] | [1.5; 80.4] | 41.9 [40.9; 59.5] |
| lowo_noS | 1 % | PolicyViolation:blackhole | 41.3 | [2.6; 80.1] | [2.5; 80.0] | 42.1 [40.2; 60.5] |
| lowo_noS | 1 % | slow_http | 0.8 | [0.0; 5.7] | [0.0; 1.5] | 1.5 [0.3; 16.1] |
| lowo_noS | 1 % | http_flood | 0.5 | [0.0; 1.9] | [0.0; 1.7] | 0.4 [0.2; 2.3] |
| lowo_noS | 1 % | floods | 0.0 | [0.0; 0.2] | [0.0; 0.1] | 2.3 [0.0; 3.6] |
| lowo_noS | 1 % | reflection | 3.6 | [0.0; 16.9] | [0.0; 16.9] | 3.3 [0.6; 10.0] |
| lowo_noS | 1 % | pulse | 0.5 | [0.1; 1.6] | [0.1; 1.0] | 0.6 [0.3; 4.0] |
| lowo_noS | 1 % | fpr_pooled | 1.0 | [0.4; 6.6] | [0.4; 1.8] | 2.1 [0.6; 16.3] |
| lowo_noS | 1 % | fpr_per_run | 1.0 | [0.4; 6.3] | [0.3; 1.8] | 2.1 [0.6; 16.2] |
| lowo_noS | 0.1 % | DDoS:syn | 0.0 | [0.0; 0.0] | [0.0; 0.0] | 2.7 [0.0; 10.1] |
| lowo_noS | 0.1 % | DDoS:syn_spoof | 0.0 | [0.0; 0.0] | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| lowo_noS | 0.1 % | DDoS:udp | 0.0 | [0.0; 0.1] | [0.0; 0.0] | 1.2 [0.0; 2.7] |
| lowo_noS | 0.1 % | DDoS:udp_fixed | 0.0 | [0.0; 0.0] | [0.0; 0.0] | 0.0 [0.0; 0.4] |
| lowo_noS | 0.1 % | DDoS:icmp | 0.0 | [0.0; 0.1] | [0.0; 0.0] | 0.0 [0.0; 0.8] |
| lowo_noS | 0.1 % | DDoS:http_flood | 0.0 | [0.0; 0.0] | [0.0; 0.0] | 0.0 [0.0; 0.7] |
| lowo_noS | 0.1 % | DDoS:slow_http | 0.0 | [0.0; 2.2] | [0.0; 0.1] | 0.1 [0.0; 8.8] |
| lowo_noS | 0.1 % | DDoS:pulse | 0.0 | [0.0; 0.3] | [0.0; 0.1] | 0.1 [0.0; 1.9] |
| lowo_noS | 0.1 % | DDoS:reflection | 0.0 | [0.0; 0.9] | [0.0; 0.0] | 0.0 [0.0; 4.9] |
| lowo_noS | 0.1 % | FlowTableSaturation:burst | 0.0 | [0.0; 0.1] | [0.0; 0.1] | 0.0 [0.0; 0.8] |
| lowo_noS | 0.1 % | FlowTableSaturation:keepalive | 0.0 | [0.0; 0.4] | [0.0; 0.0] | 0.0 [0.0; 3.9] |
| lowo_noS | 0.1 % | ControlPlaneFlood:unknown_dst | 0.0 | [0.0; 0.0] | [0.0; 0.0] | 0.0 [0.0; 0.6] |
| lowo_noS | 0.1 % | ControlPlaneFlood:arp | 0.0 | [0.0; 0.9] | [0.0; 0.1] | 0.0 [0.0; 4.8] |
| lowo_noS | 0.1 % | PolicyViolation:acl_bypass | 20.9 | [0.5; 59.6] | [0.5; 59.4] | 28.3 [20.7; 41.0] |
| lowo_noS | 0.1 % | PolicyViolation:rewrite_tunnel | 41.8 | [6.6; 78.6] | [5.8; 77.9] | 42.7 [26.1; 59.7] |
| lowo_noS | 0.1 % | PolicyViolation:acl_tamper | 13.2 | [0.0; 39.7] | [0.0; 39.2] | 19.0 [7.4; 51.3] |
| lowo_noS | 0.1 % | PolicyViolation:mirror | 38.7 | [1.1; 77.0] | [0.9; 76.9] | 39.7 [26.9; 54.3] |
| lowo_noS | 0.1 % | PolicyViolation:hijack | 20.0 | [0.1; 58.7] | [0.1; 58.7] | 27.1 [19.9; 38.9] |
| lowo_noS | 0.1 % | PolicyViolation:blackhole | 20.3 | [0.2; 54.2] | [0.3; 54.4] | 22.0 [17.2; 47.5] |
| lowo_noS | 0.1 % | slow_http | 0.0 | [0.0; 2.2] | [0.0; 0.1] | 0.1 [0.0; 8.8] |
| lowo_noS | 0.1 % | http_flood | 0.0 | [0.0; 0.0] | [0.0; 0.0] | 0.0 [0.0; 0.7] |
| lowo_noS | 0.1 % | floods | 0.0 | [0.0; 0.0] | [0.0; 0.0] | 0.8 [0.0; 1.6] |
| lowo_noS | 0.1 % | reflection | 0.0 | [0.0; 1.0] | [0.0; 0.0] | 0.0 [0.0; 4.9] |
| lowo_noS | 0.1 % | pulse | 0.0 | [0.0; 0.3] | [0.0; 0.1] | 0.1 [0.0; 1.9] |
| lowo_noS | 0.1 % | fpr_pooled | 0.1 | [0.0; 2.9] | [0.0; 0.3] | 0.1 [0.1; 9.8] |
| lowo_noS | 0.1 % | fpr_per_run | 0.1 | [0.0; 3.0] | [0.0; 0.2] | 0.1 [0.1; 9.7] |
| article | 1 % | DDoS:syn | 11.6 | [0.6; 31.1] | [0.6; 30.9] | 14.3 [10.1; 19.3] |
| article | 1 % | DDoS:syn_spoof | 22.6 | [3.2; 46.7] | [3.0; 46.2] | 25.4 [16.3; 29.4] |
| article | 1 % | DDoS:udp | 10.5 | [0.1; 30.0] | [0.1; 29.9] | 14.0 [9.3; 17.6] |
| article | 1 % | DDoS:udp_fixed | 14.4 | [0.7; 35.1] | [0.5; 34.6] | 17.1 [9.1; 20.9] |
| article | 1 % | DDoS:icmp | 14.0 | [1.3; 40.5] | [1.3; 40.3] | 14.7 [3.8; 26.5] |
| article | 1 % | DDoS:http_flood | 3.0 | [0.2; 11.0] | [0.2; 11.0] | 4.7 [0.7; 8.6] |
| article | 1 % | DDoS:slow_http | 1.1 | [0.4; 2.6] | [0.4; 1.9] | 1.7 [0.6; 6.5] |
| article | 1 % | DDoS:pulse | 2.8 | [0.7; 7.8] | [0.7; 7.3] | 3.9 [0.6; 13.8] |
| article | 1 % | DDoS:reflection | 2.2 | [0.4; 5.8] | [0.4; 5.6] | 4.9 [1.9; 8.1] |
| article | 1 % | FlowTableSaturation:burst | 10.1 | [0.5; 28.8] | [0.5; 28.4] | 10.9 [8.4; 12.4] |
| article | 1 % | FlowTableSaturation:keepalive | 4.7 | [0.6; 13.4] | [0.6; 12.7] | 5.7 [1.4; 12.6] |
| article | 1 % | ControlPlaneFlood:unknown_dst | 6.4 | [0.7; 14.6] | [0.7; 14.2] | 7.8 [5.2; 11.4] |
| article | 1 % | ControlPlaneFlood:arp | 1.3 | [0.3; 3.4] | [0.3; 3.2] | 2.5 [1.0; 7.2] |
| article | 1 % | PolicyViolation:acl_bypass | 61.8 | [36.2; 85.6] | [36.1; 85.5] | 63.6 [59.3; 67.9] |
| article | 1 % | PolicyViolation:rewrite_tunnel | 61.8 | [36.5; 84.9] | [36.5; 84.7] | 62.5 [52.2; 66.6] |
| article | 1 % | PolicyViolation:acl_tamper | 37.3 | [13.0; 64.0] | [12.9; 63.7] | 39.9 [30.0; 46.8] |
| article | 1 % | PolicyViolation:mirror | 55.3 | [30.4; 80.2] | [30.1; 79.8] | 63.1 [51.2; 73.3] |
| article | 1 % | PolicyViolation:hijack | 61.7 | [36.2; 84.9] | [35.8; 84.8] | 62.9 [57.3; 69.7] |
| article | 1 % | PolicyViolation:blackhole | 41.7 | [18.4; 67.0] | [18.2; 66.6] | 43.4 [35.6; 55.5] |
| article | 1 % | slow_http | 1.1 | [0.5; 2.6] | [0.4; 1.9] | 1.7 [0.6; 6.5] |
| article | 1 % | http_flood | 3.0 | [0.2; 11.2] | [0.2; 11.0] | 4.7 [0.7; 8.6] |
| article | 1 % | floods | 13.9 | [2.6; 32.1] | [2.5; 32.0] | 16.4 [10.6; 20.7] |
| article | 1 % | reflection | 2.2 | [0.4; 5.8] | [0.4; 5.6] | 4.9 [1.9; 8.1] |
| article | 1 % | pulse | 2.8 | [0.7; 7.3] | [0.7; 6.9] | 3.9 [0.6; 13.8] |
| article | 1 % | fpr_pooled | 1.5 | [0.7; 3.7] | [0.6; 3.3] | 2.2 [0.7; 8.4] |
| article | 1 % | fpr_per_run | 1.5 | [0.7; 3.5] | [0.6; 3.2] | 2.2 [0.7; 8.3] |
| article | 0.1 % | DDoS:syn | 1.3 | [0.0; 4.9] | [0.0; 4.9] | 4.3 [0.0; 9.5] |
| article | 0.1 % | DDoS:syn_spoof | 1.2 | [0.0; 6.2] | [0.0; 4.9] | 5.2 [0.0; 12.6] |
| article | 0.1 % | DDoS:udp | 0.1 | [0.0; 0.2] | [0.0; 0.1] | 0.8 [0.1; 3.8] |
| article | 0.1 % | DDoS:udp_fixed | 0.6 | [0.0; 7.6] | [0.0; 1.7] | 0.7 [0.0; 4.0] |
| article | 0.1 % | DDoS:icmp | 2.8 | [0.0; 16.0] | [0.0; 11.0] | 4.6 [0.1; 8.8] |
| article | 0.1 % | DDoS:http_flood | 0.0 | [0.0; 0.3] | [0.0; 0.0] | 0.0 [0.0; 0.2] |
| article | 0.1 % | DDoS:slow_http | 0.0 | [0.0; 0.1] | [0.0; 0.0] | 0.0 [0.0; 0.1] |
| article | 0.1 % | DDoS:pulse | 0.1 | [0.0; 0.4] | [0.0; 0.4] | 0.1 [0.0; 0.4] |
| article | 0.1 % | DDoS:reflection | 0.0 | [0.0; 0.1] | [0.0; 0.1] | 0.1 [0.0; 1.1] |
| article | 0.1 % | FlowTableSaturation:burst | 0.0 | [0.0; 0.2] | [0.0; 0.2] | 0.1 [0.0; 0.3] |
| article | 0.1 % | FlowTableSaturation:keepalive | 0.0 | [0.0; 0.1] | [0.0; 0.1] | 0.1 [0.0; 0.1] |
| article | 0.1 % | ControlPlaneFlood:unknown_dst | 1.3 | [0.0; 4.2] | [0.0; 4.3] | 1.8 [1.3; 3.1] |
| article | 0.1 % | ControlPlaneFlood:arp | 0.0 | [0.0; 0.2] | [0.0; 0.2] | 0.2 [0.0; 0.6] |
| article | 0.1 % | PolicyViolation:acl_bypass | 41.9 | [16.2; 68.1] | [16.1; 68.1] | 46.2 [38.1; 49.4] |
| article | 0.1 % | PolicyViolation:rewrite_tunnel | 40.1 | [16.4; 64.4] | [16.4; 64.2] | 43.3 [35.2; 48.3] |
| article | 0.1 % | PolicyViolation:acl_tamper | 16.2 | [1.6; 38.4] | [1.7; 36.8] | 18.8 [15.4; 23.4] |
| article | 0.1 % | PolicyViolation:mirror | 35.6 | [11.0; 62.7] | [11.0; 62.6] | 48.5 [32.0; 64.5] |
| article | 0.1 % | PolicyViolation:hijack | 42.9 | [16.6; 69.9] | [16.8; 69.6] | 46.5 [38.0; 51.9] |
| article | 0.1 % | PolicyViolation:blackhole | 28.7 | [7.1; 53.7] | [7.1; 53.6] | 30.4 [27.2; 35.4] |
| article | 0.1 % | slow_http | 0.0 | [0.0; 0.1] | [0.0; 0.1] | 0.0 [0.0; 0.1] |
| article | 0.1 % | http_flood | 0.0 | [0.0; 0.3] | [0.0; 0.0] | 0.0 [0.0; 0.2] |
| article | 0.1 % | floods | 1.3 | [0.0; 5.0] | [0.0; 3.7] | 3.4 [0.6; 5.1] |
| article | 0.1 % | reflection | 0.0 | [0.0; 0.1] | [0.0; 0.1] | 0.1 [0.0; 1.1] |
| article | 0.1 % | pulse | 0.1 | [0.0; 0.4] | [0.0; 0.3] | 0.1 [0.0; 0.4] |
| article | 0.1 % | fpr_pooled | 0.1 | [0.1; 0.3] | [0.1; 0.2] | 0.2 [0.1; 0.6] |
| article | 0.1 % | fpr_per_run | 0.1 | [0.1; 0.3] | [0.1; 0.2] | 0.2 [0.1; 0.6] |

Правила при замороженных порогах (те же восемь прогонов):

| Правило | FPR | Мера | Значение | 95 % интервал | 45 пар |
|---|---|---|---|---|---|
| rule_s | 1 % | DDoS:syn | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | DDoS:syn_spoof | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | DDoS:udp | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | DDoS:udp_fixed | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | DDoS:icmp | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | DDoS:http_flood | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | DDoS:slow_http | 98.4 | [98.0; 98.9] | 98.5 [98.2; 98.8] |
| rule_s | 1 % | DDoS:pulse | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | DDoS:reflection | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | FlowTableSaturation:burst | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | FlowTableSaturation:keepalive | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | ControlPlaneFlood:unknown_dst | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | ControlPlaneFlood:arp | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | PolicyViolation:acl_bypass | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | PolicyViolation:rewrite_tunnel | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | PolicyViolation:acl_tamper | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | PolicyViolation:mirror | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | PolicyViolation:hijack | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | PolicyViolation:blackhole | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | slow_http | 98.4 | [98.0; 98.9] | 98.5 [98.2; 98.8] |
| rule_s | 1 % | http_flood | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | floods | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | reflection | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | pulse | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | fpr_pooled | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 1 % | fpr_per_run | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | DDoS:syn | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | DDoS:syn_spoof | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | DDoS:udp | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | DDoS:udp_fixed | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | DDoS:icmp | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | DDoS:http_flood | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | DDoS:slow_http | 98.4 | [98.0; 98.9] | 98.5 [98.2; 98.8] |
| rule_s | 0.1 % | DDoS:pulse | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | DDoS:reflection | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | FlowTableSaturation:burst | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | FlowTableSaturation:keepalive | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | ControlPlaneFlood:unknown_dst | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | ControlPlaneFlood:arp | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | PolicyViolation:acl_bypass | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | PolicyViolation:rewrite_tunnel | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | PolicyViolation:acl_tamper | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | PolicyViolation:mirror | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | PolicyViolation:hijack | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | PolicyViolation:blackhole | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | slow_http | 98.4 | [98.0; 98.9] | 98.5 [98.2; 98.8] |
| rule_s | 0.1 % | http_flood | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | floods | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | reflection | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | pulse | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | fpr_pooled | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_s | 0.1 % | fpr_per_run | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 1 % | DDoS:syn | 3.7 | [0.4; 7.0] | 6.7 [0.4; 12.6] |
| rule_refl | 1 % | DDoS:syn_spoof | 22.6 | [12.3; 32.8] | 17.1 [6.2; 32.8] |
| rule_refl | 1 % | DDoS:udp | 99.8 | [99.8; 99.8] | 99.9 [99.8; 100.0] |
| rule_refl | 1 % | DDoS:udp_fixed | 99.7 | [99.7; 99.7] | 99.7 [99.6; 99.7] |
| rule_refl | 1 % | DDoS:icmp | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 1 % | DDoS:http_flood | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 1 % | DDoS:slow_http | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 1 % | DDoS:pulse | 17.9 | [15.8; 19.7] | 17.9 [16.5; 19.6] |
| rule_refl | 1 % | DDoS:reflection | 99.7 | [99.6; 99.8] | 99.7 [99.7; 99.8] |
| rule_refl | 1 % | FlowTableSaturation:burst | 0.2 | [0.0; 0.4] | 0.2 [0.0; 0.2] |
| rule_refl | 1 % | FlowTableSaturation:keepalive | 99.8 | [99.7; 99.9] | 99.8 [99.8; 99.9] |
| rule_refl | 1 % | ControlPlaneFlood:unknown_dst | 2.0 | [0.1; 4.7] | 1.9 [0.1; 2.0] |
| rule_refl | 1 % | ControlPlaneFlood:arp | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 1 % | PolicyViolation:acl_bypass | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 1 % | PolicyViolation:rewrite_tunnel | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 1 % | PolicyViolation:acl_tamper | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 1 % | PolicyViolation:mirror | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 1 % | PolicyViolation:hijack | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 1 % | PolicyViolation:blackhole | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 1 % | slow_http | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 1 % | http_flood | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 1 % | floods | 27.9 | [7.1; 49.5] | 36.5 [18.2; 48.4] |
| rule_refl | 1 % | reflection | 99.7 | [99.6; 99.8] | 99.7 [99.7; 99.8] |
| rule_refl | 1 % | pulse | 17.9 | [15.8; 19.7] | 17.9 [16.5; 19.6] |
| rule_refl | 1 % | fpr_pooled | 0.1 | [0.0; 0.1] | 0.1 [0.1; 0.1] |
| rule_refl | 1 % | fpr_per_run | 0.1 | [0.0; 0.1] | 0.1 [0.1; 0.1] |
| rule_refl | 0.1 % | DDoS:syn | 3.7 | [0.4; 7.0] | 6.7 [0.4; 12.6] |
| rule_refl | 0.1 % | DDoS:syn_spoof | 22.6 | [12.3; 32.8] | 17.1 [6.2; 32.8] |
| rule_refl | 0.1 % | DDoS:udp | 99.8 | [99.8; 99.8] | 99.9 [99.8; 100.0] |
| rule_refl | 0.1 % | DDoS:udp_fixed | 99.7 | [99.7; 99.7] | 99.7 [99.6; 99.7] |
| rule_refl | 0.1 % | DDoS:icmp | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 0.1 % | DDoS:http_flood | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 0.1 % | DDoS:slow_http | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 0.1 % | DDoS:pulse | 17.9 | [15.8; 19.7] | 17.9 [16.5; 19.6] |
| rule_refl | 0.1 % | DDoS:reflection | 99.7 | [99.6; 99.8] | 99.7 [99.7; 99.8] |
| rule_refl | 0.1 % | FlowTableSaturation:burst | 0.2 | [0.0; 0.4] | 0.2 [0.0; 0.2] |
| rule_refl | 0.1 % | FlowTableSaturation:keepalive | 99.8 | [99.7; 99.9] | 99.8 [99.8; 99.9] |
| rule_refl | 0.1 % | ControlPlaneFlood:unknown_dst | 2.0 | [0.1; 4.7] | 1.9 [0.1; 2.0] |
| rule_refl | 0.1 % | ControlPlaneFlood:arp | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 0.1 % | PolicyViolation:acl_bypass | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 0.1 % | PolicyViolation:rewrite_tunnel | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 0.1 % | PolicyViolation:acl_tamper | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 0.1 % | PolicyViolation:mirror | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 0.1 % | PolicyViolation:hijack | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 0.1 % | PolicyViolation:blackhole | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 0.1 % | slow_http | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 0.1 % | http_flood | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| rule_refl | 0.1 % | floods | 27.9 | [6.4; 49.5] | 36.5 [18.2; 48.4] |
| rule_refl | 0.1 % | reflection | 99.7 | [99.6; 99.8] | 99.7 [99.7; 99.8] |
| rule_refl | 0.1 % | pulse | 17.9 | [15.8; 19.7] | 17.9 [16.5; 19.6] |
| rule_refl | 0.1 % | fpr_pooled | 0.1 | [0.0; 0.1] | 0.1 [0.1; 0.1] |
| rule_refl | 0.1 % | fpr_per_run | 0.1 | [0.0; 0.1] | 0.1 [0.1; 0.1] |
| binding | 1 % | DDoS:syn | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 1 % | DDoS:syn_spoof | 99.6 | [99.5; 99.6] | 99.6 [99.5; 99.6] |
| binding | 1 % | DDoS:udp | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 1 % | DDoS:udp_fixed | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 1 % | DDoS:icmp | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 1 % | DDoS:http_flood | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 1 % | DDoS:slow_http | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 1 % | DDoS:pulse | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 1 % | DDoS:reflection | 99.5 | [99.5; 99.6] | 99.6 [99.5; 99.6] |
| binding | 1 % | FlowTableSaturation:burst | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 1 % | FlowTableSaturation:keepalive | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 1 % | ControlPlaneFlood:unknown_dst | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 1 % | ControlPlaneFlood:arp | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 1 % | PolicyViolation:acl_bypass | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 1 % | PolicyViolation:rewrite_tunnel | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 1 % | PolicyViolation:acl_tamper | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 1 % | PolicyViolation:mirror | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 1 % | PolicyViolation:hijack | 99.3 | [99.2; 99.5] | 99.3 [99.2; 99.5] |
| binding | 1 % | PolicyViolation:blackhole | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 1 % | slow_http | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 1 % | http_flood | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 1 % | floods | 20.4 | [0.0; 41.7] | 20.6 [9.8; 30.4] |
| binding | 1 % | reflection | 99.5 | [99.5; 99.6] | 99.6 [99.5; 99.6] |
| binding | 1 % | pulse | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 1 % | fpr_pooled | 1.6 | [0.9; 2.4] | 1.5 [1.2; 1.9] |
| binding | 1 % | fpr_per_run | 1.6 | [0.8; 2.4] | 1.5 [1.1; 1.9] |
| binding | 0.1 % | DDoS:syn | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 0.1 % | DDoS:syn_spoof | 99.6 | [99.5; 99.6] | 99.6 [99.5; 99.6] |
| binding | 0.1 % | DDoS:udp | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 0.1 % | DDoS:udp_fixed | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 0.1 % | DDoS:icmp | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 0.1 % | DDoS:http_flood | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 0.1 % | DDoS:slow_http | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 0.1 % | DDoS:pulse | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 0.1 % | DDoS:reflection | 99.5 | [99.5; 99.6] | 99.6 [99.5; 99.6] |
| binding | 0.1 % | FlowTableSaturation:burst | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 0.1 % | FlowTableSaturation:keepalive | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 0.1 % | ControlPlaneFlood:unknown_dst | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 0.1 % | ControlPlaneFlood:arp | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 0.1 % | PolicyViolation:acl_bypass | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 0.1 % | PolicyViolation:rewrite_tunnel | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 0.1 % | PolicyViolation:acl_tamper | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 0.1 % | PolicyViolation:mirror | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 0.1 % | PolicyViolation:hijack | 99.3 | [99.2; 99.5] | 99.3 [99.2; 99.5] |
| binding | 0.1 % | PolicyViolation:blackhole | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 0.1 % | slow_http | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 0.1 % | http_flood | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 0.1 % | floods | 20.4 | [0.0; 41.7] | 20.6 [9.8; 30.4] |
| binding | 0.1 % | reflection | 99.5 | [99.5; 99.6] | 99.6 [99.5; 99.6] |
| binding | 0.1 % | pulse | 0.0 | [0.0; 0.0] | 0.0 [0.0; 0.0] |
| binding | 0.1 % | fpr_pooled | 1.6 | [0.8; 2.4] | 1.5 [1.2; 1.9] |
| binding | 0.1 % | fpr_per_run | 1.6 | [0.8; 2.4] | 1.5 [1.1; 1.9] |

## Сверка: [П] 7: меры `d2s` при замороженных порогах (сводка второго вскрытия)

Сравнено 935, не совпало 0.

| Что | Получено | В сводке | Совпало |
|---|---|---|---|
| dtcatgard_S DDoS:syn TPR 1 | 0.9959060199482693 | 0.9959060199482693 | да |
| dtcatgard_S DDoS:syn runs 1 | 3 | 3 | да |
| dtcatgard_S DDoS:syn_spoof TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_S DDoS:syn_spoof runs 1 | 3 | 3 | да |
| dtcatgard_S DDoS:udp TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_S DDoS:udp runs 1 | 2 | 2 | да |
| dtcatgard_S DDoS:udp_fixed TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_S DDoS:udp_fixed runs 1 | 2 | 2 | да |
| dtcatgard_S DDoS:icmp TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_S DDoS:icmp runs 1 | 2 | 2 | да |
| dtcatgard_S DDoS:http_flood TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_S DDoS:http_flood runs 1 | 8 | 8 | да |
| dtcatgard_S DDoS:slow_http TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_S DDoS:slow_http runs 1 | 5 | 5 | да |
| dtcatgard_S DDoS:pulse TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_S DDoS:pulse runs 1 | 5 | 5 | да |
| dtcatgard_S DDoS:reflection TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_S DDoS:reflection runs 1 | 7 | 7 | да |
| dtcatgard_S FlowTableSaturation:burst TPR 1 | 0.9999706744868035 | 0.9999706744868035 | да |
| dtcatgard_S FlowTableSaturation:burst runs 1 | 10 | 10 | да |
| dtcatgard_S FlowTableSaturation:keepalive TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_S FlowTableSaturation:keepalive runs 1 | 9 | 9 | да |
| dtcatgard_S ControlPlaneFlood:unknown_dst TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_S ControlPlaneFlood:unknown_dst runs 1 | 10 | 10 | да |
| dtcatgard_S ControlPlaneFlood:arp TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_S ControlPlaneFlood:arp runs 1 | 9 | 9 | да |
| dtcatgard_S PolicyViolation:acl_bypass TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_S PolicyViolation:acl_bypass runs 1 | 4 | 4 | да |
| dtcatgard_S PolicyViolation:rewrite_tunnel TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_S PolicyViolation:rewrite_tunnel runs 1 | 4 | 4 | да |
| dtcatgard_S PolicyViolation:acl_tamper TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_S PolicyViolation:acl_tamper runs 1 | 3 | 3 | да |
| dtcatgard_S PolicyViolation:mirror TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_S PolicyViolation:mirror runs 1 | 3 | 3 | да |
| dtcatgard_S PolicyViolation:hijack TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_S PolicyViolation:hijack runs 1 | 3 | 3 | да |
| dtcatgard_S PolicyViolation:blackhole TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_S PolicyViolation:blackhole runs 1 | 3 | 3 | да |
| dtcatgard_S DDoS:slow_post TPR 1 | None | None | да |
| dtcatgard_S DDoS:slow_post runs 1 | 0 | 0 | да |
| dtcatgard_S DDoS:slow_read TPR 1 | None | None | да |
| dtcatgard_S DDoS:slow_read runs 1 | 0 | 0 | да |
| dtcatgard_S DDoS:reflection_np TPR 1 | None | None | да |
| dtcatgard_S DDoS:reflection_np runs 1 | 0 | 0 | да |
| dtcatgard_S DDoS:pulse_feint TPR 1 | None | None | да |
| dtcatgard_S DDoS:pulse_feint runs 1 | 0 | 0 | да |
| dtcatgard_S slow_http TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_S slow_http runs 1 | 5 | 5 | да |
| dtcatgard_S http_flood TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_S http_flood runs 1 | 8 | 8 | да |
| dtcatgard_S floods TPR 1 | 0.9985367220264063 | 0.9985367220264063 | да |
| dtcatgard_S floods runs 1 | 7 | 7 | да |
| dtcatgard_S reflection TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_S reflection runs 1 | 7 | 7 | да |
| dtcatgard_S pulse TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_S pulse runs 1 | 5 | 5 | да |
| dtcatgard_S tpr_at_fpr1 | 0.9998924842344671 | 0.9998924842344671 | да |
| dtcatgard_S fpr_at_fpr1 | 0.9966873467696452 | 0.9966873467696452 | да |
| dtcatgard_S DDoS:syn TPR 0.1 | 0.16095090486772962 | 0.16095090486772962 | да |
| dtcatgard_S DDoS:syn runs 0.1 | 3 | 3 | да |
| dtcatgard_S DDoS:syn_spoof TPR 0.1 | 0.15190553045801705 | 0.15190553045801705 | да |
| dtcatgard_S DDoS:syn_spoof runs 0.1 | 3 | 3 | да |
| dtcatgard_S DDoS:udp TPR 0.1 | 0.14469356659142213 | 0.14469356659142213 | да |
| dtcatgard_S DDoS:udp runs 0.1 | 2 | 2 | да |
| dtcatgard_S DDoS:udp_fixed TPR 0.1 | 0.13742598684210525 | 0.13742598684210525 | да |
| dtcatgard_S DDoS:udp_fixed runs 0.1 | 2 | 2 | да |
| dtcatgard_S DDoS:icmp TPR 0.1 | 0.2303856942496494 | 0.2303856942496494 | да |
| dtcatgard_S DDoS:icmp runs 0.1 | 2 | 2 | да |
| dtcatgard_S DDoS:http_flood TPR 0.1 | 0.29005726683601596 | 0.29005726683601596 | да |
| dtcatgard_S DDoS:http_flood runs 0.1 | 8 | 8 | да |
| dtcatgard_S DDoS:slow_http TPR 0.1 | 0.45687796279884646 | 0.45687796279884646 | да |
| dtcatgard_S DDoS:slow_http runs 0.1 | 5 | 5 | да |
| dtcatgard_S DDoS:pulse TPR 0.1 | 0.3418709726740292 | 0.3418709726740292 | да |
| dtcatgard_S DDoS:pulse runs 0.1 | 5 | 5 | да |
| dtcatgard_S DDoS:reflection TPR 0.1 | 0.17508662292014884 | 0.17508662292014884 | да |
| dtcatgard_S DDoS:reflection runs 0.1 | 7 | 7 | да |
| dtcatgard_S FlowTableSaturation:burst TPR 0.1 | 0.2565291895136161 | 0.2565291895136161 | да |
| dtcatgard_S FlowTableSaturation:burst runs 0.1 | 10 | 10 | да |
| dtcatgard_S FlowTableSaturation:keepalive TPR 0.1 | 0.2438658332130948 | 0.2438658332130948 | да |
| dtcatgard_S FlowTableSaturation:keepalive runs 0.1 | 9 | 9 | да |
| dtcatgard_S ControlPlaneFlood:unknown_dst TPR 0.1 | 0.20341765856284919 | 0.20341765856284919 | да |
| dtcatgard_S ControlPlaneFlood:unknown_dst runs 0.1 | 10 | 10 | да |
| dtcatgard_S ControlPlaneFlood:arp TPR 0.1 | 0.283874086514017 | 0.283874086514017 | да |
| dtcatgard_S ControlPlaneFlood:arp runs 0.1 | 9 | 9 | да |
| dtcatgard_S PolicyViolation:acl_bypass TPR 0.1 | 0.9109450214773425 | 0.9109450214773425 | да |
| dtcatgard_S PolicyViolation:acl_bypass runs 0.1 | 4 | 4 | да |
| dtcatgard_S PolicyViolation:rewrite_tunnel TPR 0.1 | 0.8264429143313144 | 0.8264429143313144 | да |
| dtcatgard_S PolicyViolation:rewrite_tunnel runs 0.1 | 4 | 4 | да |
| dtcatgard_S PolicyViolation:acl_tamper TPR 0.1 | 0.6775610105654815 | 0.6775610105654815 | да |
| dtcatgard_S PolicyViolation:acl_tamper runs 0.1 | 3 | 3 | да |
| dtcatgard_S PolicyViolation:mirror TPR 0.1 | 0.8497473889336656 | 0.8497473889336656 | да |
| dtcatgard_S PolicyViolation:mirror runs 0.1 | 3 | 3 | да |
| dtcatgard_S PolicyViolation:hijack TPR 0.1 | 0.9333252873154347 | 0.9333252873154347 | да |
| dtcatgard_S PolicyViolation:hijack runs 0.1 | 3 | 3 | да |
| dtcatgard_S PolicyViolation:blackhole TPR 0.1 | 0.7803796357477755 | 0.7803796357477755 | да |
| dtcatgard_S PolicyViolation:blackhole runs 0.1 | 3 | 3 | да |
| dtcatgard_S DDoS:slow_post TPR 0.1 | None | None | да |
| dtcatgard_S DDoS:slow_post runs 0.1 | 0 | 0 | да |
| dtcatgard_S DDoS:slow_read TPR 0.1 | None | None | да |
| dtcatgard_S DDoS:slow_read runs 0.1 | 0 | 0 | да |
| dtcatgard_S DDoS:reflection_np TPR 0.1 | None | None | да |
| dtcatgard_S DDoS:reflection_np runs 0.1 | 0 | 0 | да |
| dtcatgard_S DDoS:pulse_feint TPR 0.1 | None | None | да |
| dtcatgard_S DDoS:pulse_feint runs 0.1 | 0 | 0 | да |
| dtcatgard_S slow_http TPR 0.1 | 0.45687796279884646 | 0.45687796279884646 | да |
| dtcatgard_S slow_http runs 0.1 | 5 | 5 | да |
| dtcatgard_S http_flood TPR 0.1 | 0.29005726683601596 | 0.29005726683601596 | да |
| dtcatgard_S http_flood runs 0.1 | 8 | 8 | да |
| dtcatgard_S floods TPR 0.1 | 0.16269165013393308 | 0.16269165013393308 | да |
| dtcatgard_S floods runs 0.1 | 7 | 7 | да |
| dtcatgard_S reflection TPR 0.1 | 0.17508662292014884 | 0.17508662292014884 | да |
| dtcatgard_S reflection runs 0.1 | 7 | 7 | да |
| dtcatgard_S pulse TPR 0.1 | 0.3418709726740292 | 0.3418709726740292 | да |
| dtcatgard_S pulse runs 0.1 | 5 | 5 | да |
| dtcatgard_S tpr_at_fpr0.1 | 0.3677432027292463 | 0.3677432027292463 | да |
| dtcatgard_S fpr_at_fpr0.1 | 0.4708663773754302 | 0.4708663773754302 | да |
| dtcatgard_noS DDoS:syn TPR 1 | 0.9263180635291166 | 0.9263180635291166 | да |
| dtcatgard_noS DDoS:syn runs 1 | 3 | 3 | да |
| dtcatgard_noS DDoS:syn_spoof TPR 1 | 0.9150359056523543 | 0.9150359056523543 | да |
| dtcatgard_noS DDoS:syn_spoof runs 1 | 3 | 3 | да |
| dtcatgard_noS DDoS:udp TPR 1 | 0.9325470278404817 | 0.9325470278404817 | да |
| dtcatgard_noS DDoS:udp runs 1 | 2 | 2 | да |
| dtcatgard_noS DDoS:udp_fixed TPR 1 | 0.9791036184210526 | 0.9791036184210526 | да |
| dtcatgard_noS DDoS:udp_fixed runs 1 | 2 | 2 | да |
| dtcatgard_noS DDoS:icmp TPR 1 | 0.9777579643358045 | 0.9777579643358045 | да |
| dtcatgard_noS DDoS:icmp runs 1 | 2 | 2 | да |
| dtcatgard_noS DDoS:http_flood TPR 1 | 0.9528228003622596 | 0.9528228003622596 | да |
| dtcatgard_noS DDoS:http_flood runs 1 | 8 | 8 | да |
| dtcatgard_noS DDoS:slow_http TPR 1 | 0.9626605509220464 | 0.9626605509220464 | да |
| dtcatgard_noS DDoS:slow_http runs 1 | 5 | 5 | да |
| dtcatgard_noS DDoS:pulse TPR 1 | 0.9608518469960831 | 0.9608518469960831 | да |
| dtcatgard_noS DDoS:pulse runs 1 | 5 | 5 | да |
| dtcatgard_noS DDoS:reflection TPR 1 | 0.9584302635108642 | 0.9584302635108642 | да |
| dtcatgard_noS DDoS:reflection runs 1 | 7 | 7 | да |
| dtcatgard_noS FlowTableSaturation:burst TPR 1 | 0.9348093568618318 | 0.9348093568618318 | да |
| dtcatgard_noS FlowTableSaturation:burst runs 1 | 10 | 10 | да |
| dtcatgard_noS FlowTableSaturation:keepalive TPR 1 | 0.9483554701439799 | 0.9483554701439799 | да |
| dtcatgard_noS FlowTableSaturation:keepalive runs 1 | 9 | 9 | да |
| dtcatgard_noS ControlPlaneFlood:unknown_dst TPR 1 | 0.9423958241834582 | 0.9423958241834582 | да |
| dtcatgard_noS ControlPlaneFlood:unknown_dst runs 1 | 10 | 10 | да |
| dtcatgard_noS ControlPlaneFlood:arp TPR 1 | 0.9531956742963347 | 0.9531956742963347 | да |
| dtcatgard_noS ControlPlaneFlood:arp runs 1 | 9 | 9 | да |
| dtcatgard_noS PolicyViolation:acl_bypass TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_noS PolicyViolation:acl_bypass runs 1 | 4 | 4 | да |
| dtcatgard_noS PolicyViolation:rewrite_tunnel TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_noS PolicyViolation:rewrite_tunnel runs 1 | 4 | 4 | да |
| dtcatgard_noS PolicyViolation:acl_tamper TPR 1 | 1.0 | 1.0 | да |
| dtcatgard_noS PolicyViolation:acl_tamper runs 1 | 3 | 3 | да |
| dtcatgard_noS PolicyViolation:mirror TPR 1 | 0.9997481234920919 | 0.9997481234920919 | да |
| dtcatgard_noS PolicyViolation:mirror runs 1 | 3 | 3 | да |
| dtcatgard_noS PolicyViolation:hijack TPR 1 | 0.9998778998778999 | 0.9998778998778999 | да |
| dtcatgard_noS PolicyViolation:hijack runs 1 | 3 | 3 | да |
| dtcatgard_noS PolicyViolation:blackhole TPR 1 | 0.999489660158313 | 0.999489660158313 | да |
| dtcatgard_noS PolicyViolation:blackhole runs 1 | 3 | 3 | да |
| dtcatgard_noS DDoS:slow_post TPR 1 | None | None | да |
| dtcatgard_noS DDoS:slow_post runs 1 | 0 | 0 | да |
| dtcatgard_noS DDoS:slow_read TPR 1 | None | None | да |
| dtcatgard_noS DDoS:slow_read runs 1 | 0 | 0 | да |
| dtcatgard_noS DDoS:reflection_np TPR 1 | None | None | да |
| dtcatgard_noS DDoS:reflection_np runs 1 | 0 | 0 | да |
| dtcatgard_noS DDoS:pulse_feint TPR 1 | None | None | да |
| dtcatgard_noS DDoS:pulse_feint runs 1 | 0 | 0 | да |
| dtcatgard_noS slow_http TPR 1 | 0.9626605509220464 | 0.9626605509220464 | да |
| dtcatgard_noS slow_http runs 1 | 5 | 5 | да |
| dtcatgard_noS http_flood TPR 1 | 0.9528228003622596 | 0.9528228003622596 | да |
| dtcatgard_noS http_flood runs 1 | 8 | 8 | да |
| dtcatgard_noS floods TPR 1 | 0.9424308033901709 | 0.9424308033901709 | да |
| dtcatgard_noS floods runs 1 | 7 | 7 | да |
| dtcatgard_noS reflection TPR 1 | 0.9584302635108642 | 0.9584302635108642 | да |
| dtcatgard_noS reflection runs 1 | 7 | 7 | да |
| dtcatgard_noS pulse TPR 1 | 0.9608518469960831 | 0.9608518469960831 | да |
| dtcatgard_noS pulse runs 1 | 5 | 5 | да |
| dtcatgard_noS tpr_at_fpr1 | 0.9580233640028947 | 0.9580233640028947 | да |
| dtcatgard_noS fpr_at_fpr1 | 0.9583052291117531 | 0.9583052291117531 | да |
| dtcatgard_noS DDoS:syn TPR 0.1 | 0.138238035287407 | 0.138238035287407 | да |
| dtcatgard_noS DDoS:syn runs 0.1 | 3 | 3 | да |
| dtcatgard_noS DDoS:syn_spoof TPR 0.1 | 0.1364662234510803 | 0.1364662234510803 | да |
| dtcatgard_noS DDoS:syn_spoof runs 0.1 | 3 | 3 | да |
| dtcatgard_noS DDoS:udp TPR 0.1 | 0.14721858540255833 | 0.14721858540255833 | да |
| dtcatgard_noS DDoS:udp runs 0.1 | 2 | 2 | да |
| dtcatgard_noS DDoS:udp_fixed TPR 0.1 | 0.15004934210526316 | 0.15004934210526316 | да |
| dtcatgard_noS DDoS:udp_fixed runs 0.1 | 2 | 2 | да |
| dtcatgard_noS DDoS:icmp TPR 0.1 | 0.15468543378080546 | 0.15468543378080546 | да |
| dtcatgard_noS DDoS:icmp runs 0.1 | 2 | 2 | да |
| dtcatgard_noS DDoS:http_flood TPR 0.1 | 0.16012414568573385 | 0.16012414568573385 | да |
| dtcatgard_noS DDoS:http_flood runs 0.1 | 8 | 8 | да |
| dtcatgard_noS DDoS:slow_http TPR 0.1 | 0.1576322189386069 | 0.1576322189386069 | да |
| dtcatgard_noS DDoS:slow_http runs 0.1 | 5 | 5 | да |
| dtcatgard_noS DDoS:pulse TPR 0.1 | 0.12369241791932362 | 0.12369241791932362 | да |
| dtcatgard_noS DDoS:pulse runs 0.1 | 5 | 5 | да |
| dtcatgard_noS DDoS:reflection TPR 0.1 | 0.18397182614198357 | 0.18397182614198357 | да |
| dtcatgard_noS DDoS:reflection runs 0.1 | 7 | 7 | да |
| dtcatgard_noS FlowTableSaturation:burst TPR 0.1 | 0.11952508081497167 | 0.11952508081497167 | да |
| dtcatgard_noS FlowTableSaturation:burst runs 0.1 | 10 | 10 | да |
| dtcatgard_noS FlowTableSaturation:keepalive TPR 0.1 | 0.1514024997227603 | 0.1514024997227603 | да |
| dtcatgard_noS FlowTableSaturation:keepalive runs 0.1 | 9 | 9 | да |
| dtcatgard_noS ControlPlaneFlood:unknown_dst TPR 0.1 | 0.11391199828957208 | 0.11391199828957208 | да |
| dtcatgard_noS ControlPlaneFlood:unknown_dst runs 0.1 | 10 | 10 | да |
| dtcatgard_noS ControlPlaneFlood:arp TPR 0.1 | 0.13726545348791322 | 0.13726545348791322 | да |
| dtcatgard_noS ControlPlaneFlood:arp runs 0.1 | 9 | 9 | да |
| dtcatgard_noS PolicyViolation:acl_bypass TPR 0.1 | 0.11685100073875616 | 0.11685100073875616 | да |
| dtcatgard_noS PolicyViolation:acl_bypass runs 0.1 | 4 | 4 | да |
| dtcatgard_noS PolicyViolation:rewrite_tunnel TPR 0.1 | 0.1233548023628755 | 0.1233548023628755 | да |
| dtcatgard_noS PolicyViolation:rewrite_tunnel runs 0.1 | 4 | 4 | да |
| dtcatgard_noS PolicyViolation:acl_tamper TPR 0.1 | 0.18169550010674654 | 0.18169550010674654 | да |
| dtcatgard_noS PolicyViolation:acl_tamper runs 0.1 | 3 | 3 | да |
| dtcatgard_noS PolicyViolation:mirror TPR 0.1 | 0.1271968194005299 | 0.1271968194005299 | да |
| dtcatgard_noS PolicyViolation:mirror runs 0.1 | 3 | 3 | да |
| dtcatgard_noS PolicyViolation:hijack TPR 0.1 | 0.11665501333633947 | 0.11665501333633947 | да |
| dtcatgard_noS PolicyViolation:hijack runs 0.1 | 3 | 3 | да |
| dtcatgard_noS PolicyViolation:blackhole TPR 0.1 | 0.12542627228920838 | 0.12542627228920838 | да |
| dtcatgard_noS PolicyViolation:blackhole runs 0.1 | 3 | 3 | да |
| dtcatgard_noS DDoS:slow_post TPR 0.1 | None | None | да |
| dtcatgard_noS DDoS:slow_post runs 0.1 | 0 | 0 | да |
| dtcatgard_noS DDoS:slow_read TPR 0.1 | None | None | да |
| dtcatgard_noS DDoS:slow_read runs 0.1 | 0 | 0 | да |
| dtcatgard_noS DDoS:reflection_np TPR 0.1 | None | None | да |
| dtcatgard_noS DDoS:reflection_np runs 0.1 | 0 | 0 | да |
| dtcatgard_noS DDoS:pulse_feint TPR 0.1 | None | None | да |
| dtcatgard_noS DDoS:pulse_feint runs 0.1 | 0 | 0 | да |
| dtcatgard_noS slow_http TPR 0.1 | 0.1576322189386069 | 0.1576322189386069 | да |
| dtcatgard_noS slow_http runs 0.1 | 5 | 5 | да |
| dtcatgard_noS http_flood TPR 0.1 | 0.16012414568573385 | 0.16012414568573385 | да |
| dtcatgard_noS http_flood runs 0.1 | 8 | 8 | да |
| dtcatgard_noS floods TPR 0.1 | 0.14224943552902902 | 0.14224943552902902 | да |
| dtcatgard_noS floods runs 0.1 | 7 | 7 | да |
| dtcatgard_noS reflection TPR 0.1 | 0.18397182614198357 | 0.18397182614198357 | да |
| dtcatgard_noS reflection runs 0.1 | 7 | 7 | да |
| dtcatgard_noS pulse TPR 0.1 | 0.12369241791932362 | 0.12369241791932362 | да |
| dtcatgard_noS pulse runs 0.1 | 5 | 5 | да |
| dtcatgard_noS tpr_at_fpr0.1 | 0.14123229608187737 | 0.14123229608187737 | да |
| dtcatgard_noS fpr_at_fpr0.1 | 0.15682270744368604 | 0.15682270744368604 | да |
| lowo_S DDoS:syn TPR 1 | 0.9990190226559054 | 0.9990190226559054 | да |
| lowo_S DDoS:syn runs 1 | 3 | 3 | да |
| lowo_S DDoS:syn_spoof TPR 1 | 1.0 | 1.0 | да |
| lowo_S DDoS:syn_spoof runs 1 | 3 | 3 | да |
| lowo_S DDoS:udp TPR 1 | 1.0 | 1.0 | да |
| lowo_S DDoS:udp runs 1 | 2 | 2 | да |
| lowo_S DDoS:udp_fixed TPR 1 | 0.9806250000000001 | 0.9806250000000001 | да |
| lowo_S DDoS:udp_fixed runs 1 | 2 | 2 | да |
| lowo_S DDoS:icmp TPR 1 | 1.0 | 1.0 | да |
| lowo_S DDoS:icmp runs 1 | 2 | 2 | да |
| lowo_S DDoS:http_flood TPR 1 | 1.0 | 1.0 | да |
| lowo_S DDoS:http_flood runs 1 | 8 | 8 | да |
| lowo_S DDoS:slow_http TPR 1 | 0.9975408652978746 | 0.9975408652978746 | да |
| lowo_S DDoS:slow_http runs 1 | 5 | 5 | да |
| lowo_S DDoS:pulse TPR 1 | 0.94076597555137 | 0.94076597555137 | да |
| lowo_S DDoS:pulse runs 1 | 5 | 5 | да |
| lowo_S DDoS:reflection TPR 1 | 0.9351682727691684 | 0.9351682727691684 | да |
| lowo_S DDoS:reflection runs 1 | 7 | 7 | да |
| lowo_S FlowTableSaturation:burst TPR 1 | 0.9911655958057516 | 0.9911655958057516 | да |
| lowo_S FlowTableSaturation:burst runs 1 | 10 | 10 | да |
| lowo_S FlowTableSaturation:keepalive TPR 1 | 0.9972917284813617 | 0.9972917284813617 | да |
| lowo_S FlowTableSaturation:keepalive runs 1 | 9 | 9 | да |
| lowo_S ControlPlaneFlood:unknown_dst TPR 1 | 0.9999313893653516 | 0.9999313893653516 | да |
| lowo_S ControlPlaneFlood:unknown_dst runs 1 | 10 | 10 | да |
| lowo_S ControlPlaneFlood:arp TPR 1 | 0.9999352121801102 | 0.9999352121801102 | да |
| lowo_S ControlPlaneFlood:arp runs 1 | 9 | 9 | да |
| lowo_S PolicyViolation:acl_bypass TPR 1 | 1.0 | 1.0 | да |
| lowo_S PolicyViolation:acl_bypass runs 1 | 4 | 4 | да |
| lowo_S PolicyViolation:rewrite_tunnel TPR 1 | 1.0 | 1.0 | да |
| lowo_S PolicyViolation:rewrite_tunnel runs 1 | 4 | 4 | да |
| lowo_S PolicyViolation:acl_tamper TPR 1 | 1.0 | 1.0 | да |
| lowo_S PolicyViolation:acl_tamper runs 1 | 3 | 3 | да |
| lowo_S PolicyViolation:mirror TPR 1 | 1.0 | 1.0 | да |
| lowo_S PolicyViolation:mirror runs 1 | 3 | 3 | да |
| lowo_S PolicyViolation:hijack TPR 1 | 1.0 | 1.0 | да |
| lowo_S PolicyViolation:hijack runs 1 | 3 | 3 | да |
| lowo_S PolicyViolation:blackhole TPR 1 | 1.0 | 1.0 | да |
| lowo_S PolicyViolation:blackhole runs 1 | 3 | 3 | да |
| lowo_S DDoS:slow_post TPR 1 | None | None | да |
| lowo_S DDoS:slow_post runs 1 | 0 | 0 | да |
| lowo_S DDoS:slow_read TPR 1 | None | None | да |
| lowo_S DDoS:slow_read runs 1 | 0 | 0 | да |
| lowo_S DDoS:reflection_np TPR 1 | None | None | да |
| lowo_S DDoS:reflection_np runs 1 | 0 | 0 | да |
| lowo_S DDoS:pulse_feint TPR 1 | None | None | да |
| lowo_S DDoS:pulse_feint runs 1 | 0 | 0 | да |
| lowo_S slow_http TPR 1 | 0.9975408652978746 | 0.9975408652978746 | да |
| lowo_S slow_http runs 1 | 5 | 5 | да |
| lowo_S http_flood TPR 1 | 1.0 | 1.0 | да |
| lowo_S http_flood runs 1 | 8 | 8 | да |
| lowo_S floods TPR 1 | 0.9964854475286482 | 0.9964854475286482 | да |
| lowo_S floods runs 1 | 7 | 7 | да |
| lowo_S reflection TPR 1 | 0.9351682727691684 | 0.9351682727691684 | да |
| lowo_S reflection runs 1 | 7 | 7 | да |
| lowo_S pulse TPR 1 | 0.94076597555137 | 0.94076597555137 | да |
| lowo_S pulse runs 1 | 5 | 5 | да |
| lowo_S tpr_at_fpr1 | 0.9882601054481548 | 0.9882601054481548 | да |
| lowo_S fpr_at_fpr1 | 0.9785333624926622 | 0.9785333624926622 | да |
| lowo_S DDoS:syn TPR 0.1 | 0.5394346746914791 | 0.5394346746914791 | да |
| lowo_S DDoS:syn runs 0.1 | 3 | 3 | да |
| lowo_S DDoS:syn_spoof TPR 0.1 | 0.5195862232892637 | 0.5195862232892637 | да |
| lowo_S DDoS:syn_spoof runs 0.1 | 3 | 3 | да |
| lowo_S DDoS:udp TPR 0.1 | 0.550890142964635 | 0.550890142964635 | да |
| lowo_S DDoS:udp runs 0.1 | 2 | 2 | да |
| lowo_S DDoS:udp_fixed TPR 0.1 | 0.5570614035087719 | 0.5570614035087719 | да |
| lowo_S DDoS:udp_fixed runs 0.1 | 2 | 2 | да |
| lowo_S DDoS:icmp TPR 0.1 | 0.5602704868763775 | 0.5602704868763775 | да |
| lowo_S DDoS:icmp runs 0.1 | 2 | 2 | да |
| lowo_S DDoS:http_flood TPR 0.1 | 0.5616178710202627 | 0.5616178710202627 | да |
| lowo_S DDoS:http_flood runs 0.1 | 8 | 8 | да |
| lowo_S DDoS:slow_http TPR 0.1 | 0.5354166548591754 | 0.5354166548591754 | да |
| lowo_S DDoS:slow_http runs 0.1 | 5 | 5 | да |
| lowo_S DDoS:pulse TPR 0.1 | 0.512344710016192 | 0.512344710016192 | да |
| lowo_S DDoS:pulse runs 0.1 | 5 | 5 | да |
| lowo_S DDoS:reflection TPR 0.1 | 0.5233993726914427 | 0.5233993726914427 | да |
| lowo_S DDoS:reflection runs 0.1 | 7 | 7 | да |
| lowo_S FlowTableSaturation:burst TPR 0.1 | 0.5965753715144468 | 0.5965753715144468 | да |
| lowo_S FlowTableSaturation:burst runs 0.1 | 10 | 10 | да |
| lowo_S FlowTableSaturation:keepalive TPR 0.1 | 0.5760206491778012 | 0.5760206491778012 | да |
| lowo_S FlowTableSaturation:keepalive runs 0.1 | 9 | 9 | да |
| lowo_S ControlPlaneFlood:unknown_dst TPR 0.1 | 0.4279497095888268 | 0.4279497095888268 | да |
| lowo_S ControlPlaneFlood:unknown_dst runs 0.1 | 10 | 10 | да |
| lowo_S ControlPlaneFlood:arp TPR 0.1 | 0.5216311993146506 | 0.5216311993146506 | да |
| lowo_S ControlPlaneFlood:arp runs 0.1 | 9 | 9 | да |
| lowo_S PolicyViolation:acl_bypass TPR 0.1 | 0.965919612461039 | 0.965919612461039 | да |
| lowo_S PolicyViolation:acl_bypass runs 0.1 | 4 | 4 | да |
| lowo_S PolicyViolation:rewrite_tunnel TPR 0.1 | 0.9402651181637027 | 0.9402651181637027 | да |
| lowo_S PolicyViolation:rewrite_tunnel runs 0.1 | 4 | 4 | да |
| lowo_S PolicyViolation:acl_tamper TPR 0.1 | 0.7958653035971255 | 0.7958653035971255 | да |
| lowo_S PolicyViolation:acl_tamper runs 0.1 | 3 | 3 | да |
| lowo_S PolicyViolation:mirror TPR 0.1 | 0.9277070926540636 | 0.9277070926540636 | да |
| lowo_S PolicyViolation:mirror runs 0.1 | 3 | 3 | да |
| lowo_S PolicyViolation:hijack TPR 0.1 | 0.9834306708486832 | 0.9834306708486832 | да |
| lowo_S PolicyViolation:hijack runs 0.1 | 3 | 3 | да |
| lowo_S PolicyViolation:blackhole TPR 0.1 | 0.7936147271371184 | 0.7936147271371184 | да |
| lowo_S PolicyViolation:blackhole runs 0.1 | 3 | 3 | да |
| lowo_S DDoS:slow_post TPR 0.1 | None | None | да |
| lowo_S DDoS:slow_post runs 0.1 | 0 | 0 | да |
| lowo_S DDoS:slow_read TPR 0.1 | None | None | да |
| lowo_S DDoS:slow_read runs 0.1 | 0 | 0 | да |
| lowo_S DDoS:reflection_np TPR 0.1 | None | None | да |
| lowo_S DDoS:reflection_np runs 0.1 | 0 | 0 | да |
| lowo_S DDoS:pulse_feint TPR 0.1 | None | None | да |
| lowo_S DDoS:pulse_feint runs 0.1 | 0 | 0 | да |
| lowo_S slow_http TPR 0.1 | 0.5354166548591754 | 0.5354166548591754 | да |
| lowo_S slow_http runs 0.1 | 5 | 5 | да |
| lowo_S http_flood TPR 0.1 | 0.5616178710202627 | 0.5616178710202627 | да |
| lowo_S http_flood runs 0.1 | 8 | 8 | да |
| lowo_S floods TPR 0.1 | 0.536855982102455 | 0.536855982102455 | да |
| lowo_S floods runs 0.1 | 7 | 7 | да |
| lowo_S reflection TPR 0.1 | 0.5233993726914427 | 0.5233993726914427 | да |
| lowo_S reflection runs 0.1 | 7 | 7 | да |
| lowo_S pulse TPR 0.1 | 0.512344710016192 | 0.512344710016192 | да |
| lowo_S pulse runs 0.1 | 5 | 5 | да |
| lowo_S tpr_at_fpr0.1 | 0.5920024811330509 | 0.5920024811330509 | да |
| lowo_S fpr_at_fpr0.1 | 0.5830868219017253 | 0.5830868219017253 | да |
| lowo_noS DDoS:syn TPR 1 | 0.9992145260772153 | 0.9992145260772153 | да |
| lowo_noS DDoS:syn runs 1 | 3 | 3 | да |
| lowo_noS DDoS:syn_spoof TPR 1 | 1.0 | 1.0 | да |
| lowo_noS DDoS:syn_spoof runs 1 | 3 | 3 | да |
| lowo_noS DDoS:udp TPR 1 | 1.0 | 1.0 | да |
| lowo_noS DDoS:udp runs 1 | 2 | 2 | да |
| lowo_noS DDoS:udp_fixed TPR 1 | 1.0 | 1.0 | да |
| lowo_noS DDoS:udp_fixed runs 1 | 2 | 2 | да |
| lowo_noS DDoS:icmp TPR 1 | 1.0 | 1.0 | да |
| lowo_noS DDoS:icmp runs 1 | 2 | 2 | да |
| lowo_noS DDoS:http_flood TPR 1 | 1.0 | 1.0 | да |
| lowo_noS DDoS:http_flood runs 1 | 8 | 8 | да |
| lowo_noS DDoS:slow_http TPR 1 | 1.0 | 1.0 | да |
| lowo_noS DDoS:slow_http runs 1 | 5 | 5 | да |
| lowo_noS DDoS:pulse TPR 1 | 1.0 | 1.0 | да |
| lowo_noS DDoS:pulse runs 1 | 5 | 5 | да |
| lowo_noS DDoS:reflection TPR 1 | 0.9936796805678794 | 0.9936796805678794 | да |
| lowo_noS DDoS:reflection runs 1 | 7 | 7 | да |
| lowo_noS FlowTableSaturation:burst TPR 1 | 1.0 | 1.0 | да |
| lowo_noS FlowTableSaturation:burst runs 1 | 10 | 10 | да |
| lowo_noS FlowTableSaturation:keepalive TPR 1 | 1.0 | 1.0 | да |
| lowo_noS FlowTableSaturation:keepalive runs 1 | 9 | 9 | да |
| lowo_noS ControlPlaneFlood:unknown_dst TPR 1 | 1.0 | 1.0 | да |
| lowo_noS ControlPlaneFlood:unknown_dst runs 1 | 10 | 10 | да |
| lowo_noS ControlPlaneFlood:arp TPR 1 | 1.0 | 1.0 | да |
| lowo_noS ControlPlaneFlood:arp runs 1 | 9 | 9 | да |
| lowo_noS PolicyViolation:acl_bypass TPR 1 | 1.0 | 1.0 | да |
| lowo_noS PolicyViolation:acl_bypass runs 1 | 4 | 4 | да |
| lowo_noS PolicyViolation:rewrite_tunnel TPR 1 | 1.0 | 1.0 | да |
| lowo_noS PolicyViolation:rewrite_tunnel runs 1 | 4 | 4 | да |
| lowo_noS PolicyViolation:acl_tamper TPR 1 | 1.0 | 1.0 | да |
| lowo_noS PolicyViolation:acl_tamper runs 1 | 3 | 3 | да |
| lowo_noS PolicyViolation:mirror TPR 1 | 1.0 | 1.0 | да |
| lowo_noS PolicyViolation:mirror runs 1 | 3 | 3 | да |
| lowo_noS PolicyViolation:hijack TPR 1 | 1.0 | 1.0 | да |
| lowo_noS PolicyViolation:hijack runs 1 | 3 | 3 | да |
| lowo_noS PolicyViolation:blackhole TPR 1 | 1.0 | 1.0 | да |
| lowo_noS PolicyViolation:blackhole runs 1 | 3 | 3 | да |
| lowo_noS DDoS:slow_post TPR 1 | None | None | да |
| lowo_noS DDoS:slow_post runs 1 | 0 | 0 | да |
| lowo_noS DDoS:slow_read TPR 1 | None | None | да |
| lowo_noS DDoS:slow_read runs 1 | 0 | 0 | да |
| lowo_noS DDoS:reflection_np TPR 1 | None | None | да |
| lowo_noS DDoS:reflection_np runs 1 | 0 | 0 | да |
| lowo_noS DDoS:pulse_feint TPR 1 | None | None | да |
| lowo_noS DDoS:pulse_feint runs 1 | 0 | 0 | да |
| lowo_noS slow_http TPR 1 | 1.0 | 1.0 | да |
| lowo_noS slow_http runs 1 | 5 | 5 | да |
| lowo_noS http_flood TPR 1 | 1.0 | 1.0 | да |
| lowo_noS http_flood runs 1 | 8 | 8 | да |
| lowo_noS floods TPR 1 | 0.9997900139299889 | 0.9997900139299889 | да |
| lowo_noS floods runs 1 | 7 | 7 | да |
| lowo_noS reflection TPR 1 | 0.9936796805678794 | 0.9936796805678794 | да |
| lowo_noS reflection runs 1 | 7 | 7 | да |
| lowo_noS pulse TPR 1 | 1.0 | 1.0 | да |
| lowo_noS pulse runs 1 | 5 | 5 | да |
| lowo_noS tpr_at_fpr1 | 0.9994293393983252 | 0.9994293393983252 | да |
| lowo_noS fpr_at_fpr1 | 0.9964341210188884 | 0.9964341210188884 | да |
| lowo_noS DDoS:syn TPR 0.1 | 0.6989433400611446 | 0.6989433400611446 | да |
| lowo_noS DDoS:syn runs 0.1 | 3 | 3 | да |
| lowo_noS DDoS:syn_spoof TPR 0.1 | 0.698520760564542 | 0.698520760564542 | да |
| lowo_noS DDoS:syn_spoof runs 0.1 | 3 | 3 | да |
| lowo_noS DDoS:udp TPR 0.1 | 0.673663280662152 | 0.673663280662152 | да |
| lowo_noS DDoS:udp runs 0.1 | 2 | 2 | да |
| lowo_noS DDoS:udp_fixed TPR 0.1 | 0.773157894736842 | 0.773157894736842 | да |
| lowo_noS DDoS:udp_fixed runs 0.1 | 2 | 2 | да |
| lowo_noS DDoS:icmp TPR 0.1 | 0.7795131236225206 | 0.7795131236225206 | да |
| lowo_noS DDoS:icmp runs 0.1 | 2 | 2 | да |
| lowo_noS DDoS:http_flood TPR 0.1 | 0.7841280530898825 | 0.7841280530898825 | да |
| lowo_noS DDoS:http_flood runs 0.1 | 8 | 8 | да |
| lowo_noS DDoS:slow_http TPR 0.1 | 0.7996109118212974 | 0.7996109118212974 | да |
| lowo_noS DDoS:slow_http runs 0.1 | 5 | 5 | да |
| lowo_noS DDoS:pulse TPR 0.1 | 0.7969531205073114 | 0.7969531205073114 | да |
| lowo_noS DDoS:pulse runs 0.1 | 5 | 5 | да |
| lowo_noS DDoS:reflection TPR 0.1 | 0.796769718605339 | 0.796769718605339 | да |
| lowo_noS DDoS:reflection runs 0.1 | 7 | 7 | да |
| lowo_noS FlowTableSaturation:burst TPR 0.1 | 0.7855644424942816 | 0.7855644424942816 | да |
| lowo_noS FlowTableSaturation:burst runs 0.1 | 10 | 10 | да |
| lowo_noS FlowTableSaturation:keepalive TPR 0.1 | 0.7907602194395014 | 0.7907602194395014 | да |
| lowo_noS FlowTableSaturation:keepalive runs 0.1 | 9 | 9 | да |
| lowo_noS ControlPlaneFlood:unknown_dst TPR 0.1 | 0.697094888707133 | 0.697094888707133 | да |
| lowo_noS ControlPlaneFlood:unknown_dst runs 0.1 | 10 | 10 | да |
| lowo_noS ControlPlaneFlood:arp TPR 0.1 | 0.7881054414335373 | 0.7881054414335373 | да |
| lowo_noS ControlPlaneFlood:arp runs 0.1 | 9 | 9 | да |
| lowo_noS PolicyViolation:acl_bypass TPR 0.1 | 0.9807840148145301 | 0.9807840148145301 | да |
| lowo_noS PolicyViolation:acl_bypass runs 0.1 | 4 | 4 | да |
| lowo_noS PolicyViolation:rewrite_tunnel TPR 0.1 | 0.9937795528674892 | 0.9937795528674892 | да |
| lowo_noS PolicyViolation:rewrite_tunnel runs 0.1 | 4 | 4 | да |
| lowo_noS PolicyViolation:acl_tamper TPR 0.1 | 0.9712554965554573 | 0.9712554965554573 | да |
| lowo_noS PolicyViolation:acl_tamper runs 0.1 | 3 | 3 | да |
| lowo_noS PolicyViolation:mirror TPR 0.1 | 0.9931312202701004 | 0.9931312202701004 | да |
| lowo_noS PolicyViolation:mirror runs 0.1 | 3 | 3 | да |
| lowo_noS PolicyViolation:hijack TPR 0.1 | 0.9935080210530612 | 0.9935080210530612 | да |
| lowo_noS PolicyViolation:hijack runs 0.1 | 3 | 3 | да |
| lowo_noS PolicyViolation:blackhole TPR 0.1 | 0.9787065795845796 | 0.9787065795845796 | да |
| lowo_noS PolicyViolation:blackhole runs 0.1 | 3 | 3 | да |
| lowo_noS DDoS:slow_post TPR 0.1 | None | None | да |
| lowo_noS DDoS:slow_post runs 0.1 | 0 | 0 | да |
| lowo_noS DDoS:slow_read TPR 0.1 | None | None | да |
| lowo_noS DDoS:slow_read runs 0.1 | 0 | 0 | да |
| lowo_noS DDoS:reflection_np TPR 0.1 | None | None | да |
| lowo_noS DDoS:reflection_np runs 0.1 | 0 | 0 | да |
| lowo_noS DDoS:pulse_feint TPR 0.1 | None | None | да |
| lowo_noS DDoS:pulse_feint runs 0.1 | 0 | 0 | да |
| lowo_noS slow_http TPR 0.1 | 0.7996109118212974 | 0.7996109118212974 | да |
| lowo_noS slow_http runs 0.1 | 5 | 5 | да |
| lowo_noS http_flood TPR 0.1 | 0.7841280530898825 | 0.7841280530898825 | да |
| lowo_noS http_flood runs 0.1 | 8 | 8 | да |
| lowo_noS floods TPR 0.1 | 0.7161337823310779 | 0.7161337823310779 | да |
| lowo_noS floods runs 0.1 | 7 | 7 | да |
| lowo_noS reflection TPR 0.1 | 0.796769718605339 | 0.796769718605339 | да |
| lowo_noS reflection runs 0.1 | 7 | 7 | да |
| lowo_noS pulse TPR 0.1 | 0.7969531205073114 | 0.7969531205073114 | да |
| lowo_noS pulse runs 0.1 | 5 | 5 | да |
| lowo_noS tpr_at_fpr0.1 | 0.8052889486198698 | 0.8052889486198698 | да |
| lowo_noS fpr_at_fpr0.1 | 0.795667537609779 | 0.795667537609779 | да |
| article DDoS:syn TPR 1 | 0.9084653234884067 | 0.9084653234884067 | да |
| article DDoS:syn runs 1 | 3 | 3 | да |
| article DDoS:syn_spoof TPR 1 | 0.9495421464856263 | 0.9495421464856263 | да |
| article DDoS:syn_spoof runs 1 | 3 | 3 | да |
| article DDoS:udp TPR 1 | 0.9157334462001504 | 0.9157334462001504 | да |
| article DDoS:udp runs 1 | 2 | 2 | да |
| article DDoS:udp_fixed TPR 1 | 0.9013651315789474 | 0.9013651315789474 | да |
| article DDoS:udp_fixed runs 1 | 2 | 2 | да |
| article DDoS:icmp TPR 1 | 0.9059807653776797 | 0.9059807653776797 | да |
| article DDoS:icmp runs 1 | 2 | 2 | да |
| article DDoS:http_flood TPR 1 | 0.8503853510053357 | 0.8503853510053357 | да |
| article DDoS:http_flood runs 1 | 8 | 8 | да |
| article DDoS:slow_http TPR 1 | 0.8149994032226517 | 0.8149994032226517 | да |
| article DDoS:slow_http runs 1 | 5 | 5 | да |
| article DDoS:pulse TPR 1 | 0.8552773538228499 | 0.8552773538228499 | да |
| article DDoS:pulse runs 1 | 5 | 5 | да |
| article DDoS:reflection TPR 1 | 0.8421103395857839 | 0.8421103395857839 | да |
| article DDoS:reflection runs 1 | 7 | 7 | да |
| article FlowTableSaturation:burst TPR 1 | 0.836352889924062 | 0.836352889924062 | да |
| article FlowTableSaturation:burst runs 1 | 10 | 10 | да |
| article FlowTableSaturation:keepalive TPR 1 | 0.832766234681838 | 0.832766234681838 | да |
| article FlowTableSaturation:keepalive runs 1 | 9 | 9 | да |
| article ControlPlaneFlood:unknown_dst TPR 1 | 0.8569906422357362 | 0.8569906422357362 | да |
| article ControlPlaneFlood:unknown_dst runs 1 | 10 | 10 | да |
| article ControlPlaneFlood:arp TPR 1 | 0.8264175196266337 | 0.8264175196266337 | да |
| article ControlPlaneFlood:arp runs 1 | 9 | 9 | да |
| article PolicyViolation:acl_bypass TPR 1 | 0.9082490778490646 | 0.9082490778490646 | да |
| article PolicyViolation:acl_bypass runs 1 | 4 | 4 | да |
| article PolicyViolation:rewrite_tunnel TPR 1 | 0.9113790081875187 | 0.9113790081875187 | да |
| article PolicyViolation:rewrite_tunnel runs 1 | 4 | 4 | да |
| article PolicyViolation:acl_tamper TPR 1 | 0.8997411003236245 | 0.8997411003236245 | да |
| article PolicyViolation:acl_tamper runs 1 | 3 | 3 | да |
| article PolicyViolation:mirror TPR 1 | 0.9305091258384236 | 0.9305091258384236 | да |
| article PolicyViolation:mirror runs 1 | 3 | 3 | да |
| article PolicyViolation:hijack TPR 1 | 0.900865612672315 | 0.900865612672315 | да |
| article PolicyViolation:hijack runs 1 | 3 | 3 | да |
| article PolicyViolation:blackhole TPR 1 | 0.8991837031142436 | 0.8991837031142436 | да |
| article PolicyViolation:blackhole runs 1 | 3 | 3 | да |
| article DDoS:slow_post TPR 1 | None | None | да |
| article DDoS:slow_post runs 1 | 0 | 0 | да |
| article DDoS:slow_read TPR 1 | None | None | да |
| article DDoS:slow_read runs 1 | 0 | 0 | да |
| article DDoS:reflection_np TPR 1 | None | None | да |
| article DDoS:reflection_np runs 1 | 0 | 0 | да |
| article DDoS:pulse_feint TPR 1 | None | None | да |
| article DDoS:pulse_feint runs 1 | 0 | 0 | да |
| article slow_http TPR 1 | 0.8149994032226517 | 0.8149994032226517 | да |
| article slow_http runs 1 | 5 | 5 | да |
| article http_flood TPR 1 | 0.8503853510053357 | 0.8503853510053357 | да |
| article http_flood runs 1 | 8 | 8 | да |
| article floods TPR 1 | 0.914964901016875 | 0.914964901016875 | да |
| article floods runs 1 | 7 | 7 | да |
| article reflection TPR 1 | 0.8421103395857839 | 0.8421103395857839 | да |
| article reflection runs 1 | 7 | 7 | да |
| article pulse TPR 1 | 0.8552773538228499 | 0.8552773538228499 | да |
| article pulse runs 1 | 5 | 5 | да |
| article tpr_at_fpr1 | 0.8586250387677039 | 0.8586250387677039 | да |
| article fpr_at_fpr1 | 0.8233796429516914 | 0.8233796429516914 | да |
| article DDoS:syn TPR 0.1 | 0.1396455412736271 | 0.1396455412736271 | да |
| article DDoS:syn runs 0.1 | 3 | 3 | да |
| article DDoS:syn_spoof TPR 0.1 | 0.18866974330843875 | 0.18866974330843875 | да |
| article DDoS:syn_spoof runs 0.1 | 3 | 3 | да |
| article DDoS:udp TPR 0.1 | 0.16571576373212943 | 0.16571576373212943 | да |
| article DDoS:udp runs 0.1 | 2 | 2 | да |
| article DDoS:udp_fixed TPR 0.1 | 0.1648766447368421 | 0.1648766447368421 | да |
| article DDoS:udp_fixed runs 0.1 | 2 | 2 | да |
| article DDoS:icmp TPR 0.1 | 0.1886565818473252 | 0.1886565818473252 | да |
| article DDoS:icmp runs 0.1 | 2 | 2 | да |
| article DDoS:http_flood TPR 0.1 | 0.18172306303543484 | 0.18172306303543484 | да |
| article DDoS:http_flood runs 0.1 | 8 | 8 | да |
| article DDoS:slow_http TPR 0.1 | 0.21285448890641603 | 0.21285448890641603 | да |
| article DDoS:slow_http runs 0.1 | 5 | 5 | да |
| article DDoS:pulse TPR 0.1 | 0.1790655665297101 | 0.1790655665297101 | да |
| article DDoS:pulse runs 0.1 | 5 | 5 | да |
| article DDoS:reflection TPR 0.1 | 0.14225195174126273 | 0.14225195174126273 | да |
| article DDoS:reflection runs 0.1 | 7 | 7 | да |
| article FlowTableSaturation:burst TPR 0.1 | 0.18369985701230354 | 0.18369985701230354 | да |
| article FlowTableSaturation:burst runs 0.1 | 10 | 10 | да |
| article FlowTableSaturation:keepalive TPR 0.1 | 0.18277563711314906 | 0.18277563711314906 | да |
| article FlowTableSaturation:keepalive runs 0.1 | 9 | 9 | да |
| article ControlPlaneFlood:unknown_dst TPR 0.1 | 0.18221403822003046 | 0.18221403822003046 | да |
| article ControlPlaneFlood:unknown_dst runs 0.1 | 10 | 10 | да |
| article ControlPlaneFlood:arp TPR 0.1 | 0.21832580177815103 | 0.21832580177815103 | да |
| article ControlPlaneFlood:arp runs 0.1 | 9 | 9 | да |
| article PolicyViolation:acl_bypass TPR 0.1 | 0.44330298237475174 | 0.44330298237475174 | да |
| article PolicyViolation:acl_bypass runs 0.1 | 4 | 4 | да |
| article PolicyViolation:rewrite_tunnel TPR 0.1 | 0.40395855288581545 | 0.40395855288581545 | да |
| article PolicyViolation:rewrite_tunnel runs 0.1 | 4 | 4 | да |
| article PolicyViolation:acl_tamper TPR 0.1 | 0.26401522738990235 | 0.26401522738990235 | да |
| article PolicyViolation:acl_tamper runs 0.1 | 3 | 3 | да |
| article PolicyViolation:mirror TPR 0.1 | 0.417163894859507 | 0.417163894859507 | да |
| article PolicyViolation:mirror runs 0.1 | 3 | 3 | да |
| article PolicyViolation:hijack TPR 0.1 | 0.44842005938116775 | 0.44842005938116775 | да |
| article PolicyViolation:hijack runs 0.1 | 3 | 3 | да |
| article PolicyViolation:blackhole TPR 0.1 | 0.29927483925503034 | 0.29927483925503034 | да |
| article PolicyViolation:blackhole runs 0.1 | 3 | 3 | да |
| article DDoS:slow_post TPR 0.1 | None | None | да |
| article DDoS:slow_post runs 0.1 | 0 | 0 | да |
| article DDoS:slow_read TPR 0.1 | None | None | да |
| article DDoS:slow_read runs 0.1 | 0 | 0 | да |
| article DDoS:reflection_np TPR 0.1 | None | None | да |
| article DDoS:reflection_np runs 0.1 | 0 | 0 | да |
| article DDoS:pulse_feint TPR 0.1 | None | None | да |
| article DDoS:pulse_feint runs 0.1 | 0 | 0 | да |
| article slow_http TPR 0.1 | 0.21285448890641603 | 0.21285448890641603 | да |
| article slow_http runs 0.1 | 5 | 5 | да |
| article http_flood TPR 0.1 | 0.18172306303543484 | 0.18172306303543484 | да |
| article http_flood runs 0.1 | 8 | 8 | да |
| article floods TPR 0.1 | 0.16846505634795758 | 0.16846505634795758 | да |
| article floods runs 0.1 | 7 | 7 | да |
| article reflection TPR 0.1 | 0.14225195174126273 | 0.14225195174126273 | да |
| article reflection runs 0.1 | 7 | 7 | да |
| article pulse TPR 0.1 | 0.1790655665297101 | 0.1790655665297101 | да |
| article pulse runs 0.1 | 5 | 5 | да |
| article tpr_at_fpr0.1 | 0.21730797063992555 | 0.21730797063992555 | да |
| article fpr_at_fpr0.1 | 0.23065527918139023 | 0.23065527918139023 | да |
| rule_s DDoS:syn TPR 1 | 0.0 | 0.0 | да |
| rule_s DDoS:syn runs 1 | 3 | 3 | да |
| rule_s DDoS:syn_spoof TPR 1 | 0.0 | 0.0 | да |
| rule_s DDoS:syn_spoof runs 1 | 3 | 3 | да |
| rule_s DDoS:udp TPR 1 | 0.0 | 0.0 | да |
| rule_s DDoS:udp runs 1 | 2 | 2 | да |
| rule_s DDoS:udp_fixed TPR 1 | 0.0 | 0.0 | да |
| rule_s DDoS:udp_fixed runs 1 | 2 | 2 | да |
| rule_s DDoS:icmp TPR 1 | 0.0 | 0.0 | да |
| rule_s DDoS:icmp runs 1 | 2 | 2 | да |
| rule_s DDoS:http_flood TPR 1 | 0.0 | 0.0 | да |
| rule_s DDoS:http_flood runs 1 | 8 | 8 | да |
| rule_s DDoS:slow_http TPR 1 | 0.9849716796248892 | 0.9849716796248892 | да |
| rule_s DDoS:slow_http runs 1 | 5 | 5 | да |
| rule_s DDoS:pulse TPR 1 | 0.0 | 0.0 | да |
| rule_s DDoS:pulse runs 1 | 5 | 5 | да |
| rule_s DDoS:reflection TPR 1 | 0.0 | 0.0 | да |
| rule_s DDoS:reflection runs 1 | 7 | 7 | да |
| rule_s FlowTableSaturation:burst TPR 1 | 0.0 | 0.0 | да |
| rule_s FlowTableSaturation:burst runs 1 | 10 | 10 | да |
| rule_s FlowTableSaturation:keepalive TPR 1 | 0.0 | 0.0 | да |
| rule_s FlowTableSaturation:keepalive runs 1 | 9 | 9 | да |
| rule_s ControlPlaneFlood:unknown_dst TPR 1 | 0.0 | 0.0 | да |
| rule_s ControlPlaneFlood:unknown_dst runs 1 | 10 | 10 | да |
| rule_s ControlPlaneFlood:arp TPR 1 | 0.0 | 0.0 | да |
| rule_s ControlPlaneFlood:arp runs 1 | 9 | 9 | да |
| rule_s PolicyViolation:acl_bypass TPR 1 | 0.0 | 0.0 | да |
| rule_s PolicyViolation:acl_bypass runs 1 | 4 | 4 | да |
| rule_s PolicyViolation:rewrite_tunnel TPR 1 | 0.0 | 0.0 | да |
| rule_s PolicyViolation:rewrite_tunnel runs 1 | 4 | 4 | да |
| rule_s PolicyViolation:acl_tamper TPR 1 | 0.0 | 0.0 | да |
| rule_s PolicyViolation:acl_tamper runs 1 | 3 | 3 | да |
| rule_s PolicyViolation:mirror TPR 1 | 0.0 | 0.0 | да |
| rule_s PolicyViolation:mirror runs 1 | 3 | 3 | да |
| rule_s PolicyViolation:hijack TPR 1 | 0.0 | 0.0 | да |
| rule_s PolicyViolation:hijack runs 1 | 3 | 3 | да |
| rule_s PolicyViolation:blackhole TPR 1 | 0.0 | 0.0 | да |
| rule_s PolicyViolation:blackhole runs 1 | 3 | 3 | да |
| rule_s DDoS:slow_post TPR 1 | None | None | да |
| rule_s DDoS:slow_post runs 1 | 0 | 0 | да |
| rule_s DDoS:slow_read TPR 1 | None | None | да |
| rule_s DDoS:slow_read runs 1 | 0 | 0 | да |
| rule_s DDoS:reflection_np TPR 1 | None | None | да |
| rule_s DDoS:reflection_np runs 1 | 0 | 0 | да |
| rule_s DDoS:pulse_feint TPR 1 | None | None | да |
| rule_s DDoS:pulse_feint runs 1 | 0 | 0 | да |
| rule_s slow_http TPR 1 | 0.9849716796248892 | 0.9849716796248892 | да |
| rule_s slow_http runs 1 | 5 | 5 | да |
| rule_s http_flood TPR 1 | 0.0 | 0.0 | да |
| rule_s http_flood runs 1 | 8 | 8 | да |
| rule_s floods TPR 1 | 0.0 | 0.0 | да |
| rule_s floods runs 1 | 7 | 7 | да |
| rule_s reflection TPR 1 | 0.0 | 0.0 | да |
| rule_s reflection runs 1 | 7 | 7 | да |
| rule_s pulse TPR 1 | 0.0 | 0.0 | да |
| rule_s pulse runs 1 | 5 | 5 | да |
| rule_s tpr_at_fpr1 | 0.13699989661945622 | 0.13699989661945622 | да |
| rule_s fpr_at_fpr1 | 5.755130699018175e-05 | 5.755130699018175e-05 | да |
| rule_s DDoS:syn TPR 0.1 | 0.0 | 0.0 | да |
| rule_s DDoS:syn runs 0.1 | 3 | 3 | да |
| rule_s DDoS:syn_spoof TPR 0.1 | 0.0 | 0.0 | да |
| rule_s DDoS:syn_spoof runs 0.1 | 3 | 3 | да |
| rule_s DDoS:udp TPR 0.1 | 0.0 | 0.0 | да |
| rule_s DDoS:udp runs 0.1 | 2 | 2 | да |
| rule_s DDoS:udp_fixed TPR 0.1 | 0.0 | 0.0 | да |
| rule_s DDoS:udp_fixed runs 0.1 | 2 | 2 | да |
| rule_s DDoS:icmp TPR 0.1 | 0.0 | 0.0 | да |
| rule_s DDoS:icmp runs 0.1 | 2 | 2 | да |
| rule_s DDoS:http_flood TPR 0.1 | 0.0 | 0.0 | да |
| rule_s DDoS:http_flood runs 0.1 | 8 | 8 | да |
| rule_s DDoS:slow_http TPR 0.1 | 0.9849716796248892 | 0.9849716796248892 | да |
| rule_s DDoS:slow_http runs 0.1 | 5 | 5 | да |
| rule_s DDoS:pulse TPR 0.1 | 0.0 | 0.0 | да |
| rule_s DDoS:pulse runs 0.1 | 5 | 5 | да |
| rule_s DDoS:reflection TPR 0.1 | 0.0 | 0.0 | да |
| rule_s DDoS:reflection runs 0.1 | 7 | 7 | да |
| rule_s FlowTableSaturation:burst TPR 0.1 | 0.0 | 0.0 | да |
| rule_s FlowTableSaturation:burst runs 0.1 | 10 | 10 | да |
| rule_s FlowTableSaturation:keepalive TPR 0.1 | 0.0 | 0.0 | да |
| rule_s FlowTableSaturation:keepalive runs 0.1 | 9 | 9 | да |
| rule_s ControlPlaneFlood:unknown_dst TPR 0.1 | 0.0 | 0.0 | да |
| rule_s ControlPlaneFlood:unknown_dst runs 0.1 | 10 | 10 | да |
| rule_s ControlPlaneFlood:arp TPR 0.1 | 0.0 | 0.0 | да |
| rule_s ControlPlaneFlood:arp runs 0.1 | 9 | 9 | да |
| rule_s PolicyViolation:acl_bypass TPR 0.1 | 0.0 | 0.0 | да |
| rule_s PolicyViolation:acl_bypass runs 0.1 | 4 | 4 | да |
| rule_s PolicyViolation:rewrite_tunnel TPR 0.1 | 0.0 | 0.0 | да |
| rule_s PolicyViolation:rewrite_tunnel runs 0.1 | 4 | 4 | да |
| rule_s PolicyViolation:acl_tamper TPR 0.1 | 0.0 | 0.0 | да |
| rule_s PolicyViolation:acl_tamper runs 0.1 | 3 | 3 | да |
| rule_s PolicyViolation:mirror TPR 0.1 | 0.0 | 0.0 | да |
| rule_s PolicyViolation:mirror runs 0.1 | 3 | 3 | да |
| rule_s PolicyViolation:hijack TPR 0.1 | 0.0 | 0.0 | да |
| rule_s PolicyViolation:hijack runs 0.1 | 3 | 3 | да |
| rule_s PolicyViolation:blackhole TPR 0.1 | 0.0 | 0.0 | да |
| rule_s PolicyViolation:blackhole runs 0.1 | 3 | 3 | да |
| rule_s DDoS:slow_post TPR 0.1 | None | None | да |
| rule_s DDoS:slow_post runs 0.1 | 0 | 0 | да |
| rule_s DDoS:slow_read TPR 0.1 | None | None | да |
| rule_s DDoS:slow_read runs 0.1 | 0 | 0 | да |
| rule_s DDoS:reflection_np TPR 0.1 | None | None | да |
| rule_s DDoS:reflection_np runs 0.1 | 0 | 0 | да |
| rule_s DDoS:pulse_feint TPR 0.1 | None | None | да |
| rule_s DDoS:pulse_feint runs 0.1 | 0 | 0 | да |
| rule_s slow_http TPR 0.1 | 0.9849716796248892 | 0.9849716796248892 | да |
| rule_s slow_http runs 0.1 | 5 | 5 | да |
| rule_s http_flood TPR 0.1 | 0.0 | 0.0 | да |
| rule_s http_flood runs 0.1 | 8 | 8 | да |
| rule_s floods TPR 0.1 | 0.0 | 0.0 | да |
| rule_s floods runs 0.1 | 7 | 7 | да |
| rule_s reflection TPR 0.1 | 0.0 | 0.0 | да |
| rule_s reflection runs 0.1 | 7 | 7 | да |
| rule_s pulse TPR 0.1 | 0.0 | 0.0 | да |
| rule_s pulse runs 0.1 | 5 | 5 | да |
| rule_s tpr_at_fpr0.1 | 0.13699989661945622 | 0.13699989661945622 | да |
| rule_s fpr_at_fpr0.1 | 5.755130699018175e-05 | 5.755130699018175e-05 | да |
| rule_refl DDoS:syn TPR 1 | 0.06676374432892505 | 0.06676374432892505 | да |
| rule_refl DDoS:syn runs 1 | 3 | 3 | да |
| rule_refl DDoS:syn_spoof TPR 1 | 0.17106397971996923 | 0.17106397971996923 | да |
| rule_refl DDoS:syn_spoof runs 1 | 3 | 3 | да |
| rule_refl DDoS:udp TPR 1 | 0.9991666666666666 | 0.9991666666666666 | да |
| rule_refl DDoS:udp runs 1 | 2 | 2 | да |
| rule_refl DDoS:udp_fixed TPR 1 | 0.9966831140350877 | 0.9966831140350877 | да |
| rule_refl DDoS:udp_fixed runs 1 | 2 | 2 | да |
| rule_refl DDoS:icmp TPR 1 | 0.0 | 0.0 | да |
| rule_refl DDoS:icmp runs 1 | 2 | 2 | да |
| rule_refl DDoS:http_flood TPR 1 | 0.0 | 0.0 | да |
| rule_refl DDoS:http_flood runs 1 | 8 | 8 | да |
| rule_refl DDoS:slow_http TPR 1 | 0.0 | 0.0 | да |
| rule_refl DDoS:slow_http runs 1 | 5 | 5 | да |
| rule_refl DDoS:pulse TPR 1 | 0.17855837287415818 | 0.17855837287415818 | да |
| rule_refl DDoS:pulse runs 1 | 5 | 5 | да |
| rule_refl DDoS:reflection TPR 1 | 0.997376275080305 | 0.997376275080305 | да |
| rule_refl DDoS:reflection runs 1 | 7 | 7 | да |
| rule_refl FlowTableSaturation:burst TPR 1 | 0.001638216413006765 | 0.001638216413006765 | да |
| rule_refl FlowTableSaturation:burst runs 1 | 10 | 10 | да |
| rule_refl FlowTableSaturation:keepalive TPR 1 | 0.9982628642945269 | 0.9982628642945269 | да |
| rule_refl FlowTableSaturation:keepalive runs 1 | 9 | 9 | да |
| rule_refl ControlPlaneFlood:unknown_dst TPR 1 | 0.016030533426724912 | 0.016030533426724912 | да |
| rule_refl ControlPlaneFlood:unknown_dst runs 1 | 10 | 10 | да |
| rule_refl ControlPlaneFlood:arp TPR 1 | 0.0 | 0.0 | да |
| rule_refl ControlPlaneFlood:arp runs 1 | 9 | 9 | да |
| rule_refl PolicyViolation:acl_bypass TPR 1 | 0.0 | 0.0 | да |
| rule_refl PolicyViolation:acl_bypass runs 1 | 4 | 4 | да |
| rule_refl PolicyViolation:rewrite_tunnel TPR 1 | 0.0 | 0.0 | да |
| rule_refl PolicyViolation:rewrite_tunnel runs 1 | 4 | 4 | да |
| rule_refl PolicyViolation:acl_tamper TPR 1 | 0.0 | 0.0 | да |
| rule_refl PolicyViolation:acl_tamper runs 1 | 3 | 3 | да |
| rule_refl PolicyViolation:mirror TPR 1 | 0.0 | 0.0 | да |
| rule_refl PolicyViolation:mirror runs 1 | 3 | 3 | да |
| rule_refl PolicyViolation:hijack TPR 1 | 0.0 | 0.0 | да |
| rule_refl PolicyViolation:hijack runs 1 | 3 | 3 | да |
| rule_refl PolicyViolation:blackhole TPR 1 | 0.0 | 0.0 | да |
| rule_refl PolicyViolation:blackhole runs 1 | 3 | 3 | да |
| rule_refl DDoS:slow_post TPR 1 | None | None | да |
| rule_refl DDoS:slow_post runs 1 | 0 | 0 | да |
| rule_refl DDoS:slow_read TPR 1 | None | None | да |
| rule_refl DDoS:slow_read runs 1 | 0 | 0 | да |
| rule_refl DDoS:reflection_np TPR 1 | None | None | да |
| rule_refl DDoS:reflection_np runs 1 | 0 | 0 | да |
| rule_refl DDoS:pulse_feint TPR 1 | None | None | да |
| rule_refl DDoS:pulse_feint runs 1 | 0 | 0 | да |
| rule_refl slow_http TPR 1 | 0.0 | 0.0 | да |
| rule_refl slow_http runs 1 | 5 | 5 | да |
| rule_refl http_flood TPR 1 | 0.0 | 0.0 | да |
| rule_refl http_flood runs 1 | 8 | 8 | да |
| rule_refl floods TPR 1 | 0.355654435879506 | 0.355654435879506 | да |
| rule_refl floods runs 1 | 7 | 7 | да |
| rule_refl reflection TPR 1 | 0.997376275080305 | 0.997376275080305 | да |
| rule_refl reflection runs 1 | 7 | 7 | да |
| rule_refl pulse TPR 1 | 0.17855837287415818 | 0.17855837287415818 | да |
| rule_refl pulse runs 1 | 5 | 5 | да |
| rule_refl tpr_at_fpr1 | 0.2116613253385713 | 0.2116613253385713 | да |
| rule_refl fpr_at_fpr1 | 0.0007711875136684354 | 0.0007711875136684354 | да |
| rule_refl DDoS:syn TPR 0.1 | 0.06676374432892505 | 0.06676374432892505 | да |
| rule_refl DDoS:syn runs 0.1 | 3 | 3 | да |
| rule_refl DDoS:syn_spoof TPR 0.1 | 0.17106397971996923 | 0.17106397971996923 | да |
| rule_refl DDoS:syn_spoof runs 0.1 | 3 | 3 | да |
| rule_refl DDoS:udp TPR 0.1 | 0.9991666666666666 | 0.9991666666666666 | да |
| rule_refl DDoS:udp runs 0.1 | 2 | 2 | да |
| rule_refl DDoS:udp_fixed TPR 0.1 | 0.9966831140350877 | 0.9966831140350877 | да |
| rule_refl DDoS:udp_fixed runs 0.1 | 2 | 2 | да |
| rule_refl DDoS:icmp TPR 0.1 | 0.0 | 0.0 | да |
| rule_refl DDoS:icmp runs 0.1 | 2 | 2 | да |
| rule_refl DDoS:http_flood TPR 0.1 | 0.0 | 0.0 | да |
| rule_refl DDoS:http_flood runs 0.1 | 8 | 8 | да |
| rule_refl DDoS:slow_http TPR 0.1 | 0.0 | 0.0 | да |
| rule_refl DDoS:slow_http runs 0.1 | 5 | 5 | да |
| rule_refl DDoS:pulse TPR 0.1 | 0.17855837287415818 | 0.17855837287415818 | да |
| rule_refl DDoS:pulse runs 0.1 | 5 | 5 | да |
| rule_refl DDoS:reflection TPR 0.1 | 0.997376275080305 | 0.997376275080305 | да |
| rule_refl DDoS:reflection runs 0.1 | 7 | 7 | да |
| rule_refl FlowTableSaturation:burst TPR 0.1 | 0.001638216413006765 | 0.001638216413006765 | да |
| rule_refl FlowTableSaturation:burst runs 0.1 | 10 | 10 | да |
| rule_refl FlowTableSaturation:keepalive TPR 0.1 | 0.9982628642945269 | 0.9982628642945269 | да |
| rule_refl FlowTableSaturation:keepalive runs 0.1 | 9 | 9 | да |
| rule_refl ControlPlaneFlood:unknown_dst TPR 0.1 | 0.016030533426724912 | 0.016030533426724912 | да |
| rule_refl ControlPlaneFlood:unknown_dst runs 0.1 | 10 | 10 | да |
| rule_refl ControlPlaneFlood:arp TPR 0.1 | 0.0 | 0.0 | да |
| rule_refl ControlPlaneFlood:arp runs 0.1 | 9 | 9 | да |
| rule_refl PolicyViolation:acl_bypass TPR 0.1 | 0.0 | 0.0 | да |
| rule_refl PolicyViolation:acl_bypass runs 0.1 | 4 | 4 | да |
| rule_refl PolicyViolation:rewrite_tunnel TPR 0.1 | 0.0 | 0.0 | да |
| rule_refl PolicyViolation:rewrite_tunnel runs 0.1 | 4 | 4 | да |
| rule_refl PolicyViolation:acl_tamper TPR 0.1 | 0.0 | 0.0 | да |
| rule_refl PolicyViolation:acl_tamper runs 0.1 | 3 | 3 | да |
| rule_refl PolicyViolation:mirror TPR 0.1 | 0.0 | 0.0 | да |
| rule_refl PolicyViolation:mirror runs 0.1 | 3 | 3 | да |
| rule_refl PolicyViolation:hijack TPR 0.1 | 0.0 | 0.0 | да |
| rule_refl PolicyViolation:hijack runs 0.1 | 3 | 3 | да |
| rule_refl PolicyViolation:blackhole TPR 0.1 | 0.0 | 0.0 | да |
| rule_refl PolicyViolation:blackhole runs 0.1 | 3 | 3 | да |
| rule_refl DDoS:slow_post TPR 0.1 | None | None | да |
| rule_refl DDoS:slow_post runs 0.1 | 0 | 0 | да |
| rule_refl DDoS:slow_read TPR 0.1 | None | None | да |
| rule_refl DDoS:slow_read runs 0.1 | 0 | 0 | да |
| rule_refl DDoS:reflection_np TPR 0.1 | None | None | да |
| rule_refl DDoS:reflection_np runs 0.1 | 0 | 0 | да |
| rule_refl DDoS:pulse_feint TPR 0.1 | None | None | да |
| rule_refl DDoS:pulse_feint runs 0.1 | 0 | 0 | да |
| rule_refl slow_http TPR 0.1 | 0.0 | 0.0 | да |
| rule_refl slow_http runs 0.1 | 5 | 5 | да |
| rule_refl http_flood TPR 0.1 | 0.0 | 0.0 | да |
| rule_refl http_flood runs 0.1 | 8 | 8 | да |
| rule_refl floods TPR 0.1 | 0.355654435879506 | 0.355654435879506 | да |
| rule_refl floods runs 0.1 | 7 | 7 | да |
| rule_refl reflection TPR 0.1 | 0.997376275080305 | 0.997376275080305 | да |
| rule_refl reflection runs 0.1 | 7 | 7 | да |
| rule_refl pulse TPR 0.1 | 0.17855837287415818 | 0.17855837287415818 | да |
| rule_refl pulse runs 0.1 | 5 | 5 | да |
| rule_refl tpr_at_fpr0.1 | 0.2116613253385713 | 0.2116613253385713 | да |
| rule_refl fpr_at_fpr0.1 | 0.0007711875136684354 | 0.0007711875136684354 | да |
| binding DDoS:syn TPR 1 | 0.0 | 0.0 | да |
| binding DDoS:syn runs 1 | 3 | 3 | да |
| binding DDoS:syn_spoof TPR 1 | 0.9958611064932873 | 0.9958611064932873 | да |
| binding DDoS:syn_spoof runs 1 | 3 | 3 | да |
| binding DDoS:udp TPR 1 | 0.0 | 0.0 | да |
| binding DDoS:udp runs 1 | 2 | 2 | да |
| binding DDoS:udp_fixed TPR 1 | 0.0 | 0.0 | да |
| binding DDoS:udp_fixed runs 1 | 2 | 2 | да |
| binding DDoS:icmp TPR 1 | 0.0 | 0.0 | да |
| binding DDoS:icmp runs 1 | 2 | 2 | да |
| binding DDoS:http_flood TPR 1 | 0.0 | 0.0 | да |
| binding DDoS:http_flood runs 1 | 8 | 8 | да |
| binding DDoS:slow_http TPR 1 | 0.0 | 0.0 | да |
| binding DDoS:slow_http runs 1 | 5 | 5 | да |
| binding DDoS:pulse TPR 1 | 0.0 | 0.0 | да |
| binding DDoS:pulse runs 1 | 5 | 5 | да |
| binding DDoS:reflection TPR 1 | 0.995652724183708 | 0.995652724183708 | да |
| binding DDoS:reflection runs 1 | 7 | 7 | да |
| binding FlowTableSaturation:burst TPR 1 | 0.0 | 0.0 | да |
| binding FlowTableSaturation:burst runs 1 | 10 | 10 | да |
| binding FlowTableSaturation:keepalive TPR 1 | 0.0 | 0.0 | да |
| binding FlowTableSaturation:keepalive runs 1 | 9 | 9 | да |
| binding ControlPlaneFlood:unknown_dst TPR 1 | 0.0 | 0.0 | да |
| binding ControlPlaneFlood:unknown_dst runs 1 | 10 | 10 | да |
| binding ControlPlaneFlood:arp TPR 1 | 0.0 | 0.0 | да |
| binding ControlPlaneFlood:arp runs 1 | 9 | 9 | да |
| binding PolicyViolation:acl_bypass TPR 1 | 0.0 | 0.0 | да |
| binding PolicyViolation:acl_bypass runs 1 | 4 | 4 | да |
| binding PolicyViolation:rewrite_tunnel TPR 1 | 0.0 | 0.0 | да |
| binding PolicyViolation:rewrite_tunnel runs 1 | 4 | 4 | да |
| binding PolicyViolation:acl_tamper TPR 1 | 0.0 | 0.0 | да |
| binding PolicyViolation:acl_tamper runs 1 | 3 | 3 | да |
| binding PolicyViolation:mirror TPR 1 | 0.0 | 0.0 | да |
| binding PolicyViolation:mirror runs 1 | 3 | 3 | да |
| binding PolicyViolation:hijack TPR 1 | 0.9931509288112189 | 0.9931509288112189 | да |
| binding PolicyViolation:hijack runs 1 | 3 | 3 | да |
| binding PolicyViolation:blackhole TPR 1 | 0.0 | 0.0 | да |
| binding PolicyViolation:blackhole runs 1 | 3 | 3 | да |
| binding DDoS:slow_post TPR 1 | None | None | да |
| binding DDoS:slow_post runs 1 | 0 | 0 | да |
| binding DDoS:slow_read TPR 1 | None | None | да |
| binding DDoS:slow_read runs 1 | 0 | 0 | да |
| binding DDoS:reflection_np TPR 1 | None | None | да |
| binding DDoS:reflection_np runs 1 | 0 | 0 | да |
| binding DDoS:pulse_feint TPR 1 | None | None | да |
| binding DDoS:pulse_feint runs 1 | 0 | 0 | да |
| binding slow_http TPR 1 | 0.0 | 0.0 | да |
| binding slow_http runs 1 | 5 | 5 | да |
| binding http_flood TPR 1 | 0.0 | 0.0 | да |
| binding http_flood runs 1 | 8 | 8 | да |
| binding floods TPR 1 | 0.21712389148202524 | 0.21712389148202524 | да |
| binding floods runs 1 | 7 | 7 | да |
| binding reflection TPR 1 | 0.995652724183708 | 0.995652724183708 | да |
| binding reflection runs 1 | 7 | 7 | да |
| binding pulse TPR 1 | 0.0 | 0.0 | да |
| binding pulse runs 1 | 5 | 5 | да |
| binding tpr_at_fpr1 | 0.14572521451462836 | 0.14572521451462836 | да |
| binding fpr_at_fpr1 | 0.015205055306806018 | 0.015205055306806018 | да |
| binding DDoS:syn TPR 0.1 | 0.0 | 0.0 | да |
| binding DDoS:syn runs 0.1 | 3 | 3 | да |
| binding DDoS:syn_spoof TPR 0.1 | 0.9958611064932873 | 0.9958611064932873 | да |
| binding DDoS:syn_spoof runs 0.1 | 3 | 3 | да |
| binding DDoS:udp TPR 0.1 | 0.0 | 0.0 | да |
| binding DDoS:udp runs 0.1 | 2 | 2 | да |
| binding DDoS:udp_fixed TPR 0.1 | 0.0 | 0.0 | да |
| binding DDoS:udp_fixed runs 0.1 | 2 | 2 | да |
| binding DDoS:icmp TPR 0.1 | 0.0 | 0.0 | да |
| binding DDoS:icmp runs 0.1 | 2 | 2 | да |
| binding DDoS:http_flood TPR 0.1 | 0.0 | 0.0 | да |
| binding DDoS:http_flood runs 0.1 | 8 | 8 | да |
| binding DDoS:slow_http TPR 0.1 | 0.0 | 0.0 | да |
| binding DDoS:slow_http runs 0.1 | 5 | 5 | да |
| binding DDoS:pulse TPR 0.1 | 0.0 | 0.0 | да |
| binding DDoS:pulse runs 0.1 | 5 | 5 | да |
| binding DDoS:reflection TPR 0.1 | 0.995652724183708 | 0.995652724183708 | да |
| binding DDoS:reflection runs 0.1 | 7 | 7 | да |
| binding FlowTableSaturation:burst TPR 0.1 | 0.0 | 0.0 | да |
| binding FlowTableSaturation:burst runs 0.1 | 10 | 10 | да |
| binding FlowTableSaturation:keepalive TPR 0.1 | 0.0 | 0.0 | да |
| binding FlowTableSaturation:keepalive runs 0.1 | 9 | 9 | да |
| binding ControlPlaneFlood:unknown_dst TPR 0.1 | 0.0 | 0.0 | да |
| binding ControlPlaneFlood:unknown_dst runs 0.1 | 10 | 10 | да |
| binding ControlPlaneFlood:arp TPR 0.1 | 0.0 | 0.0 | да |
| binding ControlPlaneFlood:arp runs 0.1 | 9 | 9 | да |
| binding PolicyViolation:acl_bypass TPR 0.1 | 0.0 | 0.0 | да |
| binding PolicyViolation:acl_bypass runs 0.1 | 4 | 4 | да |
| binding PolicyViolation:rewrite_tunnel TPR 0.1 | 0.0 | 0.0 | да |
| binding PolicyViolation:rewrite_tunnel runs 0.1 | 4 | 4 | да |
| binding PolicyViolation:acl_tamper TPR 0.1 | 0.0 | 0.0 | да |
| binding PolicyViolation:acl_tamper runs 0.1 | 3 | 3 | да |
| binding PolicyViolation:mirror TPR 0.1 | 0.0 | 0.0 | да |
| binding PolicyViolation:mirror runs 0.1 | 3 | 3 | да |
| binding PolicyViolation:hijack TPR 0.1 | 0.9931509288112189 | 0.9931509288112189 | да |
| binding PolicyViolation:hijack runs 0.1 | 3 | 3 | да |
| binding PolicyViolation:blackhole TPR 0.1 | 0.0 | 0.0 | да |
| binding PolicyViolation:blackhole runs 0.1 | 3 | 3 | да |
| binding DDoS:slow_post TPR 0.1 | None | None | да |
| binding DDoS:slow_post runs 0.1 | 0 | 0 | да |
| binding DDoS:slow_read TPR 0.1 | None | None | да |
| binding DDoS:slow_read runs 0.1 | 0 | 0 | да |
| binding DDoS:reflection_np TPR 0.1 | None | None | да |
| binding DDoS:reflection_np runs 0.1 | 0 | 0 | да |
| binding DDoS:pulse_feint TPR 0.1 | None | None | да |
| binding DDoS:pulse_feint runs 0.1 | 0 | 0 | да |
| binding slow_http TPR 0.1 | 0.0 | 0.0 | да |
| binding slow_http runs 0.1 | 5 | 5 | да |
| binding http_flood TPR 0.1 | 0.0 | 0.0 | да |
| binding http_flood runs 0.1 | 8 | 8 | да |
| binding floods TPR 0.1 | 0.21712389148202524 | 0.21712389148202524 | да |
| binding floods runs 0.1 | 7 | 7 | да |
| binding reflection TPR 0.1 | 0.995652724183708 | 0.995652724183708 | да |
| binding reflection runs 0.1 | 7 | 7 | да |
| binding pulse TPR 0.1 | 0.0 | 0.0 | да |
| binding pulse runs 0.1 | 5 | 5 | да |
| binding tpr_at_fpr0.1 | 0.14572521451462836 | 0.14572521451462836 | да |
| binding fpr_at_fpr0.1 | 0.015205055306806018 | 0.015205055306806018 | да |
| difference slow_http | 0.03733944907795357 | 0.03733944907795357 | да |
| difference slow_http runs | 5 | 5 | да |
| difference http_flood | 0.04717719963774039 | 0.04717719963774039 | да |
| difference http_flood runs | 8 | 8 | да |
| difference floods | 0.0561059186362353 | 0.0561059186362353 | да |
| difference floods runs | 7 | 7 | да |
| main pair present | True | True | да |


---
Код: d2posthoc1 (4271682107f4); режим main; 2026-11-13 17:40:27 +0500; входов со сверкой sha256: 169 (список — `summary.json`, `meta.inputs`).
