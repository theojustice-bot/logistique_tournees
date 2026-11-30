# Outil d'aide à la décision — organisation des tournées logistiques
*A4.7 – Projet RO / Supply Chain*

Application **Python / Streamlit / Folium** qui calcule les tournées de livraison
au départ d'un entrepôt central par la **méthode des écartements** (Clarke & Wright,
appelée « algorithme de Kruskal » dans le cours), puis les affiche sur une carte,
une couleur par tournée.

## Installation et lancement

```bash
pip install -r requirements.txt
streamlit run app.py
```
Sous Windows, double-cliquer sur `lancer.bat`. L'application s'ouvre dans le navigateur
(http://localhost:8501) avec les **données de test de l'annexe** préchargées.

## Fonctionnalités (cahier des charges)

| Exigence de l'énoncé | Où dans l'outil |
|---|---|
| Définir l'entrepôt central | Onglet *Entrepôt & clients* : nom + coordonnées, bouton 📍 *Localiser* |
| Ajouter les clients et leur localisation | Formulaire *Ajouter* (ville ou adresse, géocodage automatique) + tableau modifiable |
| Distances routières (manuelles ou via API) | Onglet *Distances* : saisie dans la matrice, **API OSRM** (distances routières réelles), ou estimation vol d'oiseau × coefficient ; import / export CSV-Excel |
| Tonnage ou palettes livrés par jour | Colonne *Demande* ; unité palettes / tonnes dans la barre latérale |
| Capacité des camions | Barre latérale |
| Carte des tournées optimales, une couleur par tournée | Onglet *Tournées optimales* (Folium) + export HTML / CSV |

En plus : journal pas à pas de l'algorithme (comme dans le cours : *« Non ! déjà dans
une tournée »*, *« Dépassement de capacité »*), matrice des écartements, amélioration
2-opt de l'ordre de visite, gestion des clients dont la demande dépasse la capacité d'un
camion (camions pleins dédiés), tracé routier réel sur la carte, arbre couvrant minimal
(Kruskal), sauvegarde / chargement d'un scénario complet en JSON.

## Méthode

1. Écartements : `E(A, B) = d(O, A) + d(O, B) - d(A, B)` (O = entrepôt).
2. Tri par ordre décroissant.
3. Pour chaque écartement, on relie A et B si : ils sont dans deux tournées différentes,
   chacun est à une extrémité de sa tournée (relié directement à l'entrepôt), et la
   charge totale ne dépasse pas la capacité du camion.
4. Les clients restés seuls sont livrés en aller-retour direct.

## Résultat sur les données de l'annexe (entrepôt Lyon, camion 12 000 palettes)

| Tournée | Charge | Distance |
|---|---|---|
| Lyon → Bordeaux → Nantes → Lyon | 11 250 | 1 463 km |
| Lyon → Marseille → Toulouse → Lyon | 7 500 | 1 228 km |
| Lyon → Strasbourg → Lille → Lyon | 6 250 | 1 680 km |
| **Total** | | **4 371 km** (contre 6 280 km en livraisons directes, soit −30 %) |

On retrouve exactement les 3 tournées de la carte de l'annexe. L'annexe ne donne pas la
capacité : toute valeur entre 11 250 et 13 749 palettes conduit à ce résultat.

## Tests

```bash
python -m pytest
```
Vérifie les 15 écartements de l'annexe, les 3 tournées, l'exemple O-A-B-C-D du cours
(tournées OADO, OBO, OCO) et l'arbre de Kruskal.

## Structure

```
app.py                  interface Streamlit
tournees/solver.py      méthode des écartements, 2-opt, Kruskal
tournees/donnees.py     données de l'annexe, coordonnées des villes
tournees/geo.py         géocodage (Nominatim) et distances routières (OSRM)
tournees/carte.py       carte Folium
tests/test_solver.py    tests unitaires
```
Les API Nominatim et OSRM sont gratuites et sans clé, mais demandent une connexion
internet ; sans connexion, la saisie manuelle et l'estimation à vol d'oiseau fonctionnent.
