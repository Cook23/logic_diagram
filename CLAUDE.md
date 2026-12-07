# logic_diagram — notes pour les sessions Claude

Éditeur graphique de logigrammes (style automate) et **compilateur déterministe** qui produit
des automatisations Home Assistant natives en YAML. Lire d'abord `CAHIER_DES_CHARGES.md`.
L'utilisateur écrit en français : lui répondre en français.

Consignes reprises des projets du même auteur (`Cook23/lowpass_dt`,
`Cook23/history-explorer-card`), fixées par l'utilisateur, non négociables.

## Le produit — décidé par l'utilisateur

- Le sujet est **le compilateur** : un logigramme quelconque → YAML. La VMC (`exemples/vmc/`)
  est un cas de test, pas le produit : ne pas travailler « sur la VMC » à la place du compilateur.
- YAML natif et propre : des déclencheurs (événements) et des conditions. Une porte ET se code
  avec ses entrées en déclencheurs et en conditions.
- Pas de polling.
- Pas de set/reset pour mémoriser un état et faire de la logique booléenne dessus : quasiment
  aucun set/reset dans le YAML généré.

## Comment travailler

- **Coder ce qui est demandé, exactement.** Un problème détecté, une correction à faire, un cas
  que la consigne ne couvre pas : le dire et demander avant de le coder, même si cela semble
  évident.
- **Les mots ont un sens.** Lire les mots de l'utilisateur tels qu'ils sont, avec leurs nuances :
  une possibilité n'est pas une obligation, un exemple n'est pas une règle, une orientation n'est
  pas un mandat à pousser à l'extrême. Faire ce qui est demandé, à l'échelle demandée ; échelle
  floue : demander. Ne pas durcir en absolus (« jamais », « toujours ») ce que l'utilisateur
  n'a pas dit ainsi.
- **Consigne floue** : la reformuler et attendre la réponse, sans interpréter. **Consigne trop
  résumée** pour être codée : le dire et demander le détail.
- **Lire le code avant de demander.** Une question à laquelle le code répond n'est pas posée ;
  seul le choix de l'utilisateur est demandé. **Un nom ne prouve rien** : lire le code d'une
  fonction avant d'en conclure quoi que ce soit.
- **Une question ou un doute de l'utilisateur** (« pourquoi », « qui a demandé ça »), ou une
  interruption : y répondre d'abord, puis s'arrêter — ni code, ni test, ni commit avant la
  consigne suivante.
- **Un « pourquoi » reçoit la vraie raison**, pas une justification construite après coup. S'il
  n'y en avait pas (ajout irréfléchi, erreur), le dire. Une justification démontrée fausse : dire
  qu'elle était fausse, sans en défendre une autre.
- **Après une interruption**, vérifier ce qui a été interrompu et le nettoyer ou le terminer
  (fichier écrit à moitié, fichier de test laissé dans le dépôt, processus encore actif).
- **Ce que l'utilisateur observe est un fait**, pas une hypothèse. Une observation qui contredit
  l'idée de Claude : l'idée est fausse jusqu'à preuve du contraire. « Ça n'a rien à voir », dit
  une fois : abandonner cette piste. L'utilisateur peut se tromper aussi : le dire clairement,
  avec le fait qui le contredit, et le laisser décider.
- **Un texte écrit au nom de l'utilisateur** (rapport de bug, notes de version, commentaire) :
  construit à partir de ses propres mots ; ce qui ne peut lui être rattaché est retiré ou présenté
  comme venant de Claude.

## Standard, pas de cas particulier

- Chaque bloc, option, valeur par défaut fonctionne **comme les autres de son espèce** : même
  stockage, mêmes règles, même chemin de code. Un document aussi : une ligne ajoutée prend la
  forme de ses voisines.
- **Une exception doit être acceptée par l'utilisateur, après avoir été prévenu** qu'il s'agit
  d'un cas particulier et de la règle qu'elle enfreint. Une exception acceptée est écrite ici,
  avec la raison de l'utilisateur, et commentée dans le code avec la même raison.
- **Pas de rustine pour un cas particulier.** Un cas particulier qui ressemble à un problème est
  signalé et décidé avec l'utilisateur. Un code propre et une architecture propre passent avant
  tout autre objectif.
- **Un exemple est un symptôme.** Un exemple donné par l'utilisateur n'est pas la chose à
  corriger : chercher la cause générale, l'expliquer, proposer la règle générale ; l'exemple
  vérifie seulement que la règle tient.
- **La logique est le gâteau, les tests la cerise.** Un test ne valide pas une logique : le
  raisonnement le fait, vérifié sur tous les cas que la règle couvre.

## Tests

- La suite complète : seulement quand l'utilisateur dit que les modifications sont terminées, ou
  le demande. Pendant les modifications : tests ciblés.
- **Un test en échec n'est jamais « réparé » par une rustine.** Avant toute correction, écrire et
  montrer à l'utilisateur : 1. l'état qui l'a fait échouer ; 2. pourquoi cet état existe ; 3. quelle
  règle générale est fausse ou manquante. Pas de réponse au 2 : pas de correction, chercher encore.
- Chaque vrai échec (faute du code) : chercher les cas similaires ailleurs dans le code et les
  signaler, avant ou avec la correction.

## Branches, versions, documents

- Une ligne maintenue : `v0.1-dev` (branche par défaut du dépôt). Branche de travail pour les
  pull requests : `claude/v0.1-dev-port` (depuis `v0.1-dev`), toujours celle-là, quel que soit le
  nom donné à une session ; remise sur sa ligne après chaque merge. Rien n'est fusionné sans que
  l'utilisateur le demande.
- **La branche de travail est le dossier de travail** : chaque modification est commitée et
  poussée sur la branche de travail aussitôt, sans demander. Jamais sans demande : une PR, un
  merge, un commit ou un push ailleurs que sur la branche de travail.
- **Une release publie les fichiers fusionnés tels quels** : chaque merge doit être publiable
  (numéro de version, CHANGELOG, docs définitifs ; pas de numéro de build, pas de `[Unreleased]`).
- **Numéro de version = dernière release + 1** (vérifié sur GitHub avant chaque merge, en sautant
  les versions mortes : un tag sans release ; la voir sans que l'utilisateur l'ait signalé : lui
  demander). Un numéro publié n'est jamais réutilisé. Un merge qui ne touche que les fichiers de
  Claude (`CLAUDE.md`) garde la version.
- **Numéros de build** (`0.1.0b1`, `b2`…) : seulement sur la branche de travail et dans les
  discussions ; retirés avant le merge. Un build = un commit poussé ; la table build ↔ commit est
  donnée à l'utilisateur.
- **Un README n'est pas un changelog.** README : comment utiliser le produit tel qu'il est, sans
  historique de versions (sauf la section « Version highlights » : une ligne par fonctionnalité
  importante, à la version où elle est devenue utilisable). CHANGELOG : tout ce que le code fait
  différemment, version par version, section au numéro de version (`## v0.1.0`), sans les mises à
  jour de la doc.

## Temps

- Horodatages en UTC, gardés en UTC le plus près possible de l'affichage.
- Home Assistant est la source de vérité pour l'heure.
