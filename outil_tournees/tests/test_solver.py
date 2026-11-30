"""Tests : on retrouve les résultats du cours et de l'annexe.   Lancer : python -m pytest"""
from tournees.donnees import CAPACITE_ANNEXE, DEMANDES_ANNEXE, matrice_annexe
from tournees.solver import calculer_ecartements, kruskal_acm, resoudre


def dist_annexe():
    m = matrice_annexe()
    return {(a, b): m.loc[a, b] for a in m.index for b in m.columns}


def test_ecartements_annexe():
    """Les 15 écartements de l'annexe, dans le même ordre."""
    attendus = [791, 759, 744, 680, 609, 438, 377, 364, 343, 220, 203, 173, 58, -37, -51]
    ecarts = calculer_ecartements("Lyon", list(DEMANDES_ANNEXE), dist_annexe())
    assert [e for *_, e in ecarts] == attendus
    assert {ecarts[0][0], ecarts[0][1]} == {"Bordeaux", "Nantes"}


def test_tournees_annexe():
    """Les 3 tournées de la carte de l'annexe."""
    res = resoudre("Lyon", DEMANDES_ANNEXE, dist_annexe(), CAPACITE_ANNEXE)
    assert {frozenset(t.clients) for t in res.tournees} == {
        frozenset({"Nantes", "Bordeaux"}), frozenset({"Marseille", "Toulouse"}),
        frozenset({"Strasbourg", "Lille"})}
    assert res.distance_totale == 4371 and res.gain == 1909


def test_exemple_du_cours():
    """Cours « Kruskal / écartements » : charge utile 5 t -> OADO, OBO, OCO."""
    km = {("O", "A"): 15, ("O", "B"): 20, ("O", "C"): 5, ("O", "D"): 13,
          ("A", "B"): 30, ("A", "C"): 60, ("A", "D"): 16,
          ("B", "C"): 38, ("B", "D"): 23, ("C", "D"): 34}
    res = resoudre("O", {"A": 2, "B": 2, "C": 4, "D": 3}, km, 5, ignorer_negatifs=False)
    assert sorted(sorted(t.clients) for t in res.tournees) == [["A", "D"], ["B"], ["C"]]


def test_demande_superieure_a_la_capacite():
    res = resoudre("Lyon", DEMANDES_ANNEXE, dist_annexe(), 8000)
    assert sum(t.charge for t in res.tournees) == sum(DEMANDES_ANNEXE.values())
    assert all(t.charge <= 8000 for t in res.tournees)


def test_kruskal():
    m = matrice_annexe()
    acm = kruskal_acm(list(m.index), dist_annexe())
    assert len(acm) == len(m) - 1 and sum(w for *_, w in acm) == 2278
