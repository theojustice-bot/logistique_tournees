"""
A4.7 – Projet RO / Supply Chain
Outil d'aide à la décision pour l'organisation des tournées logistiques.

Lancer :  streamlit run app.py
"""
import io
import json

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from tournees import donnees, geo
from tournees.carte import construire_carte, couleur
from tournees.solver import kruskal_acm, resoudre

st.set_page_config(page_title="Optimisation des tournées", page_icon="🚚", layout="wide")


# =========================================================================== #
#  État de l'application
# =========================================================================== #
def charger_scenario(depot, depot_coords, clients_df, matrice_df, capacite, unite="palettes"):
    ss = st.session_state
    ss.depot_nom = depot
    ss.depot_lat, ss.depot_lon = depot_coords
    ss.clients_src = clients_df.reset_index(drop=True)
    ss.matrice_src = matrice_df
    ss.capacite = float(capacite)
    ss.unite = unite
    ss.pop("clients", None); ss.pop("matrice", None)
    for v in ("ver_dep", "ver_cl", "ver_mat"):     # réinitialise les éditeurs
        ss[v] = ss.get(v, 0) + 1


def charger_annexe():
    charger_scenario(donnees.DEPOT_ANNEXE, donnees.VILLES[donnees.DEPOT_ANNEXE],
                     donnees.clients_annexe(), donnees.matrice_annexe(), donnees.CAPACITE_ANNEXE)


def vider():
    charger_scenario("Entrepôt", (46.6, 2.4),
                     pd.DataFrame(columns=["Client", "Latitude", "Longitude", "Demande"]),
                     pd.DataFrame(), 10000, st.session_state.get("unite", "palettes"))


if "depot_nom" not in st.session_state:
    charger_annexe()
ss = st.session_state


def localiser(nom: str):
    """Ville connue -> coordonnées internes ; sinon API Nominatim."""
    for ville, c in donnees.VILLES.items():
        if ville.lower() == nom.strip().lower():
            return c
    try:
        return geo.geocoder(nom + ", France") or geo.geocoder(nom)
    except Exception:
        return None


@st.cache_data(show_spinner=False)
def trace_cache(points):
    return geo.trace_routier(list(points))


@st.cache_data(show_spinner=False)
def osrm_cache(coords_items):
    return geo.matrice_osrm(dict(coords_items))


def aligner_matrice(m: pd.DataFrame, noeuds: list) -> pd.DataFrame:
    """Garde les distances connues, ajoute des cases vides pour les nouveaux points."""
    m = m.reindex(index=noeuds, columns=noeuds).astype(float)
    for n in noeuds:
        m.loc[n, n] = 0.0
    return m


def symetriser(m: pd.DataFrame) -> pd.DataFrame:
    """Une seule moitié suffit : la case renseignée est recopiée dans la case miroir."""
    m = m.copy()
    for i, a in enumerate(m.index):
        for b in m.index[i + 1:]:
            v1, v2 = m.loc[a, b], m.loc[b, a]
            v = v1 if pd.notna(v1) and v1 > 0 else v2
            m.loc[a, b] = m.loc[b, a] = v
    return m


