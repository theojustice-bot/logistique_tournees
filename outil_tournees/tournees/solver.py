"""
Méthode des écartements (Clarke & Wright) — appelée « algorithme de Kruskal »
dans le cours de RO.

    1. Calculer les écartements  E(A, B) = d(O, A) + d(O, B) - d(A, B)
    2. Les ranger par ordre décroissant
    3. Remplir les camions en commençant par les écartements les plus élevés,
       sans dépasser la capacité ; un client déjà « à l'intérieur » d'une
       tournée ne peut plus être relié.
    4. Les clients restants sont livrés directement (tournée O -> X -> O).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations


@dataclass
class Tournee:
    clients: list[str]            # ordre de visite (sans l'entrepôt)
    charge: float                 # quantité transportée
    distance: float = 0.0         # km, entrepôt -> ... -> entrepôt
    directe_pleine: bool = False  # camion complet dédié à un seul client

    def itineraire(self, depot: str) -> list[str]:
        return [depot, *self.clients, depot]


@dataclass
class Resultat:
    depot: str
    capacite: float
    tournees: list[Tournee]
    ecartements: list[tuple[str, str, float]]           # triés décroissant
    journal: list[dict] = field(default_factory=list)   # décisions pas à pas
    distance_totale: float = 0.0
    distance_sans_optim: float = 0.0                    # tout en aller-retour

    @property
    def gain(self) -> float:
        return self.distance_sans_optim - self.distance_totale

    @property
    def nb_camions(self) -> int:
        return len(self.tournees)


# --------------------------------------------------------------------------- #
def d(dist: dict, a: str, b: str) -> float:
    """Distance symétrique lue dans un dict {(a, b): km}."""
    if a == b:
        return 0.0
    if (a, b) in dist:
        return dist[(a, b)]
    return dist[(b, a)]


def calculer_ecartements(depot: str, clients: list[str], dist: dict):
    """E(A,B) = d(O,A) + d(O,B) - d(A,B), triés par ordre décroissant."""
    ecarts = [
        (a, b, d(dist, depot, a) + d(dist, depot, b) - d(dist, a, b))
        for a, b in combinations(clients, 2)
    ]
    ecarts.sort(key=lambda t: t[2], reverse=True)
    return ecarts


def longueur(itin: list[str], dist: dict) -> float:
    return sum(d(dist, itin[k], itin[k + 1]) for k in range(len(itin) - 1))


def deux_opt(depot: str, clients: list[str], dist: dict) -> list[str]:
    """Amélioration locale 2-opt de l'ordre de visite d'une tournée."""
    meilleur = clients[:]
    ameliore = True
    while ameliore and len(meilleur) > 2:
        ameliore = False
        for i in range(len(meilleur) - 1):
            for j in range(i + 1, len(meilleur)):
                cand = meilleur[:i] + meilleur[i:j + 1][::-1] + meilleur[j + 1:]
                if longueur([depot, *cand, depot], dist) + 1e-9 < longueur([depot, *meilleur, depot], dist):
                    meilleur, ameliore = cand, True
    return meilleur


# --------------------------------------------------------------------------- #
def resoudre(
    depot: str,
    demandes: dict[str, float],
    dist: dict,
    capacite: float,
    ignorer_negatifs: bool = True,
    ameliorer_2opt: bool = True,
) -> Resultat:
    if capacite <= 0:
        raise ValueError("La capacité des camions doit être strictement positive.")
    clients = [c for c, q in demandes.items() if q > 0]
    journal: list[dict] = []
    tournees_pleines: list[Tournee] = []

    # --- 0. Clients dont la demande dépasse la capacité d'un camion -----------
    reste = {}
    for c in clients:
        q = demandes[c]
        n_pleins = int(q // capacite)
        if q % capacite == 0 and n_pleins > 0:
            n_pleins -= 1          # le dernier camion plein entre dans l'algo
        for _ in range(n_pleins):
            tournees_pleines.append(Tournee([c], capacite, directe_pleine=True))
        if n_pleins:
            journal.append({
                "Étape": "Pré-traitement", "Écartement": c, "Valeur": None,
                "Décision": "Camion(s) plein(s) dédié(s)",
                "Commentaire": f"Demande {q:g} > capacité {capacite:g} : "
                               f"{n_pleins} aller-retour complet(s), reste {q - n_pleins * capacite:g}",
            })
        reste[c] = q - n_pleins * capacite

    # --- 1-2. Écartements triés ------------------------------------------------
    ecarts = calculer_ecartements(depot, clients, dist)

    # --- 3. Fusion des tournées ------------------------------------------------
    route_de = {c: [c] for c in clients}          # client -> liste partagée
    charge = {id(route_de[c]): reste[c] for c in clients}

    for a, b, e in ecarts:
        lib = f"{a} - {b}"
        if ignorer_negatifs and e <= 0:
            journal.append({"Étape": "Fusion", "Écartement": lib, "Valeur": e,
                            "Décision": "Non", "Commentaire": "Écartement ≤ 0 : aucun gain"})
            continue
        ra, rb = route_de[a], route_de[b]
        if ra is rb:
            journal.append({"Étape": "Fusion", "Écartement": lib, "Valeur": e,
                            "Décision": "Non", "Commentaire": "Déjà dans la même tournée"})
            continue
        interieur = [x for x, r in ((a, ra), (b, rb)) if x not in (r[0], r[-1])]
        if interieur:
            journal.append({"Étape": "Fusion", "Écartement": lib, "Valeur": e,
                            "Décision": "Non",
                            "Commentaire": f"{', '.join(interieur)} déjà à l'intérieur d'une tournée"})
            continue
        q = charge[id(ra)] + charge[id(rb)]
        if q > capacite + 1e-9:
            journal.append({"Étape": "Fusion", "Écartement": lib, "Valeur": e,
                            "Décision": "Non",
                            "Commentaire": f"Dépassement de capacité : {q:g} > {capacite:g}"})
            continue
        # orienter pour que a soit en fin de ra et b en début de rb
        if ra[-1] != a:
            ra.reverse()
        if rb[0] != b:
            rb.reverse()
        nouvelle = ra + rb
        del charge[id(ra)], charge[id(rb)]
        charge[id(nouvelle)] = q
        for c in nouvelle:
            route_de[c] = nouvelle
        journal.append({"Étape": "Fusion", "Écartement": lib, "Valeur": e,
                        "Décision": "Oui",
                        "Commentaire": f"Tournée {depot} → {' → '.join(nouvelle)} → {depot} ({q:g})"})

    # --- 4. Tournées finales (les clients isolés = livraison directe) ---------
    vues, tournees = set(), []
    for c in clients:
        r = route_de[c]
        if id(r) in vues:
            continue
        vues.add(id(r))
        ordre = deux_opt(depot, r, dist) if ameliorer_2opt else r[:]
        tournees.append(Tournee(ordre, charge[id(r)]))
    tournees = tournees_pleines + tournees
    for t in tournees:
        t.distance = longueur(t.itineraire(depot), dist)

    # tri : plus grandes tournées d'abord (lecture plus facile)
    tournees.sort(key=lambda t: (t.directe_pleine, -len(t.clients), -t.charge))

    res = Resultat(depot, capacite, tournees, ecarts, journal)
    res.distance_totale = sum(t.distance for t in tournees)
    # référence : chaque camion fait un aller-retour par client
    res.distance_sans_optim = sum(
        2 * d(dist, depot, c) * max(1, -(-demandes[c] // capacite)) for c in clients
    )
    return res


# --------------------------------------------------------------------------- #
def kruskal_acm(noeuds: list[str], dist: dict):
    """Arbre couvrant de poids minimal (Kruskal « théorie des graphes »)."""
    parent = {n: n for n in noeuds}

    def racine(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    aretes = sorted(((d(dist, a, b), a, b) for a, b in combinations(noeuds, 2)))
    arbre = []
    for w, a, b in aretes:
        ra, rb = racine(a), racine(b)
        if ra != rb:
            parent[ra] = rb
            arbre.append((a, b, w))
            if len(arbre) == len(noeuds) - 1:
                break
    return arbre
