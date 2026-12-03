# Les juges par décile de l'Insee et de la Drees (but 30) — brouillon

**Statut.** Brouillon de préparation, ni commité ni préenregistré. Aucune passe n'a tourné ;
aucun tableau, graphique ou paragraphe de résultats des dossiers n'a été ouvert à dessein.
Le préenregistrement (une D-entrée, commitée et poussée) reprendra ce qui suit, ou le
changera, avant toute passe et avant toute ouverture des figures.

Le `/goal` (BUT.md, but 30) : « Les effets par décile que l'Insee et la Drees publient pour
les mesures de l'année servent de juge à la colonne « qui y gagne », sur les mesures que le
moteur chiffre, préenregistrés de la même façon. »

## 0. L'aveugle : ce qui a été lu, et ce qui a fui

**Lu à dessein, sans valeur.** Les sommaires des éditions de *France, portrait social*
2021 à 2025 (pages HTML de l'Insee) ; pour les trois dossiers de bilan des réformes, les
titres de section, les intitulés des figures et des tableaux, les en-têtes de ligne et de
colonne des tableaux (les noms des mesures, sans aucune cellule), les notes de figure qui
précèdent la « Lecture », et la partie « Sources et méthodes » avec ses « Définitions ». Les
pages sont gardées hors git, dans le répertoire de travail de la session. Aucun PDF n'a été
téléchargé. `reports/verification/grille.json` est lu ; ni `chiffrages_preregistres/`, ni
le reste de `reports/`.

**Ce qui a fui, sans être cherché** (dit ici sans les valeurs, qui ne sont écrites nulle
part dans ce brouillon) :

* le résumé d'un moteur de recherche, appelé une fois pour trouver les pages, a donné
  l'effet moyen de l'ensemble des mesures de 2018, de 2019, de 2022 et de 2023 (en % du
  niveau de vie, et pour 2022 en euros par personne) ;
* une extraction trop large des listes du dossier de 2023 (PFS 2024) a montré deux phrases
  de « Lecture » : l'effet de l'ensemble des mesures sur le dixième le plus aisé, et le
  montant total et le nombre de ménages gagnants de la fin du dégrèvement de la taxe
  d'habitation ;
* une note de la figure 6 du dossier de 2022 (PFS 2023) donne l'effet moyen de l'ensemble
  des prestations exceptionnelles de 2022 et de 2021, en euros par personne ;
* les titres de section, lus comme la consigne le permet, disent où tombe le gain : par
  exemple « les revalorisations anticipées des prestations et la prime exceptionnelle de
  rentrée profitent le plus aux 30 % des personnes les plus modestes » (2022), « les aides
  exceptionnelles versées en 2020 sont davantage ciblées sur les plus modestes que celles de
  2021 » ;
* D-592, lu sur demande, porte le juge de la baisse de l'IR de 2020 décile par décile.

**Ce que cela change.** Aucune fuite ne porte un nombre par décile d'un juge proposé ici.
Mais le titre de section donne la forme qualitative du juge J3 (et, plus faiblement, de J1
et J2), et la note de la figure 6 donne un agrégat qui contient J3 parmi d'autres mesures :
J3 se compte **aveugle avec réserve**, ses pronostics de forme se lisent à part. La taxe
d'habitation n'est pas chiffrable (§ 2) : la fuite qui la concerne ne touche aucun juge.
L'enregistreur ne connaît de mémoire aucune valeur par décile de ces dossiers.

## 1. Les éditions

| édition | mise en ligne | dossier de bilan | mesures | Ines, données |
|---|---|---|---|---|
| PFS 2021 | 25 nov. 2021 | **aucun** (sommaire 5435421) | — | — |
| PFS 2022 | 30 nov. 2022 | 6535299 | 2020 et 2021 | Ines 2021 (juil. 2022), ERFS 2019 |
| PFS 2023 | 23 nov. 2023 | 7666909 | 2022 | Ines 2022, ERFS 2020 |
| PFS 2024 | 21 nov. 2024 | 8242411 | 2023 | Ines 2023, ERFS 2021 |
| PFS 2025 | 18 nov. 2025 | **aucun** (sommaire 8612596) | — | — |

Les identifiants sont ceux de `https://www.insee.fr/fr/statistiques/<id>`. L'édition 2021
n'a pas de bilan (ses dossiers portent sur la crise sanitaire) : les mesures de 2020 sont
évaluées dans l'édition 2022, avec celles de 2021. L'édition 2025 n'en a pas non plus (ses
dossiers portent sur les hauts revenus et les hauts patrimoines, les très hauts salaires,
les professionnelles du social, les horaires atypiques) : **les mesures de 2024 n'ont pas
de juge trouvé**. Une publication à part (Drees, ou une autre collection de l'Insee) reste
à chercher ; la recherche du site de la Drees ne répond pas au conteneur (page dynamique).
L'édition 2020 (4797668, mesures de 2019) est hors de la fenêtre ; D-591 y a pris la prime
d'activité de 2019. L'édition 2024 porte aussi un encadré sur la suppression de la taxe
d'habitation de 2018 à 2023.

Les dossiers sont signés de l'Insee et de la Drees ; le modèle est « Insee-Drees-Cnaf,
modèle Ines ».

## 2. Les mesures évaluées, et ce que le moteur en fait

Le classement : **S**, servie (l'arbre openfisca de l'année porte la mesure, la population
porte son assiette, un miroir de paramètres la retire) ; **C**, code à écrire (la mesure est
dans openfisca hors du revenu disponible du moteur, ou n'est pas dans l'arbre) ; **D**, hors
données ; **H**, hors structure ; **U**, déjà utilisée. « Décile » : la mesure a sa propre
série dans une figure par dixième de niveau de vie.

Aucune n'a aujourd'hui de bouton de `ReformSpec` qui la retire à sa date : le bouton
`indexations` ne sert que 2024 à 2040 (`boutons_programmes.ANNEES_INDEXATION`), et `bmaf`,
`ppa_montant_de_base` ou `ppa_revalorisation_avril` posent un niveau, pas le retrait d'une
révision datée. Les « S » passent donc par un miroir de paramètres écrit dans le script,
comme `juges_passe_b28._miroir_reformed_for` l'a fait pour la prime de 2019 (D-535).

### Les mesures de 2020 et 2021 (PFS 2022, dossier 6535299)

| mesure | décile | moteur | verdict |
|---|---|---|---|
| baisse de l'IR, 2020 | fig. 4 | barème, décote | **U** (D-592, à part) |
| dégrèvement de la TH, 2020 et 2021 | fig. 4 | aucune TH, aucune valeur locative | H, D |
| sous-indexation de PF, PA, AAH, AL, 2020 | fig. 7 | `indexations` dès 2024 | C, D |
| revalorisation de l'Aspa, 2020 | fig. 7 | `aspa` calculée ; arbre daté | **S** (J5) |
| Asi (calcul et revalorisations) | non | invalidité absente | D |
| extension de la garantie jeunes, 2021 | non | `garantie_jeunes` | sans juge |
| aide exceptionnelle de solidarité, 2020 | fig. 6 | `covid19`, daté | **S** (J2) |
| majoration de l'ARS, 2020 | fig. 6 | `ars_maj`, daté | **S** (J1) |
| extinction des aides de 2020, en 2021 | fig. 6 | le miroir de J1 et J2 | dérivée |
| indemnité inflation, 2021 | fig. 6 | variable openfisca hors du RD | C |
| bonus du chèque énergie, 2021 | fig. 6 | `cheque_energie` hors du RD | C |
| fiscalité du tabac, 2020 | fig. 8 | consommation servie en 2024 et 2026 | H |
| exonération de la Pepa, 2021 | encadré | aucune prime dans les données | D |

### Les mesures de 2022 (PFS 2023, dossier 7666909)

| mesure | décile | moteur | verdict |
|---|---|---|---|
| cotisations maladie des indépendants | fig. 5a | règle non codée (D-701) | H |
| dégrèvement de la TH, 2e phase | fig. 5a | aucune TH | H, D |
| ASF relevée de 50 % au 1er novembre | fig. 3a | `montant_asf`, daté | **S** (J4) |
| AAH : abattement forfaitaire du conjoint | fig. 3a | `aah` nulle partout | D |
| revalorisation anticipée au 1er juillet | fig. 3a | révisions du 2022-07-01 | **S** (J3) |
| prime exceptionnelle de rentrée | fig. 3a | variable openfisca hors du RD | C |
| indemnité inflation, 2021 et 2022 | fig. 3a | hors du RD | C |
| chèque énergie, bonus et chèque | fig. 3a | hors du RD | C |
| bourses du secondaire (+4 %) | non | — | sans juge |

La revalorisation anticipée porte, selon la note 1 des figures, sur la prime d'activité, le
RSA, l'AAH, l'Aspa, l'Asi, les allocations familiales, l'ASF, l'AEEH, la prime à la
naissance, l'ARS et les APL. L'AAH, l'Asi et l'AEEH sont nulles dans la population ; les
autres y sont.

### Les mesures de 2023 (PFS 2024, dossier 8242411)

| mesure | décile | moteur | verdict |
|---|---|---|---|
| déconjugalisation de l'AAH | fig. 4 | `aah` nulle | D |
| fin des versements de 2022 (revalorisation) | fig. 4 | miroir daté | dérivée de J3 |
| versements du 1er trimestre 2023 | fig. 4 | miroir daté | non retenue |
| prime de Noël majorée de 35 % (isolés) | fig. 4 | absente de l'arbre | C |
| fin de l'indemnité inflation, de la PER, du chèque | fig. 4 | hors du RD | C |
| fin du dégrèvement de la TH | fig. 5 | aucune TH | H, D |

Les versements du premier trimestre 2023 ne sont pas retenus : le contrefactuel de l'Insee
y suppose « le maintien du versement de cette prime exceptionnelle sur le second semestre
2023 », une convention que le miroir ne sait pas écrire sans un outil de plus, et leur
série dépend du même mécanisme que J3.

**Le compte.** Sur 28 lignes de mesures, 24 ont leur série par décile. Une est déjà
utilisée (U), cinq sont servies (J1 à J5), deux en dérivent ; les autres demandent du code,
des données ou une structure que le moteur n'a pas. Aucune mesure fiscale nouvelle n'est
servie : la seule, l'IR de 2020, est prise.

## 3. La méthode de l'Insee, lue dans « Sources et méthodes »

* **Le modèle.** Ines, statique, sans comportement (ni l'offre de travail, ni la
  consommation, ni le recours ne réagissent à la mesure) ; l'ERFS de l'année N−2, vieillie à
  la structure et aux revenus de l'année : 2019 pour 2021 (environ 50 000 ménages), 2020
  pour 2022 (40 000), 2021 pour 2023 (45 000). Les indicateurs sont des simulations.
* **Le champ.** France métropolitaine, personnes en logement ordinaire ; exclus les ménages
  dont la personne de référence est étudiante et ceux dont le revenu primaire ou le revenu
  disponible élargi est négatif (nul aussi, en 2023).
* **Le revenu.** Le revenu disponible est élargi au chèque énergie et, depuis 2022, aux
  bourses du secondaire. Il retire la taxe d'habitation et l'IFI. Les revenus primaires
  (salaires, pensions, chômage, activité partielle) sont hors du champ : la revalorisation
  des retraites, le Smic, le point d'indice ne sont pas évalués.
* **Le contrefactuel.** La législation de l'année sans les mesures de l'année, **qui garde
  les revalorisations légales** (les barèmes des prestations et de l'IR indexés) et, par
  convention, le maintien des mesures exceptionnelles de l'année d'avant ; une mesure
  ponctuelle non reconduite compte l'année de son extinction. **Pour 2020 et 2021**, les
  deux années sont évaluées contre le même contrefactuel, dans la situation socioéconomique
  de 2021 (revenus, pensions, chômage et activité partielle de 2021).
* **L'effet consolidé.** Une mesure pérenne est comptée pleinement montée en charge, en
  année pleine, quelle que soit sa date ; une mesure exceptionnelle, par ce qu'elle verse
  l'année de sa mise en œuvre. Les revalorisations anticipées de 2022 sont des mesures
  exceptionnelles : seule la part versée en 2022 compte, de juillet à la date habituelle
  (octobre 2022, janvier ou avril 2023 selon la prestation).
* **L'ordre.** L'effet propre d'une mesure dépend de l'ordre d'Ines, fixé par
  l'interdépendance des règles ; l'effet d'ensemble n'en dépend pas.
* **L'unité et les déciles.** « Effet moyen [...] sur le niveau de vie annuel, par dixième
  de niveau de vie », en euros (et pour certaines figures en %) : la variation moyenne du
  niveau de vie (revenu disponible par UC, échelle OCDE modifiée 1 ; 0,5 ; 0,3), sur les
  **personnes** de chaque dixième. Les dixièmes sont ceux du **niveau de vie
  contrefactuel**, avant toutes les mesures évaluées, sur le champ élargi. Les effets sont
  **arrondis à la dizaine d'euros** (« en raison des arrondis à la dizaine, la somme des
  effets des mesures n'est pas égale au total »).

## 4. Ce que le moteur sort, et ce qui en diffère

* `population.aggregate.aggregate` range et pondère les déciles **par ménage**, et sort
  l'écart moyen de revenu disponible par ménage : ce n'est pas l'indicateur de l'Insee, il
  ne sert pas ici.
* `scripts/juges_pouvoir_b29.py`, `mesurer` : le gain de niveau de vie (revenu disponible
  par UC) pondéré **personne**, les déciles de personnes **rangés sans la mesure**, le gain
  moyen par décile, les parts, le décile au gain le plus haut. C'est l'indicateur de
  l'Insee, au champ près. La partie « cellules » (le jumeau) n'est pas jugée ici.
* `jumeau/gagnants.py` répartit le choc d'un décile entre ses cellules au prorata des
  ménages : le jumeau ne voit pas où tombe le gain dans un décile (D-591). Le juge porte sur
  le choc statique de la passe, ce que la colonne « qui y gagne » montre.
* **Les écarts de champ, dits sur chaque cas** : la population couvre la métropole et les
  DOM (`hh_metrodom`), l'Insee la métropole ; le moteur n'exclut ni les ménages à personne
  de référence étudiante ni les revenus négatifs ; son revenu disponible n'a ni le chèque
  énergie ni les bourses (les rangs en bougent un peu dans le bas) ; la prime d'activité et
  le RSA sont servis en espérance (D-363), et la lecture de la méthode ne dit pas comment
  Ines traite le non-recours ; l'AAH, l'Asi et l'AEEH sont nulles.

## 5. Les juges proposés

### Ce qui vaut pour tous

**L'indicateur noté.** Pour chaque juge, sur les dix dixièmes de niveau de vie
contrefactuel (personnes, rang sans la mesure) : l'effet moyen en euros par personne et par
an sur le niveau de vie, comparé à la série de la mesure dans la figure nommée ; et l'effet
moyen de l'ensemble (« Ensemble »). Les euros sont ceux de l'année que la figure dit (à lire
dans sa note au moment de l'ouverture, sans changer la tolérance). L'effet en % du niveau de
vie, quand la figure le donne, est rapporté, non noté.

**Les grandeurs et leurs tolérances, et pourquoi.**

| grandeur | tolérance | raison |
|---|---|---|
| G1, effet moyen de l'ensemble | ±30 %, au moins 5 € | D-591 ; la structure de 2024 |
| G2, chaque décile | max(10 €, 35 % du juge du décile) | arrondi, bruit, D-592 |
| G3, parts de D1–D3, D4–D7, D8–D10 | ±10 points chacune | forme, D-591 élargi |
| G4, décile au gain le plus haut | ±1 décile | D-591 |

* **G1 à ±30 %**, comme D-591 : la population a la structure de 2024, Ines ses propres
  revenus. La grille ne tient pas les prestations mieux que cela : les allocations
  familiales à −18 %, les aides au logement à −11 %, la prime d'activité et le RSA servis
  à +3,5 % (`grille.json`, `loi`, sur 2022 à 2024 ; aucune ligne en 2020 ni en 2021).
  Le plancher de 5 € est la moitié de l'arrondi de l'Insee.
* **G2.** Le plancher de 10 € couvre l'arrondi à la dizaine (±5 €) et le bruit de 20 000
  ménages dans un décile où peu de ménages touchent la mesure ; 35 % ajoute à la marge de G1
  le déplacement d'un décile à l'autre. À ces bornes, les dix déciles de l'IR de 2020
  (D-592, noté à part) tenaient : c'est la seule mesure par décile que le projet ait jamais
  comparée, et la tolérance n'est pas réglée plus près d'elle. **Le juge tient sur G2 si
  sept déciles sur dix y sont.**
* **G3 à ±10 points.** D-591 tenait la part du bas à 5 points pour un impôt qui n'y donne
  presque rien ; une prestation y met l'essentiel de son effet, et la prime de 2019 tombait
  dans le modèle « un à deux déciles trop haut » (D-536, D-592). La part du milieu est
  ajoutée, parce que c'est là qu'un décalage d'un décile se voit.
* **G4 à un décile**, comme D-591.
* **Le verdict d'un juge** : il tient si G1, G2 et G4 tiennent, et les trois parts de G3.
  Chaque grandeur est rapportée, tenue ou non. Aucune n'est retouchée après le premier
  calcul ; un juge manqué reste écrit.

**La construction commune.** 20 000 ménages, détachés, une passe à la fois ; le miroir : la
loi de l'année (la passe de référence) contre la même loi, la mesure retirée (la réforme),
gain = référence − réforme, comme `juges_pouvoir_b29.py`. La population de 2024 ramenée à
l'année par `insee_constate` (D-360), sa structure gardée ; ménages gardés hors git. Le
champ de l'Insee appliqué aux deux passes (§ 6, outil 2). Le nombre noté est le servi
(recours en espérance) ; le droit est rapporté à côté.

### J1 — La majoration exceptionnelle de l'ARS, 2020 (PFS 2022, fig. 6)

* **Construction.** L'arbre de 2020, où `ars_maj.taux_majoration_exceptionnelle` est daté
  du 2020-08-06 (décret n° 2020-985) ; la réforme le remet à zéro. La population ramenée à
  **2021**, la situation socioéconomique que l'Insee retient pour les mesures de 2020 ;
  l'alternative (2020 sur 2020) est rapportée, non notée. Les plafonds de l'ARS sont ceux de
  2020.
* **Pronostic.** Un montant par enfant de 6 à 18 ans sous un plafond de ressources : le gain
  est dans la moitié basse, nul en haut. G1 sous le juge de 10 à 20 % (les allocations
  familiales sont à −18 % dans la grille, signe d'enfants ou de familles en moins) : dans.
  G4 en D2 ou D3 ; D8–D10 près de zéro ; G3 dans. Risque : le plafond, lu sur les revenus
  de N−2 que la population ne porte pas, déplace la frontière d'un décile.

### J2 — L'aide exceptionnelle de solidarité, 2020 (PFS 2022, fig. 6)

* **Construction.** L'arbre de 2020, où `covid19.aide_exceptionnelle_famille` (base,
  par enfant, base des jeunes) est daté de mai, juin, octobre et novembre 2020 ; la réforme
  met ces montants à zéro. La population ramenée à 2021, comme J1. **Condition** : la
  formule des aides au logement de 2018, lue en 2020, est corrigée d'abord (D-703) ; sans
  cela, le juge n'est pas enregistré.
* **Pronostic.** Une aide aux foyers au RSA, à l'ASS et aux aides au logement avec enfants :
  au tout bas. G1 sous le juge de 20 à 35 % (l'ASS est probablement nulle dans la
  population, à vérifier ; les aides au logement à −11 %) : à la limite, plutôt hors. G4 en
  D1 au juge ; le modèle en D1 ou D2 (le décalage de D-536). G3 : D1–D3 sous le juge de 5 à
  15 points, à la limite.

### J3 — La revalorisation anticipée du 1er juillet 2022 (PFS 2023, fig. 3a)

Aveugle avec réserve (§ 0).

* **Construction.** L'arbre de 2022, qui porte les révisions du 2022-07-01 (loi
  n° 2022-1158, art. 9) : la prime d'activité, le RSA, la BMAF (et avec elle les
  allocations familiales, l'ASF, l'ARS, la prime à la naissance), l'Aspa, les APL. La
  réforme retire chaque révision de juillet jusqu'à la date habituelle : décembre 2022 pour
  la prime, le RSA et la BMAF (prochaine révision en avril 2023), pour l'Aspa (janvier),
  septembre 2022 pour les APL (octobre). Le calcul mensuel du moteur (`calculate_add`)
  compte alors la seule part versée en 2022, comme l'Insee. La révision de l'ASF du
  1er novembre reste dans les deux passes. La population ramenée à 2022.
* **L'écart de champ.** L'AAH, l'Asi et l'AEEH sont dans la mesure de l'Insee et nulles dans
  la population : le modèle manque d'une part de l'effet, surtout dans le bas et le milieu
  bas. C'est dit, non corrigé.
* **Pronostic.** G1 sous le juge de 15 à 30 % (l'AAH et l'AEEH manquent, les allocations
  familiales à −18 %, les aides au logement à −11 %, la prime et le RSA à +3,5 %) : dans de
  peu. G4 : un décile au-dessus du juge. G3 : D1–D3 sous le juge de 5 à 10 points ; D8–D10
  petit, porté par les allocations familiales. G2 : sept déciles de justesse.

### J4 — L'ASF relevée de 50 % au 1er novembre 2022 (PFS 2023, fig. 3a)

* **Construction.** Une mesure pérenne, comptée en année pleine (l'effet consolidé) :
  l'arbre de 2022, les taux de `asf.montant_asf` (orphelin assimilé, un et deux parents)
  posés à leur valeur du 2022-11-01 sur toute l'année dans la passe de référence, à leur
  valeur d'avant dans la réforme ; l'ASF comptée dans les ressources du RSA et de la prime
  suit le même traitement s'il est daté, à vérifier dans l'arbre. La population ramenée à
  2022.
* **Pronostic.** Une prestation des parents isolés sans pension alimentaire : surtout D1 à
  D4. G1, sens inconnu : la population porte les familles monoparentales, pas le défaut de
  pension, et aucune ligne de la grille ne tient l'ASF. Dans, de peu. G4 en D1 ou D2 ; G3
  dans. Un contrôle hors juge (le montant d'ASF versé, Cnaf) est rapporté à côté.

### J5 — La revalorisation exceptionnelle de l'Aspa, 2020 (PFS 2022, fig. 7)

* **Construction.** L'arbre de 2020 : le montant maximal et le plafond de ressources de
  l'Aspa, personnes seules et couples, ramenés au 2020-01-01 à leur valeur de 2019
  revalorisée comme la loi l'aurait fait (le taux légal, lu dans le texte, pas dans le
  dossier) ; le montant et le plafond bougent ensemble, comme
  `boutons_programmes._CHEMINS["minimum_vieillesse"]`. La population ramenée à 2021.
* **Pronostic.** Les retraités au minimum : D1 et D2. G1 sous le juge (le recours à l'Aspa
  n'est pas modélisé, et aucune ligne de la grille ne tient l'Aspa) ; sens et ampleur
  incertains : hors, de peu, plus probable que dans. G4 en D1 ou D2 ; G3 dans. Un contrôle
  hors juge (les allocataires du minimum vieillesse, Drees) est rapporté à côté.

### Ce qui n'est pas proposé

La baisse de l'IR de 2020 est déjà notée à part (D-592) ; la refaire avec le contrefactuel
de 2021 serait une révision. Les autres mesures demandent du code (C), des données (D) ou
une structure (H) que le moteur n'a pas ; aucune mesure de 2024 n'a de juge trouvé.

## 6. Les outils manquants (décrits, non écrits)

1. **Le miroir daté.** Une surcharge de paramètres openfisca par chemin et par plage de
   dates (« la valeur d'avant la révision du 2022-07-01, jusqu'au 2022-12-31 » ; « zéro du
   2020-05-01 au 2020-12-31 » ; « telle valeur toute l'année »), passée au runner pour la
   passe de réforme seule. C'est la généralisation de
   `juges_passe_b28._miroir_reformed_for`,
   pour J1 à J5 ; ou un bouton de `ReformSpec` qui la porte, si l'API doit la servir. Un
   test tient, sur un ménage à la main, la prime d'activité de 2022 avec et sans la révision
   de juillet.
2. **Le champ de l'Insee.** Un filtre appliqué aux deux passes, les poids gardés : les
   ménages de métropole, sans personne de référence étudiante (à dériver de la personne de
   référence de l'enquête et de `etudiant_superieur`), au revenu primaire et au revenu
   disponible positifs. Le champ complet est rapporté à côté.
3. **L'indicateur.** `mesurer` de `juges_pouvoir_b29.py`, sans les cellules, avec les parts
   par groupe (D1–D3, D4–D7, D8–D10) et l'effet en % du niveau de vie moyen du décile ; dans
   un script `juges_deciles_b30.py` (`<juge>_passe` et `rapport`), et un verdict codé avant
   l'ouverture des figures, comme `relais/pouvoir/verdict.py` au but 29.
4. **Les prestations de 2020.** La correction de la formule des aides au logement de 2018
   lue en 2020 (D-703), avant J2 ; vérifier que l'ASS, l'Aspa et l'ARS de 2020 se calculent
   sur la population ramenée (les ressources de N−2 qu'elles lisent).
5. **Les contrôles hors juge.** Aucune ligne de la grille ne tient l'ARS, l'ASF, l'Aspa ou
   l'aide de solidarité, ni aucune année avant 2022 : un montant versé ou un nombre
   d'allocataires publié (Cnaf, Drees, comptes de la sécurité sociale), trouvé et manifesté
   avant la passe, rapporté à côté de chaque juge, sans condition sur sa note.
6. **Pour les mesures « C ».** Porter dans le revenu disponible du moteur l'indemnité
   inflation, la prime exceptionnelle de rentrée et le chèque énergie, que l'arbre calcule
   déjà (`prestations/aides_exceptionnelles`, `prestations/cheque_energie.py`) ; écrire la
   majoration de 35 % de la prime de Noël des isolés de 2023, absente de l'arbre ; ouvrir le
   bouton `indexations` à 2020 pour la sous-indexation de 2020, avec le taux légal lu dans
   la LFSS 2020. L'indemnité inflation lit des revenus mensuels d'octobre 2021 que la
   population annuelle ne porte pas : une approximation, à dire. Le chèque énergie demande
   aussi d'élargir le revenu disponible comme l'Insee.
7. **Les mesures de 2024.** Trouver où l'Insee ou la Drees les ont évaluées, s'ils l'ont
   fait, avant de conclure qu'elles n'ont pas de juge.

## 7. Ce qui reste à décider

* Le millésime de la population pour les mesures de 2020 : 2021, comme l'Insee (proposé),
  ou 2020, comme D-591 pour l'IR.
* Si J2 attend la correction des aides au logement de 2020, ou s'il est enregistré avec elle
  comme condition.
* Si le verdict exige les quatre grandeurs (proposé), ou G1 et G2 seules.
* Le statut de J3, aveugle avec réserve, ou noté à part à cause du titre de section.