# =========================================================================== #
#  Barre latérale : paramètres
# =========================================================================== #
with st.sidebar:
    st.title("🚚 Tournées logistiques")
    st.caption("A4.7 – Projet RO / Supply Chain")

    if st.button("📄 Charger les données de l'annexe", width="stretch", help="Données de test de l'énoncé"):
        charger_annexe(); st.rerun()
    if st.button("🗑️ Partir d'un scénario vide", width="stretch"):
        vider(); st.rerun()

    st.subheader("Camions")
    ss.unite = st.radio("Unité de charge", ["palettes", "tonnes"],
                        index=["palettes", "tonnes"].index(ss.unite), horizontal=True)
    ss.capacite = st.number_input(f"Capacité d'un camion ({ss.unite})", min_value=1.0,
                                  value=float(ss.capacite), step=500.0, format="%.0f")

    st.subheader("Options de calcul")
    ignorer_neg = st.checkbox("Ignorer les écartements ≤ 0", value=True,
                              help="Relier deux clients d'écartement négatif allonge la distance totale.")
    opt2 = st.checkbox("Améliorer l'ordre de visite (2-opt)", value=True,
                       help="Optimise l'ordre des clients à l'intérieur de chaque tournée.")
    routes_reelles = st.checkbox("Tracé routier réel sur la carte (API OSRM)", value=False,
                                 help="Sinon, les tournées sont dessinées en lignes droites.")

    st.subheader("Scénario")
    fichier = st.file_uploader("Importer un scénario (.json)", type="json")
    if fichier is not None and ss.get("dernier_import") != fichier.file_id:
        js = json.load(fichier)
        charger_scenario(js["depot"]["nom"], (js["depot"]["lat"], js["depot"]["lon"]),
                         pd.DataFrame(js["clients"]), pd.DataFrame(js["matrice"]),
                         js["capacite"], js.get("unite", "palettes"))
        ss.dernier_import = fichier.file_id
        st.rerun()


# =========================================================================== #
#  Onglets
# =========================================================================== #
st.title("Outil d'aide à la décision — organisation des tournées")
tab_donnees, tab_dist, tab_res, tab_calcul = st.tabs(
    ["📍 Entrepôt & clients", "📏 Distances", "🗺️ Tournées optimales", "🧮 Détail du calcul"])

# --------------------------------------------------------------------------- #
with tab_donnees:
    st.subheader("Entrepôt central (point de départ et de retour)")
    c1, c2, c3, c4 = st.columns([3, 2, 2, 1.3])
    ss.depot_nom = c1.text_input("Nom / ville", ss.depot_nom, key=f"dn{ss.ver_dep}")
    ss.depot_lat = c2.number_input("Latitude", value=float(ss.depot_lat), format="%.4f", key=f"dla{ss.ver_dep}")
    ss.depot_lon = c3.number_input("Longitude", value=float(ss.depot_lon), format="%.4f", key=f"dlo{ss.ver_dep}")
    c4.write(""); c4.write("")
    if c4.button("📍 Localiser", key="loc_depot", width="stretch"):
        c = localiser(ss.depot_nom)
        if c:
            ss.depot_lat, ss.depot_lon = c; ss.ver_dep += 1; st.rerun()
        else:
            st.error("Lieu introuvable : saisis les coordonnées à la main.")

    st.subheader("Clients")
    with st.form("ajout_client", clear_on_submit=True, border=True):
        a1, a2, a3 = st.columns([4, 2, 1.3])
        nom = a1.text_input("Ville ou adresse du client", placeholder="ex. Grenoble, ou 12 rue … Dijon")
        dem = a2.number_input(f"Demande / jour ({ss.unite})", min_value=0.0, step=100.0, format="%.0f")
        a3.write(""); a3.write("")
        if a3.form_submit_button("➕ Ajouter", width="stretch") and nom:
            c = localiser(nom)
            if not c:
                st.error(f"« {nom} » introuvable : ajoute-le directement dans le tableau avec ses coordonnées.")
            else:
                base = ss.clients
                ss.clients_src = pd.concat([base, pd.DataFrame([{
                    "Client": nom.strip(), "Latitude": c[0], "Longitude": c[1], "Demande": dem}])],
                    ignore_index=True)
                ss.ver_cl += 1; st.rerun()

    ss.clients = st.data_editor(
        ss.clients_src, key=f"clients{ss.ver_cl}", num_rows="dynamic", width="stretch",
        column_config={
            "Client": st.column_config.TextColumn(required=True),
            "Latitude": st.column_config.NumberColumn(format="%.4f"),
            "Longitude": st.column_config.NumberColumn(format="%.4f"),
            "Demande": st.column_config.NumberColumn(f"Demande ({ss.unite}/jour)", min_value=0, format="%.0f"),
        })
    st.caption("Le tableau est modifiable : double-clic pour éditer, ligne vide en bas pour ajouter, "
               "case à gauche + 🗑️ pour supprimer.")
    manquants = ss.clients[ss.clients["Latitude"].isna() | ss.clients["Longitude"].isna()]
    if len(manquants) and st.button(f"📍 Géolocaliser {len(manquants)} client(s) sans coordonnées"):
        df = ss.clients.copy()
        for i in manquants.index:
            c = localiser(str(df.loc[i, "Client"]))
            if c:
                df.loc[i, ["Latitude", "Longitude"]] = c
        ss.clients_src = df; ss.ver_cl += 1; st.rerun()


