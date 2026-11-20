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
Код: d2r-4-g9b971c1 (9b971c1aa894); режим selfcheck; 2026-11-13 17:03:40 +0500; входов со сверкой sha256: 555 (список — `selfcheck.json`, `meta.inputs`).
