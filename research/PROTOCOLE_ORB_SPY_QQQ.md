# Protocole — ORB 15 min sur SPY + QQQ seulement (écrit le 2026-12-17, AVANT le test)

## Pourquoi cette stratégie

Sur DEV (2020-10 -> 2024-12), parmi les variantes de l'ORB testées avec le
moteur officiel (research/orb_variants.py, coût 2 bp), seule « ORB15
SPY+QQQ » était positive : +2,2 %/an, Sharpe 0,80, max DD 2,6 %. Elle n'a
jamais été regardée sur la période 2025-2026. Ses frais d'exécution sont
plus faibles que ceux des actions « en jeu » : SPY et QQQ sont les titres
les plus échangés du monde (écart achat/vente ~0,1-0,2 bp).

## Règles (inchangées, celles de strategy.py et config.py au 2026-12-17)

Range des 15 premières minutes, entrée à l'ouverture de la bougie 5 min
suivant une clôture hors du range et du bon côté du VWAP avec volume
>= 1,2 x la moyenne, avant 11h30 NY ; stop au milieu du range ; objectif
2R ; sortie forcée 15h50 ; risque 0,5 % par trade, longs et shorts.
Aucun paramètre n'est modifié pour ce test.

## Données et période

Bougies 5 min SIP Alpaca (research/common.load). Période de test :
**2025-01-01 -> dernière séance disponible** (jamais utilisée pour l'ORB).
DEV recalculé à côté pour vérifier qu'on retrouve le résultat connu.

## Coûts

2 bp par exécution (hypothèse du test DEV), sensibilité à 1, 3 et 5 bp.

## Critère de réussite (fixé à l'avance)

Sur 2025-2026, à **2 bp** : rendement net > 0, Sharpe > 0,5, max DD < 15 %,
ET rendement net encore >= 0 à 3 bp.
Si c'est réussi : le bot de day trading passe sur cette stratégie en paper
trading, avec l'accord de l'utilisateur. Sinon, on le dit franchement.
