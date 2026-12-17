# Protocole — stratégie « stocks in play » (écrit AVANT tout test, le 2026-10-09)

Ce fichier fixe les règles à l'avance pour ne pas les ajuster après avoir vu
les résultats. Toute modification ultérieure doit être datée et justifiée ici.

## Source

Inspiré de Zarattini & Aziz (2023), *Can Day Trading Really Be Profitable?*
(ORB 5 minutes sur les « stocks in play »).

## Univers

- Actions US (hors ETF) cotées NYSE/NASDAQ, actives chez Alpaca.
- Liste figée **au 31/12/2024** : les 300 actions avec le plus gros volume
  quotidien médian en dollars sur 2024, prix médian > 10 $.
- Filtre quotidien (avec les données des 14 séances PRÉCÉDENTES uniquement) :
  prix > 5 $, volume moyen > 1 M d'actions, ATR(14) > 0,50 $.
- Biais connu : sur la période DEV (2020-2024), cette liste favorise les
  actions qui ont « survécu » jusqu'en 2024 -> résultats DEV un peu
  optimistes. Sur le HOLDOUT (2025-2026), la liste est connue à l'avance
  -> pas de biais de survie.

## Règles de trading

1. 9h35 NY : pour chaque action, volume relatif = volume de la 1re bougie
   5 min / moyenne de ce même volume sur les 14 séances précédentes.
2. On garde les 20 actions au volume relatif le plus élevé, avec un volume
   relatif >= 1.
3. 1re bougie haussière (clôture > ouverture) -> ordre d'achat stop au plus
   haut de cette bougie. Baissière -> ordre de vente à découvert stop au plus
   bas. Bougie neutre -> rien.
4. Stop-loss : 10 % de l'ATR(14) quotidien depuis le prix d'entrée.
5. Pas d'objectif : sortie à 15h50 NY si le stop n'a pas été touché.
6. Ordres non déclenchés annulés à 15h50.

## Taille des positions (choisie avant le test)

- Risque 0,5 % du capital par trade, ET montant par position plafonné à
  capital / 20 -> exposition totale <= 1x le capital (pas d'effet de levier).
- Variante « article » (1 % de risque, levier max 4x), calculée seulement
  pour information, pas candidate.

## Coûts (choisis avant le test)

- 3 points de base (0,03 %) par exécution, entrée comme sortie : actions
  plus volatiles que SPY/QQQ, donc écart achat/vente plus large.
- Sensibilité affichée à 1, 3 et 5 points de base.

## Exécution simulée

- Entrée : dès qu'une bougie 5 min traverse le niveau d'entrée, prix =
  max(niveau, ouverture de la bougie) pour un achat (min pour un short),
  + coût.
- Stop vérifié sur le plus haut / plus bas des bougies suivantes, et sur la
  bougie d'entrée elle-même (hypothèse pessimiste : si la bougie d'entrée
  touche aussi le stop, on est stoppé).
- Sortie au prix de clôture de la bougie qui se termine à 15h50.

## Périodes

- DEV : 2020-10 -> 2024-12, pour vérifier que tout fonctionne et comparer à l'ORB actuel.
- HOLDOUT : 2025-01 -> aujourd'hui, regardé UNE SEULE FOIS, avec les règles
  ci-dessus telles quelles.

## Critère de réussite (fixé à l'avance)

La stratégie remplace l'ORB actuel dans le bot SEULEMENT si, sur le HOLDOUT,
avec 3 points de base de coûts :
- rendement net > 0, ET
- Sharpe > 0,5, ET
- max drawdown < 15 %.
Sinon, on le dit franchement et on garde l'existant.

## Amendement n°1 — 2026-10-09 matin (AVANT tout résultat en 1 minute, HOLDOUT jamais regardé)