# --------------------------------------------------------------------------- #
clients = ss.clients.dropna(subset=["Client"])
clients = clients[clients["Client"].astype(str).str.strip() != ""]
clients = clients.assign(Client=clients["Client"].astype(str).str.strip())
noeuds = [ss.depot_nom] + clients["Client"].tolist()
coords = {ss.depot_nom: (ss.depot_lat, ss.depot_lon)}
coords.update({r.Client: (r.Latitude, r.Longitude) for r in clients.itertuples()
               if pd.notna(r.Latitude) and pd.notna(r.Longitude)})
doublons = sorted({n for n in noeuds if noeuds.count(n) > 1})

if list(ss.matrice_src.index) != noeuds and not doublons:
    base = ss.get("matrice", ss.matrice_src)
    if len(base.index) == len(noeuds):          # simple renommage d'un lieu
        base = base.set_axis(noeuds, axis=0).set_axis(noeuds, axis=1)
    ss.matrice_src = aligner_matrice(base, noeuds); ss.ver_mat += 1

with tab_dist:
    st.subheader("Distances routières (km)")
    st.caption("Saisis la distance entre chaque paire de lieux, ou calcule-les automatiquement. "
               "Une seule moitié du tableau suffit : la case miroir est complétée automatiquement.")
    b1, b2, b3 = st.columns(3)
    coords_ok = len(coords) == len(noeuds)
    vides_seulement = st.checkbox("Ne compléter que les distances manquantes (garder les valeurs saisies)", value=True)

    def completer(nouvelle):
        base = ss.get("matrice", ss.matrice_src).reindex(index=noeuds, columns=noeuds)
        return base.where(base.notna() & (base > 0), nouvelle) if vides_seulement else nouvelle

    if b1.button("🛣️ Calculer via l'API routière OSRM", width="stretch", disabled=not coords_ok):
        try:
            with st.spinner("Interrogation de l'API OSRM…"):
                ss.matrice_src = completer(osrm_cache(tuple(coords.items())).loc[noeuds, noeuds])
            ss.ver_mat += 1; st.rerun()
        except Exception as e:
            st.error(f"API OSRM indisponible ({e}). Utilise l'estimation à vol d'oiseau ou la saisie manuelle.")
    coef = b3.number_input("Coefficient de détour", 1.0, 2.0, 1.3, 0.05,
                           help="Distance routière ≈ distance à vol d'oiseau × coefficient")
    if b2.button("📐 Estimer (vol d'oiseau × coefficient)", width="stretch", disabled=not coords_ok):
        ss.matrice_src = completer(geo.matrice_vol_oiseau(coords, coef).loc[noeuds, noeuds]); ss.ver_mat += 1; st.rerun()
    if not coords_ok:
        st.info("Calcul automatique indisponible : certains lieux n'ont pas de coordonnées.")

    if doublons:
        st.error(f"Noms en double : {', '.join(doublons)}. Chaque lieu doit avoir un nom unique.")
        matrice = None
    else:
        edit = st.data_editor(ss.matrice_src, key=f"mat{ss.ver_mat}", width="stretch",
                              column_config={c: st.column_config.NumberColumn(c, min_value=0, format="%.0f")
                                             for c in ss.matrice_src.columns})
        matrice = ss.matrice = symetriser(edit)

    with st.expander("Importer / exporter la matrice (CSV ou Excel)"):
        up = st.file_uploader("Matrice carrée, noms des lieux en 1re ligne et 1re colonne",
                              type=["csv", "xlsx"], key="up_mat")
        if up is not None and ss.get("dernier_mat") != up.file_id:
            mm = (pd.read_csv(up, index_col=0, sep=None, engine="python") if up.name.endswith(".csv")
                  else pd.read_excel(up, index_col=0))
            mm.index, mm.columns = mm.index.astype(str).str.strip(), mm.columns.astype(str).str.strip()
            ss.matrice_src = symetriser(aligner_matrice(mm.combine_first(ss.get("matrice", ss.matrice_src).reindex_like(mm)), noeuds))
            ss.dernier_mat = up.file_id; ss.ver_mat += 1; st.rerun()
        if matrice is not None:
            st.download_button("⬇️ Télécharger la matrice (CSV)", matrice.to_csv(sep=";").encode("utf-8-sig"),
                               "distances.csv", "text/csv")


