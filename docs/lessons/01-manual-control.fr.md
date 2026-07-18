# Leçon 01 — Pilotage manuel

![Le drone piloté au clavier](../assets/01-manual-control.gif)

## Où on en est

On sait déjà se connecter au Tello et récupérer son flux vidéo. En quelques
lignes, une fenêtre montre ce que voit le drone :

```python
from djitellopy import Tello

tello = Tello()
tello.connect()
tello.streamon()
frame = tello.get_frame_read().frame   # la dernière image de la caméra
```

Ça paraît déjà beaucoup — mais remarque qu'on a seulement *lu* le drone. Il n'a
pas bougé d'un millimètre. D'où la vraie question de cette leçon :

!!! question "La question"
    Maintenant qu'on voit à travers la caméra du drone, **comment le faire
    bouger** — depuis notre code, en temps réel, sans que la vidéo se fige ?

La réponse est moins évidente qu'elle n'en a l'air, et bien la traiter est ce qui
rend possibles toutes les leçons suivantes (suivre une personne, naviguer,
cartographier).

## Un drone est un système temps réel

Avant de toucher à l'API, une idée à garder en tête. Un drone en l'air n'a jamais
« fini ». La gravité tire, l'air le pousse, la batterie faiblit. Pour rester
contrôlé, il faut lui *dire quoi faire en continu*, pas une seule fois.

C'est le modèle mental de la **boucle de contrôle** : un programme qui répète le
même court cycle, encore et encore, plusieurs fois par seconde —

```
boucle, ~20 fois par seconde :
    lire ce qui se passe    (touches, capteurs, caméra)
    décider quoi faire
    l'envoyer au drone
```

La cadence compte. Trop lente, le pilotage est mou et saccadé ; trop rapide, on
sature le lien Wi-Fi. Autour de **20 fois par seconde (20 Hz)**, c'est un bon
compromis pour le Tello, et on construira tout le programme autour d'une boucle à
cette cadence.

## Le premier réflexe — et pourquoi il échoue

En parcourant l'API de djitellopy, on trouve des méthodes engageantes :

```python
tello.move_forward(30)   # avancer de 30 cm
tello.rotate_clockwise(90)
```

Elles se lisent comme du français, alors on est tenté de tout construire avec.
Essaie, pourtant : la vidéo saccade et les commandes semblent mortes. Pourquoi ?

Parce que ces commandes sont **bloquantes**. Quand tu appelles `move_forward(30)`,
la ligne ne rend pas la main tant que le drone n'a pas physiquement parcouru ses
30 cm — environ deux secondes. Pendant ces deux secondes, ton programme est
*coincé sur cette ligne*. Il ne peut ni lire le clavier, ni rafraîchir la vidéo,
ni rien faire.

!!! info "Concept — bloquant vs non bloquant"
    Un appel **bloquant** attend la fin du travail avant de rendre la main. Un
    appel **non bloquant** rend la main immédiatement, et le travail se fait en
    arrière-plan. Une boucle temps réel ne peut utiliser que des appels non
    bloquants : dès qu'un appel bloque, toute la boucle se fige.

Il y a un problème plus profond, aussi. `move_forward(30)` commande une
*distance*. Or un correcteur automatique — celui qui gardera plus tard une
personne centrée dans l'image — ne pense pas en distances. Il pense : *« la cible
dérive vers la gauche, donc j'applique un peu de vitesse vers la gauche, tout de
suite »*. Les distances sont le mauvais langage.

## La bonne primitive — piloter en vitesse

Le Tello expose une seconde façon de voler, très différente :

```python
tello.send_rc_control(gauche_droite, avant_arrière, haut_bas, rotation)
```

Chaque argument est une **vitesse** de `-100` à `100`. Ça ne veut pas dire « va
jusque-là ». Ça veut dire « **en cet instant**, ta vitesse avant est de 60 sur
100, ta rotation est nulle, ... ». L'appel rend la main instantanément, et tu le
renvoies à chaque tour de boucle. Le drone bouge tant que tu le demandes ; il
ralentit quand tu envoies des nombres plus petits ; il tient l'immobile quand tu
envoies des zéros.

Ça fait basculer le modèle mental de la *position* vers la *vitesse*, et c'est
exactement l'interface dont un correcteur automatique a besoin. Retiens cette
ligne — c'est la raison numéro un pour laquelle on commence tout le projet ici :

```python
# 20 fois par seconde, on traduit l'intention en vitesses et on les envoie :
lr, fb, ud, yaw = read_commands(pygame.key.get_pressed())
tello.send_rc_control(lr, fb, ud, yaw)
```

Transformer les appuis clavier en ces quatre nombres n'est plus qu'une petite
correspondance — flèches vers `lr`/`fb`, `W`/`S` vers `ud`, `A`/`D` vers `yaw`.

## Mais alors — qu'est-ce qui maintient la vidéo ?