**Constat** : le premier test DEV avec des bougies 5 min donne -85 % et 7,6 %
de trades gagnants. Diagnostic sur 1 500 trades : le stop (10 % de l'ATR)
est en médiane 2,6 fois plus petit que la bougie 5 min d'entrée, et 71 % des
trades sont comptés « stoppés dans la bougie d'entrée » par la règle
pessimiste, alors que le plus bas a souvent eu lieu AVANT l'entrée. Le
résultat mesure donc un défaut de la simulation, pas la stratégie.
L'article original simule l'exécution en bougies de 1 minute.

**Changement de MÉTHODE (les règles de trading ne changent pas)** :
- La sélection (volume relatif, ATR, filtres, top 20, sens) reste calculée
  exactement comme avant (1re bougie 5 min + séances précédentes).
- L'exécution (entrée, stop, sortie 15h50) est simulée sur des bougies de
  1 MINUTE des actions sélectionnées.
- Minute d'entrée : si le prix ouvre déjà au-delà du niveau (gap), entrée à
  l'ouverture et le stop est vérifié sur le plus bas/haut de cette minute ;
  sinon (le niveau est franchi pendant la minute), le stop n'est compté
  dans cette minute que si elle CLÔTURE au-delà du stop. À partir de la
  minute suivante : plus bas/haut comme avant (et ouverture si gap).
- Critère de réussite, coûts, tailles et périodes : inchangés.

## Résultats — 2026-10-09

Exécution en bougies 1 min (amendement n°1), taille du protocole (levier <= 1x) :

| Période | Coût / exécution | Rendement / an | Sharpe | Max DD | Trades |
|---|---|---|---|---|---|
| DEV 2020-10 -> 2024-12 | 1 bp | +7,9 % | 1,64 | 3,4 % | 17 359 |
| DEV | **3 bp** | **-0,6 %** | -0,11 | 10,4 % | |
| DEV | 5 bp | -8,5 % | -1,86 | 34,2 % | |
| HOLDOUT 2025-01 -> 2026-10 | 1 bp | +6,8 % | 1,41 | 5,0 % | 7 102 |
| HOLDOUT | **3 bp** | **-1,5 %** | **-0,31** | 7,0 % | |
| HOLDOUT | 5 bp | -9,2 % | -2,02 | 16,0 % | |

**Verdict selon le critère fixé à l'avance : ÉCHEC** (à 3 bp, rendement < 0
et Sharpe < 0,5). La stratégie ne remplace pas l'ORB actuel.

Ce qu'on apprend quand même :
- L'avantage AVANT frais est réel et se maintient hors échantillon
  (Sharpe ~1,4-1,6 à 1 bp sur les deux périodes).
- Point mort : environ 2,6 à 2,9 bp de coût par exécution. Les stops très
  serrés (10 % de l'ATR) et ~17 trades par jour rendent la stratégie
  extrêmement sensible aux frais réels (écart achat/vente + glissement des
  ordres stop), qui sur des actions « en jeu » à l'ouverture dépassent
  vraisemblablement ce seuil.
- Le HOLDOUT est maintenant consommé : toute nouvelle variante (ordres
  limites, stops plus larges...) ne pourra être validée que par du paper
  trading en temps réel.

## Expérience de mesure en paper trading — décidée le 2026-10-09

La stratégie n'est PAS validée (échec ci-dessus). Avec l'accord de
l'utilisateur, elle remplace l'ORB dans le bot paper comme EXPÉRIENCE : son
avantage avant frais est réel, et la seule inconnue décisive est le coût
d'exécution réel, mesuré dans journal/executions.csv (seuil ~2,7 bp).

Contrainte du plan gratuit Alpaca : à 9h35 la 1re bougie n'est disponible
que sur le flux IEX. Vérification sur DEV uniquement (research/sip_iex.py),
sélection IEX + exécution simulée en 1 min SIP :

| Sélection | 1 bp | 3 bp |
|---|---|---|
| SIP (protocole) | +7,9 %/an, Sharpe 1,64 | -0,6 %/an |
| IEX (live) | +9,6 %/an, Sharpe 1,98 | +0,4 %/an, Sharpe 0,12 |

Recouvrement des sélections : 52 %, avantage brut conservé. Placer les
ordres à 9h50 (pour avoir le SIP) détruit l'avantage (Sharpe 0,26 à 1 bp) :
rejeté. Limite : le paper trading Alpaca sous-estime le glissement des
ordres stop -> des coûts mesurés sous le seuil ne prouveront pas la
rentabilité en argent réel.

## Amendement n°2 — 2026-12-17 (écrit AVANT tout résultat de ces variantes)

**Constat (paper trading 2026-10-09 -> 2026-12-17, journal/executions.csv) :**
-3 430 $ au total, dont environ 3 600 $ de coûts d'exécution. Coût moyen
mesuré : entrée par ordre stop +12,8 bp, sortie sur stop +8,5 bp, clôture
15h50 +1,0 bp, soit ~10 bp par exécution contre un point mort de ~2,7 bp.
Avant frais, la stratégie est à l'équilibre. Le problème principal est donc
l'exécution, surtout les entrées par ordre stop au marché.

**Variantes testées (grille fixée à l'avance, rien d'autre) :**
- Nombre d'actions par jour : 20 (protocole) ou **5** (les 5 au volume
  relatif le plus élevé parmi les 20 déjà sélectionnées).