# --------------------------------------------------------------------------- #
#  Validation + résolution
# --------------------------------------------------------------------------- #
erreurs = []
if doublons:
    erreurs.append("Des lieux ont le même nom.")
if clients.empty:
    erreurs.append("Ajoute au moins un client.")
if matrice is not None and not clients.empty:
    trous = [f"{a} – {b}" for i, a in enumerate(noeuds) for b in noeuds[i + 1:]
             if pd.isna(matrice.loc[a, b]) or matrice.loc[a, b] <= 0]
    if trous:
        erreurs.append(f"Distances manquantes ({len(trous)}) : " + ", ".join(trous[:8]) + (" …" if len(trous) > 8 else ""))
if clients["Demande"].isna().any() if not clients.empty else False:
    erreurs.append("Certains clients n'ont pas de demande.")

res = None
if not erreurs:
    dist = {(a, b): float(matrice.loc[a, b]) for a in noeuds for b in noeuds}
    demandes = dict(zip(clients["Client"], clients["Demande"].astype(float)))
    res = resoudre(ss.depot_nom, demandes, dist, ss.capacite, ignorer_neg, opt2)

# Export du scénario complet
if matrice is not None:
    scenario = {"unite": ss.unite, "capacite": ss.capacite,
                "depot": {"nom": ss.depot_nom, "lat": ss.depot_lat, "lon": ss.depot_lon},
                "clients": clients.to_dict(orient="records"),
                "matrice": json.loads(matrice.to_json())}
    st.sidebar.download_button("⬇️ Exporter le scénario (.json)",
                               json.dumps(scenario, ensure_ascii=False, indent=1).encode(),
                               "scenario_tournees.json", "application/json", width="stretch")

