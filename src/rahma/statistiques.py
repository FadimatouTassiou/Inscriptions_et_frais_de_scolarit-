"""Calculs statistiques avec pandas et graphique Matplotlib pour Rahma.

Tous les calculs statistiques utilisent pandas (groupby, agg, merge, reindex)
sans boucle for. Le graphique utilise exclusivement le backend Agg.
"""

from datetime import date
from pathlib import Path

import matplotlib

# Toujours choisir Agg avant d'importer pyplot pour fonctionner sans fenetre graphique.
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter

from rahma.constantes import (
    DPI_GRAPHIQUE,
    HAUTEUR_GRAPHIQUE,
    LARGEUR_GRAPHIQUE,
    MOIS_FR_ABREGES,
)
from rahma.erreurs import FichierInvalideError
from rahma.modeles import Versement, valider_annee_universitaire
from rahma.service import ServiceRahma


def _formater_milliers(valeur: float, _pos: int) -> str:
    """Formate les graduations de l'axe vertical avec espace comme separateur."""
    return f"{round(valeur):,}".replace(",", " ")


def calculer_bilan_filieres(
    service: ServiceRahma,
    annee_universitaire: str | None = None,
) -> pd.DataFrame:
    """Calcule le bilan financier par filiere avec pandas (sans boucle for)."""
    if annee_universitaire is not None:
        valider_annee_universitaire(annee_universitaire)

    filieres = service.stockage.lister_filieres()
    colonnes_attendues = [
        "code_filiere",
        "nom_filiere",
        "nb_inscrits",
        "montant_du",
        "montant_percu",
        "montant_restant",
        "taux_recouvrement",
    ]
    if not filieres:
        return pd.DataFrame(columns=colonnes_attendues)

    df_fil = pd.DataFrame(
        [{"code_filiere": f.code, "nom_filiere": f.nom} for f in filieres]
    )

    inscriptions = service.stockage.lister_inscriptions()
    df_ins = pd.DataFrame(
        [
            {
                "numero": ins.numero,
                "code_filiere": ins.code_filiere,
                "annee_universitaire": ins.annee_universitaire,
                "frais_dus": ins.frais_dus,
            }
            for ins in inscriptions
        ],
        columns=["numero", "code_filiere", "annee_universitaire", "frais_dus"],
    )
    if annee_universitaire is not None and not df_ins.empty:
        df_ins = df_ins[df_ins["annee_universitaire"] == annee_universitaire]

    versements = service.stockage.lister_versements()
    df_ver = pd.DataFrame(
        [
            {
                "numero_inscription": v.numero_inscription,
                "montant": v.montant,
            }
            for v in versements
        ],
        columns=["numero_inscription", "montant"],
    )

    if df_ins.empty:
        df_fil["nb_inscrits"] = 0
        df_fil["montant_du"] = 0
        df_fil["montant_percu"] = 0
        df_fil["montant_restant"] = 0
        df_fil["taux_recouvrement"] = 0.0
        return df_fil[colonnes_attendues]

    if df_ver.empty:
        df_ver_par_ins = pd.DataFrame(columns=["numero_inscription", "montant_percu"])
    else:
        df_ver_par_ins = (
            df_ver.groupby("numero_inscription", as_index=False)["montant"]
            .sum()
            .rename(columns={"montant": "montant_percu"})
        )

    df_ins_avec_ver = df_ins.merge(
        df_ver_par_ins,
        left_on="numero",
        right_on="numero_inscription",
        how="left",
    )
    df_ins_avec_ver["montant_percu"] = (
        df_ins_avec_ver["montant_percu"].fillna(0).astype(int)
    )

    df_agg = df_ins_avec_ver.groupby("code_filiere", as_index=False).agg(
        nb_inscrits=("numero", "count"),
        montant_du=("frais_dus", "sum"),
        montant_percu=("montant_percu", "sum"),
    )

    df_bilan = df_fil.merge(df_agg, on="code_filiere", how="left")
    df_bilan["nb_inscrits"] = df_bilan["nb_inscrits"].fillna(0).astype(int)
    df_bilan["montant_du"] = df_bilan["montant_du"].fillna(0).astype(int)
    df_bilan["montant_percu"] = df_bilan["montant_percu"].fillna(0).astype(int)
    df_bilan["montant_restant"] = (
        df_bilan["montant_du"] - df_bilan["montant_percu"]
    ).astype(int)

    df_bilan["taux_recouvrement"] = (
        (
            (
                df_bilan["montant_percu"]
                / df_bilan["montant_du"].where(df_bilan["montant_du"] > 0, 1)
            )
            * 100.0
        )
        .where(df_bilan["montant_du"] > 0, 0.0)
        .round(1)
    )

    return df_bilan[colonnes_attendues]