- Entrée : ordre stop au marché (protocole) ou **ordre stop-limite** :
  déclenché au même niveau, mais jamais acheté plus cher que
  niveau x (1 + d) (vendu à découvert jamais moins cher que niveau x (1 - d)),
  avec d = 0,05 %, 0,10 % ou 0,25 %. L'ordre déclenché mais non exécuté
  reste valable jusqu'à 15h50 (comme le bot live).
- Taille : 0,5 % de risque par trade, plafond capital / N (levier <= 1x).
  Stop et sortie 15h50 inchangés.

**Modèle de coûts (deux scénarios) :**
1. « Mesuré » : coûts moyens du journal paper, recalculés par le script
   depuis journal/executions.csv. Entrée stop au marché = coût mesuré des
   entrées ; entrée stop-limite = prix simulé (<= limite) + 1 bp ;
   sortie sur stop = coût mesuré des stops ; sortie 15h50 = coût mesuré des
   clôtures (au moins 1 bp).
2. Uniforme à 1 et 3 bp par exécution (comme le protocole), pour comparaison.

**Simulation de l'ordre stop-limite (bougies 1 min) :**
- Déclenchement quand la minute traverse le niveau.
- Si la minute ouvre au-delà du niveau mais pas au-delà de la limite :
  exécution à l'ouverture, stop vérifié sur le plus bas/haut de la minute.
- Si elle ouvre au-delà de la limite : pas d'exécution tant que le prix ne
  revient pas dans la limite ; exécution alors au prix limite (ou à
  l'ouverture d'une minute qui ouvre dans la limite), stop vérifié avec la
  règle de clôture de l'amendement n°1.
- Sinon (niveau franchi pendant la minute) : exécution au niveau, comme avant.

**Périodes :** DEV sert à comparer les variantes. Le HOLDOUT est déjà
consommé : il est affiché pour information mais ne valide rien. La vraie
validation reste le paper trading.

**Critère pour passer une variante en paper trading :** sur DEV, avec le
scénario « mesuré » : rendement net > 0 et Sharpe > 0,5. Si aucune variante
ne passe, on le dit franchement.

### Résultats de l'amendement n°2 — 2026-12-17 (DEV 2020-10 -> 2024-12)

Coûts mesurés en paper : entrée stop 12,85 bp, sortie sur stop 8,5 bp, clôture 1,03 bp.

