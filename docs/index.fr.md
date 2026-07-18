# Smart Drone DJI — Le cours

Bienvenue. Ceci est un **cours pratique** qui transforme un petit drone Wi-Fi bon
marché — le DJI Tello Talent — en une machine de plus en plus intelligente : il
vole, puis il *voit*, puis il *suit*, puis il *reconnaît*, et enfin il *cartographie*
le monde autour de lui.

Il est écrit comme j'aurais aimé que les tutoriels le soient : pas un mur de code
déjà fini, mais un **chemin**. À chaque étape on pose une question — *« maintenant
qu'on sait faire X, comment atteindre Y ? »* —, on regarde juste ce qu'il faut de
théorie pour décider, puis on construit la plus petite chose qui marche et on la
teste sur un vrai drone.

!!! note "Pour qui ?"
    Toute personne qui lit un peu de Python et veut apprendre la robotique et la
    vision par ordinateur en construisant, pas seulement en lisant. Pas de GPU,
    aucune expérience préalable des drones, aucune base en automatique requise.
    Chaque concept est introduit au moment où on en a besoin.

## Ce que tu vas construire

| # | Leçon | La question à laquelle elle répond |
|---|-------|-----------------------------------|
| 01 | [Pilotage manuel](lessons/01-manual-control.md) | Comment piloter un drone depuis du code, en temps réel, sans que la vidéo se fige ? |
| 02 | Détection d'objets | Comment le drone sait-il *ce qu'*il regarde ? |
| 03 | Suivi de personne | Comment *réagit-il* à ce qu'il voit et se déplace-t-il seul ? |
| 04 | Reconnaissance faciale | Comment reconnaît-il *qui* est devant lui ? |
| 05 | Navigation par marqueurs | Comment sait-il *où il est* sans GPS ? |
| 06 | SLAM | Comment construit-il une *carte* tout en s'y localisant ? |

## Le matériel

- Un **DJI Tello Talent (RoboMaster TT)** : Wi-Fi, une caméra frontale 720p, et
  une caméra ventrale pour la stabilisation visuelle. Point crucial : **pas de
  GPS** — donc chaque « où suis-je ? » devra venir de la vision. C'est cette
  contrainte qui rend les leçons suivantes intéressantes.
- Un ordinateur portable ordinaire. Tout tourne sur **CPU uniquement**.

## Comment suivre

Chaque leçon correspond à un dossier du
[dépôt de code](https://github.com/brouhane/Smart-drone-DJI). Lis la leçon ici
pour le *pourquoi*, lance le code là-bas pour le *comment*. Tu peux basculer tout
ce site entre **anglais et français** avec le sélecteur de langue en haut.

Prêt ? → [Leçon 01 : Pilotage manuel](lessons/01-manual-control.md)
