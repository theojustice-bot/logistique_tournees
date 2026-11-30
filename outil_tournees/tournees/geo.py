"""Géocodage (Nominatim) et distances routières (OSRM) — API gratuites, sans clé."""
from __future__ import annotations

import math

import pandas as pd
import requests

UA = {"User-Agent": "ICAM-Projet-RO-Tournees/1.0 (projet etudiant)"}
OSRM = "https://router.project-osrm.org"


def geocoder(adresse: str) -> tuple[float, float] | None:
    """Adresse ou ville -> (lat, lon) via OpenStreetMap Nominatim."""
    r = requests.get(
        "https://nominatim.openstreetmap.org/search",
        params={"q": adresse, "format": "json", "limit": 1},
        headers=UA, timeout=10,
    )
    r.raise_for_status()
    js = r.json()
    if not js:
        return None
    return float(js[0]["lat"]), float(js[0]["lon"])


def haversine(p1, p2) -> float:
    """Distance à vol d'oiseau en km."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*p1, *p2))
    a = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(a))


def matrice_vol_oiseau(coords: dict[str, tuple], coef: float = 1.3) -> pd.DataFrame:
    """Estimation routière = vol d'oiseau × coefficient de détour (≈1,3 en France)."""
    noms = list(coords)
    m = pd.DataFrame(0.0, index=noms, columns=noms)
    for a in noms:
        for b in noms:
            if a != b:
                m.loc[a, b] = round(haversine(coords[a], coords[b]) * coef)
    return m


def matrice_osrm(coords: dict[str, tuple]) -> pd.DataFrame:
    """Distances routières réelles (km) via l'API OSRM /table."""
    noms = list(coords)
    pts = ";".join(f"{coords[n][1]},{coords[n][0]}" for n in noms)
    r = requests.get(f"{OSRM}/table/v1/driving/{pts}",
                     params={"annotations": "distance"}, headers=UA, timeout=30)
    r.raise_for_status()
    js = r.json()
    if js.get("code") != "Ok":
        raise RuntimeError(js.get("message", "Erreur OSRM"))
    m = pd.DataFrame(js["distances"], index=noms, columns=noms) / 1000
    m = ((m + m.T) / 2).round()       # symétrisation (aller ≠ retour sur route)
    return m


def trace_routier(points: list[tuple]) -> list[tuple] | None:
    """Géométrie routière réelle d'un itinéraire (pour la carte)."""
    pts = ";".join(f"{lon},{lat}" for lat, lon in points)
    try:
        r = requests.get(f"{OSRM}/route/v1/driving/{pts}",
                         params={"overview": "full", "geometries": "geojson"},
                         headers=UA, timeout=30)
        r.raise_for_status()
        coords = r.json()["routes"][0]["geometry"]["coordinates"]
        return [(lat, lon) for lon, lat in coords]
    except Exception:
        return None