| Variante | Rendement/an (coûts mesurés) | Sharpe | Max DD | 1 bp | 3 bp |
|---|---|---|---|---|---|
| top 20, stop au marché (actuel) | -25,6 % | -6,19 | 71,8 % | +7,9 % | -0,6 % |
| top 20, stop-limite 0,05 / 0,10 / 0,25 % | -5,3 % | -1,11 | 24,7 % | +7,8 % | -0,7 % |
| top 5, stop au marché | -29,1 % | -3,83 | 77,2 % | +3,0 % | -5,1 % |
| top 5, stop-limite 0,05 / 0,10 / 0,25 % | -9,4 à -9,7 % | -1,1 | 42 % | +3,0 à 3,3 % | -5 % |

**Verdict selon le critère fixé à l'avance : ÉCHEC** (aucune variante > 0
avec les coûts mesurés).

Ce qu'on apprend :
- Le stop-limite divise la perte par ~5 : en simulation 1 min, le prix
  dépasse rarement le niveau de plus de 0,05 % au déclenchement, donc les
  ~13 bp payés en paper sur les entrées viennent de l'exécution elle-même.
  La limite exacte (0,05 à 0,25 %) ne change presque rien.
- Garder 5 actions au lieu de 20 fait PIRE : moins de diversification,
  positions 4 fois plus grosses, l'avantage moyen par trade ne change pas.
- Le reste de la perte vient des sorties sur stop (~8,5 bp) : un stop de
  protection ne peut pas être plafonné sans risquer de ne pas sortir.

## Amendement n°3 — 2026-12-17 soir (écrit AVANT tout résultat de ces variantes)

**Idée unique testée :** élargir le stop. Avec un stop à 10 % de l'ATR
(~0,3 % du prix), les ~10 bp de frais d'un aller-retour représentent environ
un tiers du risque de chaque trade. Plus le stop est large, plus les frais
pèsent peu par rapport au mouvement visé, et moins on paie de sorties sur
stop (8,5 bp chacune en paper).

**Grille (rien d'autre) :** stop à 0,10 / 0,20 / 0,35 / 0,50 x ATR(14), ou
**aucun stop** (sortie seulement à 15h50). Tout le reste est fixé : top 20,
entrée stop-limite 0,10 % (version live depuis le 2026-12-17), sortie 15h50,
risque 0,5 % par trade avec plafond capital / 20 (levier <= 1x ; sans stop,
chaque position = capital / 20). Coûts « mesurés » de l'amendement n°2.

**Critère, fixé à l'avance :** sur DEV, rendement net > 0 et Sharpe > 0,5
avec les coûts mesurés. Le HOLDOUT (2025-01 -> 2026-10) a déjà servi pour
la version à 0,10 x ATR seulement ; les autres largeurs n'y ont jamais été
regardées. Une variante qui passe DEV doit AUSSI être positive sur le
HOLDOUT pour aller en paper trading, et le paper trading reste le vrai test.
Si aucune ne passe, on le dit et on n'invente pas d'autres variantes ce
soir.

### Résultats de l'amendement n°3 — 2026-12-17

Coûts mesurés, entrée stop-limite 0,10 %, top 20 :

| Stop | DEV 2020-24 /an | Sharpe | HOLDOUT 2025-26 /an | Sharpe |
|---|---|---|---|---|
| 0,10 x ATR (live) | -5,3 % | -1,11 | -5,8 % | -1,23 |
| 0,20 x ATR | -4,7 % | -0,68 | -6,7 % | -1,10 |
| 0,35 x ATR | -3,3 % | -0,37 | -4,2 % | -0,55 |
| 0,50 x ATR | -5,1 % | -0,53 | -1,7 % | -0,17 |
| aucun (sortie 15h50) | +1,5 % | 0,19 | +0,1 % | 0,06 |

**Verdict : ÉCHEC** (aucune variante n'atteint Sharpe > 0,5 sur DEV).
Sans stop, on est à peu près à zéro : à 3 bp de frais par exécution, cette
version perd ~7 %/an, donc le léger plus n'est pas fiable. Élargir le stop
réduit les frais mais fait aussi disparaître l'avantage de la stratégie.
Conclusion : avec ces coûts, « stocks in play » n'a pas d'avantage
exploitable. Conformément à l'amendement, aucune autre variante testée ce soir.
