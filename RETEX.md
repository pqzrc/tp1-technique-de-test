# Retour d'expérience

## Ce qui a bien marché

Le dessin qui m'a le plus aidé, c'est le carré. Je sais à la main qu'il faut
obtenir deux triangles. Par contre, je peux tracer la diagonale dans les deux
sens. Mon test accepte les deux dessins : il ne signale pas une erreur juste
parce que le programme n'a pas choisi la même diagonale que moi.

J'ai aussi testé le service quand il ne peut pas récupérer les points. Dans le
test, je simule une panne du PointSetManager. Le client doit recevoir une erreur
503, pas une réponse qui dit que tout s'est bien passé avec zéro triangle.

## Là où je me suis compliqué la vie

J'ai utilisé un LLM tout au long du TP, aussi bien pour écrire les tests que
pour écrire le code du service. Pour les tests, je lui indiquais ce que je
voulais vérifier et il me proposait aussi des cas auxquels je n'avais pas
pensé. Par contre, en suivant ses propositions pour le calcul des triangles,
je ne me suis pas rendu compte tout de suite que j'allais plus loin que ce que
demandait le sujet.

J'ai essayé de comprendre ces ajouts, sans toujours y arriver. Par exemple,
je comprenais ce que faisait le test sur les cercles : il vérifiait qu'aucun
autre point ne se trouvait à l'intérieur du cercle qui passe par les trois
sommets d'un triangle. Ce que je n'arrivais pas à expliquer, c'était pourquoi
j'avais besoin de ce test. En fait, il servait à vérifier une règle en plus
pour choisir les diagonales, alors que le sujet demandait un découpage correct,
pas une diagonale en particulier.

J'ai donc repris le calcul sans cette règle. Avec cette version, je comprends
mieux chaque étape et je sais quelle erreur je cherche dans mes tests. Par
exemple, quand un point tombe sur la diagonale d'un carré, il faut découper
les deux triangles qui la touchent. Si le code n'en découpe qu'un, je sais
pourquoi le résultat est faux.

À l'inverse, mon ancien test sur 1 000 points vérifiait seulement que le résultat
était une liste. Même `[]` aurait marché. Maintenant, je vérifie notamment que
chacun des 1 000 points apparaît dans le résultat. Et pour mesurer les temps,
je sépare le calcul des triangles de la lecture et de l'écriture des octets.

## Ce que je ferais autrement

Mon plan initial distinguait bien le calcul, les échanges de données et les
pannes. Je garderais cette séparation. Par contre, il listait beaucoup de cas
alors que certaines réponses restaient à décider. Par exemple, si trois points
sont sur la même droite, est-ce une erreur ou simplement une liste vide ?
Dans la version finale, c'est une liste vide, et le test le dit en une ligne.

Si je recommençais, je dessinerais d'abord quelques entrées avec le résultat
attendu. J'ajouterais ensuite un cas pour chaque problème différent : un point
sur une diagonale, un message incomplet, un service qui ne répond pas. Ça
m'aide plus que de viser un grand nombre de tests ou un pourcentage.
