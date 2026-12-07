# logic_diagram — cahier des charges (point de départ)

Éditeur graphique de logigrammes (style automate : TIA Portal, Control Expert) dont un
**compilateur déterministe** produit des **automatisations Home Assistant natives** (YAML :
modèles, aides, automatisations). Ce n'est pas un moteur d'exécution (pas de Node-RED bis) et il
n'y a pas d'IA dans la conversion.

Dépôt : `Cook23/logic_diagram` ; domaine Home Assistant prévu : `logic_diagram` (vérifier qu'il
est libre dans HACS avant de publier).

## Décisions prises par l'utilisateur

- Sortie : YAML natif Home Assistant. Les variables mémorisées deviennent des `input_boolean`,
  `counter`, `timer`… acceptés, mais **réduits au maximum**.
- Cas d'usage typique : de petites logiques (voir `exemples/vmc/`, conversion d'un flux Node-RED),
  simples en logigramme et pénibles en déclencheur → condition → action.
- Sémantique : **logigramme « électronique » à exécution parallèle** (circuit combinatoire et
  séquentiel asynchrone) plutôt que scrutation cyclique ordonnée, si l'ordre d'exécution est trop
  difficile à reproduire. C'est le modèle naturel de Home Assistant (tout est instantané).
- Visu dyn indispensable pour déboguer (valeurs en direct sur le schéma).
- Graphique : ne pas repartir de zéro. React Flow (`@xyflow/react` v12, MIT), comme C.A.F.E.
  (FezVrasta/cafe-hass, MIT) et OpenPLC Editor (GPL-3.0 : s'en inspirer sans copier le code).
  C.A.F.E. a été étudié : c'est un éditeur de déclencheurs/conditions/actions (machine à états
  dans un seul run), sans mémoire, front ni ET d'états ; on ne le forke pas, mais on peut reprendre
  sa pile (React 18, zustand + zundo, Radix + Tailwind, `home-assistant-js-websocket`) et sa façon
  de servir l'éditeur dans un panneau Home Assistant installé par HACS.

## Règles de traduction (proposition)

| Bloc | Traduction | Entité créée ? |
|---|---|---|
| ET, OU, NON, OU exclusif, comparaisons, calculs, seuils | une expression de modèle ; les chaînes de blocs sont repliées en une seule expression | non (sauf signal réutilisé) |
| TON / TOF | `delay_on` / `delay_off` d'un `binary_sensor` modèle | non |
| R_TRIG / F_TRIG | déclencheur de modèle (passage faux → vrai) | non |
| SR / RS, compteurs | `input_boolean` / `counter` + automatisation générée (déclencheurs = tous les signaux du set/reset, puis réévaluation avec la priorité) | oui |
| TP | `timer` + automatisation | oui |
| Bobine de sortie | automatisation : le signal change ou Home Assistant démarre → service | — |

Règles de conception :
1. Un front est un **événement** : il ne peut alimenter qu'une entrée événement (S, R, comptage,
   déclenchement d'impulsion), jamais une porte combinatoire. Le compilateur le vérifie.
2. Pas de boucle combinatoire : une boucle doit passer par une mémoire. Le compilateur la détecte.
3. Chaque entrée a une valeur par défaut pour `unknown` / `unavailable`.
4. Redémarrage : les aides gardent leur valeur, les modèles se recalculent, une tempo en cours
   repart de zéro (à documenter et à afficher dans l'éditeur).

Visu dyn : la commande websocket `render_template` de Home Assistant envoie la valeur d'une
expression à chaque changement ; l'éditeur s'abonne à l'expression de chaque liaison, sans
entité intermédiaire.

## Validation

Un interpréteur de référence (Python, pour les tests seulement) et le YAML compilé chargé dans un
vrai Home Assistant de test (`pytest-homeassistant-custom-component`) reçoivent les mêmes séquences
d'entrées et d'horloge : leurs sorties doivent être identiques. `exemples/vmc/test_vmc.py` montre
la technique (il lit les fichiers du dossier donné par la variable `VMC_OUT`, qui doit contenir
`templates/vmc.yaml` et `vmc_automation.yaml` : à adapter) (avancer l'horloge par pas de 1 s avec `freezer.tick` + `async_fire_time_changed`).

## Ordre de travail proposé

1. Format JSON du logigramme et liste des blocs de départ.
2. Compilateur Python dans une intégration Home Assistant (crée les aides, écrit le YAML) ;
   premier cas de test : la VMC.
3. Éditeur React Flow, puis visu dyn.

## Exemple de référence : la VMC (`exemples/vmc/`)

Flux Node-RED d'origine : VMC demandée si la hotte, la salle de bains, un WC ou une douche est
allumé, OU si la température extérieure est entre 18 et 25 °C, ou sous 18 °C de 13h à 15h, ou
au-dessus de 25 °C de 3h à 5h ; ET coût de l'électricité < 0,5 €/kWh. Marche après 2 min de
demande, arrêt après 10 min sans demande. Converti à la main en `vmc.yaml` (un `binary_sensor`
modèle) + `vmc_automation.yaml` ; 34 tests dans un vrai Home Assistant, tous réussis.
Compilé, il deviendrait un seul `binary_sensor` avec `delay_on: 2 min` et `delay_off: 10 min`, plus
une automatisation qui recopie son état sur `fan.vmc`.
