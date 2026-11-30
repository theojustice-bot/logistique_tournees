# Scénario de la vidéo de démonstration (≈ 4 min)

Enregistrer l'écran avec OBS ou la Xbox Game Bar (Win + Alt + R). Lancer l'appli avant.

| Temps | À l'écran | À dire |
|---|---|---|
| 0:00 | Page d'accueil | « Voici notre outil d'aide à la décision pour organiser les tournées de livraison, développé en Python avec Streamlit et Folium. » |
| 0:15 | Onglet *Entrepôt & clients* | « On définit l'entrepôt central, ici Lyon, point de départ et de retour. Les clients sont listés avec leurs coordonnées et la quantité livrée chaque jour, en palettes. » |
| 0:40 | Taper « Grenoble », 3 000, *Ajouter* | « On peut ajouter un client simplement par son nom ou son adresse : il est géolocalisé automatiquement. » |
| 1:00 | Onglet *Distances* | « La matrice des distances routières peut être saisie à la main… » Montrer la ligne Grenoble vide, cliquer *Calculer via l'API OSRM*. « … ou calculée automatiquement via une API de calcul d'itinéraire. Seules les cases manquantes sont complétées. » |
| 1:30 | Sidebar : *Charger les données de l'annexe* | « Revenons aux données de test de l'énoncé. La capacité d'un camion est fixée à 12 000 palettes. » |
| 1:45 | Onglet *Détail du calcul* | « L'algorithme utilisé est la méthode des écartements vue en cours. On calcule E(A,B) = d(O,A) + d(O,B) − d(A,B), on les trie par ordre décroissant, puis on remplit les camions. Le journal explique chaque décision : Bordeaux–Nantes accepté, Nantes–Lille refusé car 16 250 palettes dépassent la capacité… » |
| 2:30 | Onglet *Tournées optimales* | « On obtient 3 tournées, chacune d'une couleur différente : 4 371 km au total contre 6 280 km en livraisons directes, soit 30 % de kilomètres en moins. » Survoler une tournée (infobulle). |
| 3:00 | Cocher *Tracé routier réel* | « La carte peut aussi afficher le vrai tracé routier. » |
| 3:15 | Capacité → 8 000 | « Si la capacité change, tout est recalculé instantanément : Nantes, qui demande 10 000 palettes, reçoit un camion plein dédié. » |
| 3:40 | Boutons d'export | « Les tournées s'exportent en CSV, la carte en HTML, et le scénario complet en JSON pour le recharger plus tard. Merci. » |
