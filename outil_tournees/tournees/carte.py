"""Visualisation cartographique Folium : une couleur par tournée."""
from __future__ import annotations

import folium
from folium.plugins import PolyLineTextPath

from .geo import trace_routier
from .solver import Resultat

COULEURS = ["#2563eb", "#dc2626", "#16a34a", "#9333ea", "#ea580c", "#0891b2",
            "#db2777", "#65a30d", "#7c3aed", "#ca8a04", "#0f766e", "#be123c"]


def couleur(i: int) -> str:
    return COULEURS[i % len(COULEURS)]


def construire_carte(res: Resultat, coords: dict, unite: str = "palettes",
                     routes_reelles: bool = False, acm=None, traceur=trace_routier) -> folium.Map:
    lats = [p[0] for p in coords.values()]
    lons = [p[1] for p in coords.values()]
    m = folium.Map(location=[sum(lats) / len(lats), sum(lons) / len(lons)],
                   zoom_start=6, tiles="OpenStreetMap")
    m.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]], padding=(30, 30))

    tournee_du_client = {}
    for i, t in enumerate(res.tournees):
        groupe = folium.FeatureGroup(name=f"Tournée {i + 1}")
        itin = t.itineraire(res.depot)
        points = [coords[n] for n in itin]
        trace = traceur(tuple(points)) if routes_reelles else None
        info = (f"<b>Tournée {i + 1}</b><br>{' → '.join(itin)}<br>"
                f"{t.distance:,.0f} km — {t.charge:,.0f} {unite} "
                f"({t.charge / res.capacite:.0%} de remplissage)").replace(",", " ")
        ligne = folium.PolyLine(trace or points, color=couleur(i), weight=5, opacity=0.85,
                                tooltip=folium.Tooltip(info), dash_array="10 6" if t.directe_pleine else None)
        ligne.add_to(groupe)
        if not trace:   # flèches de sens de parcours sur les segments droits
            PolyLineTextPath(ligne, "          ►          ", repeat=True, offset=6,
                             attributes={"fill": couleur(i), "font-size": "14"}).add_to(groupe)
        groupe.add_to(m)
        for c in t.clients:
            tournee_du_client.setdefault(c, i)

    for nom, (lat, lon) in coords.items():
        if nom == res.depot:
            folium.Marker([lat, lon], tooltip=f"🏭 Entrepôt : {nom}",
                          icon=folium.Icon(color="black", icon="home", prefix="fa")).add_to(m)
        elif nom in tournee_du_client:
            i = tournee_du_client[nom]
            folium.CircleMarker([lat, lon], radius=9, color="white", weight=2, fill=True,
                                fill_color=couleur(i), fill_opacity=1,
                                tooltip=f"{nom} — tournée {i + 1}").add_to(m)

    if acm:
        g = folium.FeatureGroup(name="Arbre couvrant minimal (Kruskal)", show=False)
        for a, b, w in acm:
            folium.PolyLine([coords[a], coords[b]], color="#111827", weight=2,
                            dash_array="4 4", tooltip=f"{a} – {b} : {w:.0f} km").add_to(g)
        g.add_to(m)

    # légende
    lignes = "".join(
        f'<div><span style="display:inline-block;width:14px;height:4px;background:{couleur(i)};'
        f'margin-right:6px;vertical-align:middle"></span>T{i + 1} : {" → ".join(t.itineraire(res.depot))}</div>'
        for i, t in enumerate(res.tournees))
    m.get_root().html.add_child(folium.Element(
        f'<div style="position:fixed;bottom:18px;left:18px;z-index:9999;background:white;'
        f'padding:8px 10px;border-radius:6px;box-shadow:0 1px 4px rgba(0,0,0,.3);'
        f'font:12px sans-serif;max-width:360px">{lignes}</div>'))
    folium.LayerControl(collapsed=True).add_to(m)
    return m