Voici la question suivante que le design nous impose. Notre boucle passe désormais
son temps à envoyer des commandes RC. Pendant ce temps, la caméra produit ~30
images par seconde, et lire la batterie prend son temps (environ 50 ms par
requête, car c'est un aller-retour Wi-Fi). Si la boucle faisait tout en séquence,
les parties lentes la tireraient sous les 20 Hz.

La réponse, ce sont les **threads** : faire tourner les tâches lentes ou
indépendantes à côté, pour que la boucle de contrôle reste légère.

!!! info "Concept — les threads"
    Un thread est une seconde ligne d'exécution qui tourne « en même temps » que
    la principale. On les utilise pour isoler tout ce qui bloque ou avance à son
    propre rythme, afin que ça ne retarde pas la boucle de contrôle.

Pour cette leçon, on en a trois :

| Thread | Tâche | Pourquoi séparé |
|--------|-------|-----------------|
| Principal | clavier → vitesses → affichage | doit rester à 20 Hz fluide |
| Vidéo | décoder le flux H.264 | djitellopy le fait déjà ; `frame_read.frame` est toujours la dernière image |
| Télémétrie | lire batterie & hauteur une fois/seconde | chaque lecture bloque ~50 ms — poison pour la boucle |

Le thread vidéo est une bonne surprise : `get_frame_read()` le démarre pour toi,
donc lire la dernière image ne bloque jamais. Le thread télémétrie, on l'ajoute
nous-mêmes — la batterie ne change pas en 50 ms, donc l'interroger une fois par
seconde suffit largement, et ça reste hors du chemin de la boucle.

## Le heartbeat — sinon le drone se pose tout seul

La première fois que tu voles, tu tomberas sûrement sur un bug déroutant : tu
décolles, tu ne fais rien, et environ 15 secondes plus tard le drone se pose
tranquillement de lui-même.

Ce n'est pas un plantage. C'est un **failsafe de sécurité**. Le Tello suppose que
s'il n'entend plus son pilote pendant ~15 secondes, le lien est perdu — alors il
se pose plutôt que de s'envoler. Le point subtil : *lire* un capteur ne compte pas
comme « entendre le pilote ». Seule une vraie **commande** (`send_rc_control`)
réarme le compteur.

Notre boucle règle déjà ça gratuitement — parce qu'on envoie une commande RC à
*chaque* tour, même sans touche enfoncée :

```python
lr, fb, ud, yaw = read_commands(...)   # tout à zéro si rien n'est pressé
tello.send_rc_control(lr, fb, ud, yaw) # 'rc 0 0 0 0' compte quand même
```

Ainsi la boucle de contrôle continue fait aussi office de **heartbeat** qui garde
le drone en vie. C'est aussi pourquoi un appel bloquant est dangereux en vol : si
ton programme se figeait 15 secondes sur une ligne lente, le heartbeat
s'arrêterait et le drone se poserait en pleine manœuvre.

## Le décollage n'est pas instantané — modélise l'état

Un dernier morceau de réalité. Quand tu appelles `takeoff()`, le drone répond
`ok` presque aussitôt — mais ça veut dire *« j'accepte »*, pas *« j'ai fini de
monter »*. La montée réelle prend deux à trois secondes, pendant lesquelles le
drone exécute sa propre séquence automatique.

Si, dans cette fenêtre, on se met à le bombarder de `rc 0 0 0 0` à 20 Hz, on
écrase cette séquence automatique et le décollage **avorte** — les moteurs montent
en régime, puis coupent. (C'est un vrai bug qu'on a traversé ; il vaut la peine de
l'intégrer.)

La solution : être honnête sur le fait qu'un drone est dans l'un de plusieurs
**états**, et n'envoyer des commandes de vitesse que dans le bon :

```
AU SOL ──T──▶ DÉCOLLAGE ──(stabilisation ~3s)──▶ EN VOL ──L──▶ ATTERRISSAGE ──▶ AU SOL
                  │                                 │
            n'envoyer rien                    envoyer rc à chaque tour
```

On n'émet du RC qu'en `EN VOL`. Pendant `DÉCOLLAGE` et `ATTERRISSAGE`, le drone se
pilote seul et on se tait. Modéliser ça comme une vraie machine à états — plutôt
qu'un simple booléen `en_vol` — est ce qui rend le décollage fiable.

!!! tip "Un détail petit mais important"
    Décollage et atterrissage sont des **actions ponctuelles** — tu appuies une
    fois sur `T`. Lis-les depuis les *événements* clavier, pas depuis l'*état* des
    touches. Si tu lis l'état maintenu dans une boucle à 20 Hz, un appui d'une
    demi-seconde enverrait dix ordres de décollage.

## Le HUD — voir ce que le drone ressent

Enfin, on dessine la télémétrie par-dessus la vidéo : batterie, hauteur, FPS
courants, et état du vol. Ce n'est pas décoratif — quand quelque chose cloche, le
HUD est ce qui te fait distinguer *surchauffe*, *batterie faible* et *boucle
bloquée* d'un coup d'œil. Une bonne instrumentation fait partie d'un bon contrôle.

## Lance-le

```bash
cd 01-manual-control
python3 fly.py
```

Vole *sans décoller* d'abord : vérifie que la vidéo s'affiche et que le HUD
indique ~20 FPS. Puis `T` pour décoller, flèches pour te déplacer, `A`/`D` pour
tourner, `L` ou `ESC` pour te poser.

## Ce qu'on a appris

- Un drone est un **système temps réel** : on le contrôle par une boucle
  continue, pas par des commandes isolées.
- On pilote en **vitesse** (`send_rc_control`), pas en distance — non bloquant, et
  le bon langage pour l'automatisation.
- On pousse le travail lent ou indépendant sur des **threads** pour garder la
  boucle fluide.
- La boucle est aussi un **heartbeat** ; sans lui, le drone se pose seul.
- On modélise le vol comme une **machine à états** pour fiabiliser décollage et
  atterrissage.

## La suite

On sait voler, et on sait voir. Dans la prochaine leçon, on fait comprendre au
drone *ce qu'*il voit — détection d'objets en temps réel avec YOLO — et on
retrouve la même tension : le détecteur est trop lent pour la boucle, donc on
tendra la main, une fois de plus, vers un thread.

→ Leçon 02 — Détection d'objets *(bientôt)*
