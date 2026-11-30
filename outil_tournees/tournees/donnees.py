"""Données de test de l'annexe + coordonnées des principales villes françaises."""
import pandas as pd

# Coordonnées (lat, lon) — utilisées hors-ligne, sans appel d'API
VILLES = {
    "Paris": (48.8566, 2.3522), "Lyon": (45.7640, 4.8357),
    "Marseille": (43.2965, 5.3698), "Toulouse": (43.6047, 1.4442),
    "Bordeaux": (44.8378, -0.5792), "Nantes": (47.2184, -1.5536),
    "Strasbourg": (48.5734, 7.7521), "Lille": (50.6292, 3.0573),
    "Nice": (43.7102, 7.2620), "Montpellier": (43.6108, 3.8767),
    "Rennes": (48.1173, -1.6778), "Reims": (49.2583, 4.0317),
    "Le Havre": (49.4944, 0.1079), "Saint-Étienne": (45.4397, 4.3872),
    "Toulon": (43.1242, 5.9280), "Grenoble": (45.1885, 5.7245),
    "Dijon": (47.3220, 5.0415), "Angers": (47.4784, -0.5632),
    "Nîmes": (43.8367, 4.3601), "Clermont-Ferrand": (45.7772, 3.0870),
    "Le Mans": (48.0061, 0.1996), "Aix-en-Provence": (43.5297, 5.4474),
    "Brest": (48.3904, -4.4861), "Tours": (47.3941, 0.6848),
    "Amiens": (49.8941, 2.2958), "Limoges": (45.8336, 1.2611),
    "Annecy": (45.8992, 6.1294), "Perpignan": (42.6887, 2.8948),
    "Metz": (49.1193, 6.1757), "Besançon": (47.2378, 6.0241),
    "Orléans": (47.9030, 1.9093), "Rouen": (49.4432, 1.0999),
    "Caen": (49.1829, -0.3707), "Nancy": (48.6921, 6.1844),
    "Mulhouse": (47.7508, 7.3359), "Poitiers": (46.5802, 0.3404),
    "Pau": (43.2951, -0.3708), "La Rochelle": (46.1603, -1.1511),
    "Bayonne": (43.4929, -1.4748), "Valence": (44.9334, 4.8924),
    "Avignon": (43.9493, 4.8055), "Chambéry": (45.5646, 5.9178),
}

# --- Annexe : entrepôt central = Lyon -------------------------------------- #
DEPOT_ANNEXE = "Lyon"

DEMANDES_ANNEXE = {           # palettes / jour
    "Marseille": 2500, "Toulouse": 5000, "Bordeaux": 1250,
    "Nantes": 10000, "Strasbourg": 1250, "Lille": 5000,
}

# Matrice triangulaire supérieure de l'annexe (km routiers)
_ORDRE = ["Lyon", "Marseille", "Toulouse", "Bordeaux", "Nantes", "Strasbourg", "Lille"]
_TRIANGLE = {
    "Lyon":       [306, 527, 461, 666, 497, 683],
    "Marseille":  [395, 594, 752, 840, 1040],
    "Toulouse":   [244, 584, 821, 833],
    "Bordeaux":   [336, 900, 780],
    "Nantes":     [820, 590],
    "Strasbourg": [500],
}

# Capacité qui reproduit les 3 tournées de la carte de l'annexe
# (toute valeur entre 11 250 et 13 749 palettes donne le même résultat)
CAPACITE_ANNEXE = 12000


def matrice_annexe() -> pd.DataFrame:
    m = pd.DataFrame(0.0, index=_ORDRE, columns=_ORDRE)
    for i, ligne in _TRIANGLE.items():
        k = _ORDRE.index(i)
        for j, v in zip(_ORDRE[k + 1:], ligne):
            m.loc[i, j] = m.loc[j, i] = float(v)
    return m


def clients_annexe() -> pd.DataFrame:
    return pd.DataFrame([
        {"Client": c, "Latitude": VILLES[c][0], "Longitude": VILLES[c][1], "Demande": q}
        for c, q in DEMANDES_ANNEXE.items()
    ])