# --------------------------------------------------------------------------- #
with tab_res:
    if erreurs:
        for e in erreurs:
            st.warning(e)
    else:
        u = ss.unite
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Camions / tournées", res.nb_camions)
        k2.metric("Distance totale", f"{res.distance_totale:,.0f} km".replace(",", " "))
        k3.metric("Gain vs livraisons directes", f"{res.gain:,.0f} km".replace(",", " "),
                  f"-{res.gain / res.distance_sans_optim:.1%}" if res.distance_sans_optim else None,
                  delta_color="inverse")
        k4.metric("Remplissage moyen", f"{sum(t.charge for t in res.tournees) / (res.nb_camions * res.capacite):.0%}")

        tableau = pd.DataFrame([{
            "Tournée": f"T{i + 1}",
            "Itinéraire": " → ".join(t.itineraire(res.depot)),
            f"Charge ({u})": t.charge,
            "Remplissage": t.charge / res.capacite,
            "Distance (km)": t.distance,
            "Type": "Camion plein dédié" if t.directe_pleine else ("Livraison directe" if len(t.clients) == 1 else "Tournée"),
        } for i, t in enumerate(res.tournees)])

        def colorer(ligne):
            return [f"background-color: {couleur(ligne.name)}; color: white; font-weight: 600"
                    if c == "Tournée" else "" for c in ligne.index]

        st.dataframe(
            tableau.style.apply(colorer, axis=1).format({f"Charge ({u})": "{:,.0f}", "Distance (km)": "{:,.0f}",
                                                         "Remplissage": "{:.0%}"}),
            hide_index=True, width="stretch")

        if len(coords) < len(noeuds):
            st.warning("Carte incomplète : certains clients n'ont pas de coordonnées.")
        else:
            with st.spinner("Construction de la carte…"):
                carte = construire_carte(res, coords, u, routes_reelles,
                                         acm=kruskal_acm(noeuds, dist), traceur=trace_cache)
            components.html(carte.get_root().render(), height=620)

            d1, d2 = st.columns(2)
            d1.download_button("⬇️ Tournées (CSV)", tableau.to_csv(index=False, sep=";").encode("utf-8-sig"),
                               "tournees.csv", "text/csv", width="stretch")
            buf = io.BytesIO(); carte.save(buf, close_file=False)
            d2.download_button("⬇️ Carte interactive (HTML)", buf.getvalue(), "carte_tournees.html",
                               "text/html", width="stretch")

# --------------------------------------------------------------------------- #
with tab_calcul:
    if erreurs:
        st.info("Complète les données pour afficher le détail du calcul.")
    else:
        st.markdown("**Méthode des écartements (Clarke & Wright)** — "
                    r"$E(A,B) = d(O,A) + d(O,B) - d(A,B)$ avec $O$ = entrepôt "
                    f"(**{res.depot}**). Plus l'écartement est grand, plus on gagne de kilomètres "
                    "en livrant A et B dans la même tournée.")

        c1, c2 = st.columns([1, 1.6])
        with c1:
            st.markdown("**1–2. Écartements triés par ordre décroissant**")
            st.dataframe(pd.DataFrame(res.ecartements, columns=["A", "B", "Écartement (km)"])
                         .style.format({"Écartement (km)": "{:,.0f}"})
                         .background_gradient(cmap="RdYlGn", subset=["Écartement (km)"]),
                         hide_index=True, width="stretch", height=420)
        with c2:
            st.markdown("**3. Remplissage des camions (journal des décisions)**")
            journal = pd.DataFrame(res.journal)
            st.dataframe(
                journal.style.map(lambda v: "color:#16a34a;font-weight:600" if v == "Oui"
                                  else ("color:#dc2626" if v == "Non" else ""), subset=["Décision"])
                .format({"Valeur": lambda v: "" if pd.isna(v) else f"{v:,.0f}"}),
                hide_index=True, width="stretch", height=420)

        st.markdown("**Matrice des écartements**")
        ec = pd.DataFrame("", index=noeuds[1:], columns=noeuds[1:])
        for a, b, e in res.ecartements:
            ec.loc[a, b] = f"{e:,.0f}".replace(",", " ")
        ec["Demande"] = [f"{v:,.0f}".replace(",", " ") for v in clients["Demande"]]
        st.dataframe(ec, width="stretch")

        st.markdown("**Bonus — arbre couvrant de poids minimal (algorithme de Kruskal)**")
        acm = kruskal_acm(noeuds, dist)
        st.caption("Calque masqué par défaut sur la carte (bouton des calques, en haut à droite). "
                   f"Poids total : {sum(w for *_, w in acm):,.0f} km.".replace(",", " "))
        st.dataframe(pd.DataFrame(acm, columns=["De", "À", "Distance (km)"]), hide_index=True)