def calculer_repartitions(
    service: ServiceRahma,
    annee_universitaire: str | None = None,
) -> dict[str, pd.DataFrame]:
    """Calcule les repartitions par sexe, statut et mode de paiement avec pandas."""
    if annee_universitaire is not None:
        valider_annee_universitaire(annee_universitaire)

    inscriptions = service.stockage.lister_inscriptions()
    etudiants = service.stockage.lister_etudiants()
    versements = service.stockage.lister_versements()

    df_ins = pd.DataFrame(
        [
            {
                "numero": ins.numero,
                "matricule": ins.matricule,
                "annee_universitaire": ins.annee_universitaire,
                "statut": ins.statut.value,
            }
            for ins in inscriptions
        ],
        columns=["numero", "matricule", "annee_universitaire", "statut"],
    )
    if annee_universitaire is not None and not df_ins.empty:
        df_ins = df_ins[df_ins["annee_universitaire"] == annee_universitaire]

    df_etu = pd.DataFrame(
        [{"matricule": e.matricule, "sexe": e.sexe.value} for e in etudiants],
        columns=["matricule", "sexe"],
    )

    if df_ins.empty or df_etu.empty:
        par_sexe = pd.DataFrame(columns=["sexe", "nombre"])
        par_statut = pd.DataFrame(columns=["statut", "nombre"])
    else:
        df_ins_etu = df_ins.merge(df_etu, on="matricule", how="inner")
        par_sexe = (
            df_ins_etu.groupby("sexe", as_index=False)["numero"]
            .count()
            .rename(columns={"numero": "nombre"})
        )
        par_statut = (
            df_ins.groupby("statut", as_index=False)["numero"]
            .count()
            .rename(columns={"numero": "nombre"})
        )

    df_ver = pd.DataFrame(
        [
            {
                "numero": v.numero,
                "numero_inscription": v.numero_inscription,
                "mode_paiement": v.mode_paiement.value,
                "montant": v.montant,
            }
            for v in versements
        ],
        columns=["numero", "numero_inscription", "mode_paiement", "montant"],
    )
    if not df_ver.empty and annee_universitaire is not None:
        df_ver = df_ver[df_ver["numero_inscription"].isin(df_ins["numero"])]

    if df_ver.empty:
        par_mode = pd.DataFrame(columns=["mode_paiement", "nombre", "total_fcfa"])
    else:
        par_mode = df_ver.groupby("mode_paiement", as_index=False).agg(
            nombre=("numero", "count"),
            total_fcfa=("montant", "sum"),
        )

    return {
        "par_sexe": par_sexe,
        "par_statut": par_statut,
        "par_mode_paiement": par_mode,
    }


def calculer_retards_par_filiere(
    service: ServiceRahma,
    annee_universitaire: str | None = None,
    aujourd_hui: date | None = None,
) -> pd.DataFrame:
    """Calcule le nombre de tranches en retard et le montant total en retard par filiere."""
    lignes = service.lister_tranches_en_retard(
        annee_universitaire=annee_universitaire,
        aujourd_hui=aujourd_hui,
    )
    colonnes = [
        "code_filiere",
        "nom_filiere",
        "nb_tranches_retard",
        "montant_total_retard",
    ]
    if not lignes:
        return pd.DataFrame(columns=colonnes)

    df_retards = pd.DataFrame(
        [
            {
                "code_filiere": lig.code_filiere,
                "nom_filiere": lig.nom_filiere,
                "numero_inscription": lig.numero_inscription,
                "rang_tranche": lig.rang_tranche,
                "montant_en_retard": lig.montant_en_retard,
            }
            for lig in lignes
        ]
    )
    # Une inscription en retard sur 2 tranches : le montant total en retard
    # correspond au reste maximal du sur ses tranches echues.
    df_max_par_ins = df_retards.groupby(
        ["code_filiere", "nom_filiere", "numero_inscription"],
        as_index=False,
    ).agg(
        nb_tranches_retard=("rang_tranche", "count"),
        montant_ins=("montant_en_retard", "max"),
    )
    df_agg = df_max_par_ins.groupby(
        ["code_filiere", "nom_filiere"],
        as_index=False,
    ).agg(
        nb_tranches_retard=("nb_tranches_retard", "sum"),
        montant_total_retard=("montant_ins", "sum"),
    )
    return df_agg[colonnes]


