# Synopsis

Sources: the extracted script, the movies' audio, and the fan story guide listed in `docs/re/disc.md`.

## Who is who
- **Cage Strode** (boy, 14): the player. An untested hunter with his late father's old-model Gear Drive.
- **Tiz** (girl, 14): his friend. Hosts every menu, nurses him when he falls. Knows J.B. as a star, then as a fan.
- **J.B. Landseeker** (man, 32): the most famous hunter, first seen in public in five years. Uses the same old model of
  Gear Drive. Fought beside Cage's father and was once saved by that very Gear Drive. Races Cage in both stages.
- **Silka Mystina** (woman, age unknown): beloved composer, guest at the ceremony. **Late reveal (movie 3): she is an
  automaton**, built long ago only to write music; age has broken her, and she is why the space runs wild. Her drums
  hint at it ("please do not be startled by what you see") and must not say it. Tiz's early line that Silka was the
  guest at the previous disaster too is the first clue.
- **Li-Li** (girl, 17): star singer, Silka's protegee for ten years. Learns nothing of the truth before the end.
- **Cage's parents**: killed about ten years ago when automata ran wild in his village. J.B. met him at the funeral.

## World
Ruined old cities stand everywhere, full of traps and automata (Evil Mata, once their guards) and of lost technology.
Hunters with Gear Drives free them. Each freed city is a "space" whose layout keeps shifting. A Gear Drive (HP is the
hunter's strength, ZP its spring) shows the map, plays message drums and commands a Palmata built from enemy parts.

## 1 Opening
Intro scroll (graphics): the world, the hunters, and "a boy still untested as a hunter, Cage". Movie 1: Tiz wakes Cage
from listening to Silka and drags him to the ceremony. Silka and Li-Li take the first steps into the freed city; it
runs wild and an explosion stops the hunters. J.B. volunteers, since only old-model Gear Drives work in there. Cage has
one as well, and J.B. recognises his name. They go in together.
Movie 2 (after stage 1): Li-Li is out, Silka is not in that space, and the space keeps spreading. Movie 3 (after
stage 2): Silka tells Cage what she is and asks him to switch her off; he does; the space calms. Then the credits.
scripts: intro.tsv fmv.tsv credits.tsv

## 2 Tiz and the menus
Tiz between attempts: file and card prompts, encouragement, gossip about J.B. and Silka, and what she says when Cage is
carried home, when J.B. gets Li-Li out first, or when Cage does.
scripts: 1425_*.json exe_card.json

## 3 J.B.'s drums
Stage 1 (10x10 areas, one tower) and stage 2 (30x30, four towers in order): tutorials, memories of Cage's father, and
the race for the Melody Fragments. The last tower's drum breaks off: something has happened to him. Trial mode reuses
him for its two towers.
scripts: 1429_drums.json#J.B.

## 4 Silka's drums
Farewell letters from someone who expects to be found too late.
scripts: 1429_drums.json#Silka

## 5 Li-Li's drums
Locked alone in the dark; scared, chatty, worried about Silka.
scripts: 1429_drums.json#Li-Li

## 6 Stage text
Items, parts lists, battle and trap messages, destinations, options.
scripts: 1429_drums.json# 1429_assembly.json 1429_battle.json 1429_items.json 1429_life.json 1429_options.json 1429_compass.json 1429_hud.json 1430_actions.json