def calculer_serie_versements_mensuels(
    versements: list[Versement],
) -> pd.DataFrame:
    """Construit la serie mensuelle complete (mois vides inclus) et son cumul."""
    if not versements:
        return pd.DataFrame(columns=["mois", "label_mois", "montant_mois", "cumul"])

    df = pd.DataFrame(
        [
            {
                "date_versement": pd.Timestamp(v.date_versement),
                "montant": int(v.montant),
            }
            for v in versements
        ]
    )
    serie_brute = df.set_index("date_versement")["montant"].resample("MS").sum()
    index_complet = pd.date_range(
        start=serie_brute.index.min(),
        end=serie_brute.index.max(),
        freq="MS",
    )
    serie_complete = serie_brute.reindex(index_complet, fill_value=0).astype(int)
    cumul = serie_complete.cumsum().astype(int)

    resultat = pd.DataFrame(
        {
            "mois": index_complet,
            "montant_mois": serie_complete.to_numpy(),
            "cumul": cumul.to_numpy(),
        }
    )
    resultat["label_mois"] = (
        resultat["mois"].dt.month.map(lambda m: MOIS_FR_ABREGES[int(m) - 1])
        + " "
        + resultat["mois"].dt.year.astype(str)
    )
    return resultat[["mois", "label_mois", "montant_mois", "cumul"]]


def generer_graphique_versements(
    versements: list[Versement],
    chemin_sortie: Path,
    annee_universitaire: str | None = None,
) -> Path:
    """Genere le graphique barres + courbe cumulee en PNG (Agg, 10x6, 150 DPI)."""
    if not versements:
        raise FichierInvalideError(
            "Aucun versement disponible pour generer le graphique."
        )

    serie = calculer_serie_versements_mensuels(versements)
    if serie.empty:
        raise FichierInvalideError(
            "Aucun versement disponible pour generer le graphique."
        )

    chemin_sortie.parent.mkdir(parents=True, exist_ok=True)
    figure, axe = plt.subplots(figsize=(LARGEUR_GRAPHIQUE, HAUTEUR_GRAPHIQUE))

    positions = list(range(len(serie)))
    etiquettes = serie["label_mois"].tolist()
    montants = serie["montant_mois"].tolist()
    cumuls = serie["cumul"].tolist()

    axe.bar(
        positions,
        montants,
        color="#2563eb",
        alpha=0.82,
        label="Montant recu dans le mois",
        zorder=2,
    )
    axe.plot(
        positions,
        cumuls,
        color="#ea580c",
        marker="o",
        linewidth=2.4,
        label="Total cumule depuis le debut",
        zorder=3,
    )

    titre = "Versements recus mois par mois (en FCFA)"
    if annee_universitaire is not None:
        titre = f"{titre} - {annee_universitaire}"
    axe.set_title(titre, fontsize=13, fontweight="bold", pad=14)
    axe.set_ylabel("Montant en FCFA", fontsize=11)
    axe.set_xticks(positions)
    axe.set_xticklabels(etiquettes, rotation=35, ha="right", fontsize=9)

    axe.yaxis.set_major_formatter(FuncFormatter(_formater_milliers))
    axe.grid(axis="y", linestyle="--", alpha=0.35, zorder=1)
    axe.legend(loc="upper left", frameon=True)

    dernier_total = int(cumuls[-1])
    total_texte = f"Total : {dernier_total:,}".replace(",", " ") + " FCFA"
    axe.annotate(
        total_texte,
        xy=(positions[-1], dernier_total),
        xytext=(-10, 10),
        textcoords="offset points",
        ha="right",
        fontsize=10,
        fontweight="bold",
        color="#9a3412",
        bbox={
            "boxstyle": "round,pad=0.3",
            "facecolor": "#ffedd5",
            "edgecolor": "#ea580c",
        },
    )

    # Ajuster la marge superieure pour que l'annotation reste toujours lisible.
    axe.set_ylim(0, max(dernier_total, max(montants)) * 1.18)
    figure.tight_layout()
    figure.savefig(chemin_sortie, dpi=DPI_GRAPHIQUE)
    plt.close(figure)
    return chemin_sortie
