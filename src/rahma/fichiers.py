"""Importation et exportation de fichiers CSV et JSON pour Rahma.

Les CSV exportes utilisent le separateur ';' et l'encodage 'utf-8-sig'
pour s'ouvrir correctement dans Excel sous Windows.
Les imports detectent automatiquement ';' ou ',', et signalent chaque
ligne fautive avec son numero et une raison claire en francais.
"""

import csv
import json
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

import pandas as pd

from rahma.constantes import (
    FORMAT_DATE_AFFICHAGE,
    FORMAT_DATE_ISO,
)
from rahma.erreurs import FichierInvalideError, RahmaError
from rahma.modeles import (
    Etudiant,
    LigneRetard,
    ModePaiement,
    Sexe,
    SituationInscription,
)
from rahma.service import ServiceRahma


@dataclass(frozen=True)
class RapportImport:
    """Resume d'une operation d'importation CSV."""

    total_lignes: int
    nb_reussis: int
    nb_ignores: int
    erreurs: tuple[tuple[int, str], ...]


def resoudre_chemin_import(chemin_saisi: str, dossier_donnees: Path) -> Path:
    """Resout un chemin de fichier : cherche d'abord dans donnees/ si c'est un nom simple."""
    texte = chemin_saisi.strip().strip('"').strip("'")
    if not texte:
        raise FichierInvalideError(
            "Nom de fichier vide. Exemple attendu : donnees/etudiants.csv"
        )
    candidat = Path(texte)
    if not candidat.is_absolute() and candidat.parent == Path("."):
        dans_donnees = dossier_donnees / candidat.name
        if dans_donnees.exists():
            return dans_donnees
    if not candidat.exists() or not candidat.is_file():
        raise FichierInvalideError(
            f"Fichier introuvable : '{texte}'. Exemple attendu : donnees/etudiants.csv"
        )
    return candidat


def detecter_separateur_csv(premiere_ligne: str) -> str:
    """Detecte automatiquement le separateur ';' ou ',' sur l'entete du fichier."""
    nb_point_virgule = premiere_ligne.count(";")
    nb_virgule = premiere_ligne.count(",")
    if nb_point_virgule >= nb_virgule and nb_point_virgule > 0:
        return ";"
    if nb_virgule > 0:
        return ","
    return ";"


def _lire_lignes_csv(
    chemin: Path,
    colonnes_obligatoires: tuple[str, ...],
) -> list[tuple[int, dict[str, str]]]:
    """Lit un fichier CSV et verifie la presence des colonnes attendues."""
    try:
        with chemin.open("r", encoding="utf-8-sig", newline="") as fichier:
            premiere_ligne = fichier.readline()
            if not premiere_ligne:
                raise FichierInvalideError("Le fichier CSV est vide.")
            separateur = detecter_separateur_csv(premiere_ligne)
            fichier.seek(0)
            lecteur = csv.DictReader(fichier, delimiter=separateur)
            if lecteur.fieldnames is None:
                raise FichierInvalideError(
                    "Impossible de lire les colonnes du fichier CSV."
                )
            entetes = [col.strip().lower() for col in lecteur.fieldnames]
            manquantes = [col for col in colonnes_obligatoires if col not in entetes]
            if manquantes:
                raise FichierInvalideError(
                    "Colonnes manquantes dans le fichier CSV : "
                    + ", ".join(manquantes)
                    + "."
                )
            lignes: list[tuple[int, dict[str, str]]] = []
            for numero_ligne, brut in enumerate(lecteur, start=2):
                propre = {
                    (k.strip().lower() if k is not None else ""): (
                        v.strip() if v is not None else ""
                    )
                    for k, v in brut.items()
                }
                if all(valeur == "" for valeur in propre.values()):
                    continue
                lignes.append((numero_ligne, propre))
            return lignes
    except OSError as erreur:
        raise FichierInvalideError(
            f"Impossible d'ouvrir le fichier '{chemin}'."
        ) from erreur
    except UnicodeDecodeError as erreur:
        raise FichierInvalideError(
            "Encodage du fichier non reconnu. Enregistrez le CSV en UTF-8."
        ) from erreur


def _parser_date_souple(texte: str) -> date:
    """Accepte JJ/MM/AAAA ou AAAA-MM-JJ dans les imports CSV."""
    valeur = texte.strip()
    for fmt in (FORMAT_DATE_AFFICHAGE, FORMAT_DATE_ISO):
        try:
            return datetime.strptime(valeur, fmt).date()
        except ValueError:
            continue
    raise FichierInvalideError(
        f"Date invalide '{valeur}' (format attendu JJ/MM/AAAA ou AAAA-MM-JJ)."
    )


def _parser_entier(texte: str, nom_champ: str) -> int:
    nettoye = texte.strip().replace(" ", "")
    if not nettoye or not all("0" <= c <= "9" for c in nettoye):
        raise FichierInvalideError(
            f"Le champ '{nom_champ}' doit etre un nombre entier positif."
        )
    return int(nettoye)


def importer_filieres_csv(
    service: ServiceRahma,
    chemin_fichier: Path,
    aujourd_hui: date | None = None,
) -> RapportImport:
    """Importe des filieres depuis un CSV (code, nom, frais, description)."""
    lignes = _lire_lignes_csv(chemin_fichier, ("code", "nom", "frais"))
    erreurs: list[tuple[int, str]] = []
    reussis = 0

    for num_ligne, donnees in lignes:
        try:
            frais = _parser_entier(donnees["frais"], "frais")
            date_creation: date | None = None
            if donnees.get("date_creation"):
                date_creation = _parser_date_souple(donnees["date_creation"])
            service.ajouter_filiere(
                code=donnees["code"],
                nom=donnees["nom"],
                frais=frais,
                description=donnees.get("description", ""),
                date_creation=date_creation,
                aujourd_hui=aujourd_hui,
            )
            reussis += 1
        except RahmaError as erreur:
            erreurs.append((num_ligne, str(erreur)))

    return RapportImport(
        total_lignes=len(lignes),
        nb_reussis=reussis,
        nb_ignores=len(erreurs),
        erreurs=tuple(erreurs),
    )


def importer_etudiants_csv(
    service: ServiceRahma,
    chemin_fichier: Path,
    aujourd_hui: date | None = None,
) -> RapportImport:
    """Importe des etudiants depuis un CSV. Un matricule vide est genere automatiquement."""
    lignes = _lire_lignes_csv(
        chemin_fichier,
        ("nom", "prenom", "sexe", "date_naissance", "telephone"),
    )
    erreurs: list[tuple[int, str]] = []
    reussis = 0

    for num_ligne, donnees in lignes:
        try:
            sexe_brut = donnees["sexe"].strip().upper()
            try:
                sexe = Sexe(sexe_brut)
            except ValueError as err:
                raise FichierInvalideError(
                    f"Sexe invalide '{donnees['sexe']}' (attendu : FEMININ ou MASCULIN)."
                ) from err
            date_naiss = _parser_date_souple(donnees["date_naissance"])
            matricule = donnees.get("matricule", "").strip() or None
            service.ajouter_etudiant(
                nom=donnees["nom"],
                prenom=donnees["prenom"],
                sexe=sexe,
                date_naissance=date_naiss,
                telephone=donnees["telephone"],
                matricule=matricule,
                aujourd_hui=aujourd_hui,
            )
            reussis += 1
        except RahmaError as erreur:
            erreurs.append((num_ligne, str(erreur)))

    return RapportImport(
        total_lignes=len(lignes),
        nb_reussis=reussis,
        nb_ignores=len(erreurs),
        erreurs=tuple(erreurs),
    )


def importer_inscriptions_csv(
    service: ServiceRahma,
    chemin_fichier: Path,
    aujourd_hui: date | None = None,
) -> RapportImport:
    """Importe des inscriptions historiques depuis un CSV."""
    lignes = _lire_lignes_csv(
        chemin_fichier,
        ("matricule", "code_filiere", "annee_universitaire", "date_inscription"),
    )
    erreurs: list[tuple[int, str]] = []
    reussis = 0

    for num_ligne, donnees in lignes:
        try:
            date_ins = _parser_date_souple(donnees["date_inscription"])
            numero = donnees.get("numero", "").strip() or None
            service.inscrire_etudiant(
                matricule=donnees["matricule"],
                code_filiere=donnees["code_filiere"],
                annee_universitaire=donnees["annee_universitaire"],
                date_inscription=date_ins,
                mode_historique=True,
                numero=numero,
                aujourd_hui=aujourd_hui,
            )
            reussis += 1
        except RahmaError as erreur:
            erreurs.append((num_ligne, str(erreur)))

    return RapportImport(
        total_lignes=len(lignes),
        nb_reussis=reussis,
        nb_ignores=len(erreurs),
        erreurs=tuple(erreurs),
    )


def importer_versements_csv(
    service: ServiceRahma,
    chemin_fichier: Path,
    aujourd_hui: date | None = None,
) -> RapportImport:
    """Importe des versements depuis un CSV."""
    lignes = _lire_lignes_csv(
        chemin_fichier,
        ("numero_inscription", "montant", "date_versement", "mode_paiement"),
    )
    erreurs: list[tuple[int, str]] = []
    reussis = 0

    for num_ligne, donnees in lignes:
        try:
            montant = _parser_entier(donnees["montant"], "montant")
            date_vers = _parser_date_souple(donnees["date_versement"])
            mode_brut = donnees["mode_paiement"].strip().upper()
            try:
                mode = ModePaiement(mode_brut)
            except ValueError as err:
                raise FichierInvalideError(
                    f"Mode de paiement invalide '{donnees['mode_paiement']}'."
                ) from err
            numero = donnees.get("numero", "").strip() or None
            numero_recu = donnees.get("numero_recu", "").strip() or None
            service.enregistrer_versement(
                numero_inscription=donnees["numero_inscription"],
                montant=montant,
                mode_paiement=mode,
                date_versement=date_vers,
                numero=numero,
                numero_recu=numero_recu,
                aujourd_hui=aujourd_hui,
            )
            reussis += 1
        except RahmaError as erreur:
            erreurs.append((num_ligne, str(erreur)))

    return RapportImport(
        total_lignes=len(lignes),
        nb_reussis=reussis,
        nb_ignores=len(erreurs),
        erreurs=tuple(erreurs),
    )


# =============================================================================
# EXPORTS JSON ET CSV
# =============================================================================


def exporter_fiche_etudiant_json(
    etudiant: Etudiant,
    situations: list[SituationInscription],
    chemin_fichier: Path,
    aujourd_hui: date | None = None,
) -> Path:
    """Exporte la fiche complete d'un etudiant et ses inscriptions en JSON indente."""
    reference = aujourd_hui if aujourd_hui is not None else date.today()
    donnees = {
        "etudiant": {
            "matricule": etudiant.matricule,
            "nom": etudiant.nom,
            "prenom": etudiant.prenom,
            "sexe": etudiant.sexe.value,
            "date_naissance": etudiant.date_naissance.isoformat(),
            "age": etudiant.age(reference),
            "telephone": etudiant.telephone,
        },
        "inscriptions": [
            {
                "numero": sit.inscription.numero,
                "filiere_code": sit.filiere.code,
                "filiere_nom": sit.filiere.nom,
                "annee_universitaire": sit.inscription.annee_universitaire,
                "date_inscription": sit.inscription.date_inscription.isoformat(),
                "statut": sit.inscription.statut.value,
                "frais_dus": sit.inscription.frais_dus,
                "total_verse": sit.total_verse,
                "reste_a_payer": sit.reste_a_payer,
                "tranches": [
                    {
                        "rang": tr.rang,
                        "seuil": tr.seuil,
                        "echeance": tr.echeance.isoformat(),
                        "etat": tr.etat.value,
                        "alerte_bientot": tr.alerte_bientot,
                    }
                    for tr in sit.tranches
                ],
                "versements": [
                    {
                        "numero": v.numero,
                        "date_versement": v.date_versement.isoformat(),
                        "montant": v.montant,
                        "mode_paiement": v.mode_paiement.value,
                        "numero_recu": v.numero_recu,
                    }
                    for v in sit.versements
                ],
            }
            for sit in situations
        ],
    }
    try:
        chemin_fichier.parent.mkdir(parents=True, exist_ok=True)
        chemin_fichier.write_text(
            json.dumps(donnees, indent=2, ensure_ascii=True),
            encoding="utf-8",
        )
        return chemin_fichier
    except OSError as erreur:
        raise FichierInvalideError(
            f"Impossible d'enregistrer le fichier JSON '{chemin_fichier}'."
        ) from erreur


def exporter_bilan_filieres_csv(
    bilan: pd.DataFrame,
    chemin_fichier: Path,
) -> Path:
    """Exporte le tableau bilan par filiere en CSV compatible Excel (utf-8-sig, ';')."""
    try:
        chemin_fichier.parent.mkdir(parents=True, exist_ok=True)
        bilan.to_csv(
            chemin_fichier,
            sep=";",
            index=False,
            encoding="utf-8-sig",
        )
        return chemin_fichier
    except OSError as erreur:
        raise FichierInvalideError(
            f"Impossible d'enregistrer le fichier CSV '{chemin_fichier}'."
        ) from erreur


def exporter_tranches_retard_csv(
    lignes_retard: list[LigneRetard],
    chemin_fichier: Path,
) -> Path:
    """Exporte la liste des tranches en retard en CSV compatible Excel (utf-8-sig, ';')."""
    colonnes = [
        "matricule",
        "nom",
        "prenom",
        "telephone",
        "filiere",
        "annee",
        "rang_tranche",
        "date_echeance",
        "jours_retard",
        "montant_en_retard",
    ]
    try:
        chemin_fichier.parent.mkdir(parents=True, exist_ok=True)
        with chemin_fichier.open("w", encoding="utf-8-sig", newline="") as fichier:
            ecrivain = csv.writer(fichier, delimiter=";")
            ecrivain.writerow(colonnes)
            for ligne in lignes_retard:
                ecrivain.writerow(
                    [
                        ligne.matricule,
                        ligne.nom,
                        ligne.prenom,
                        ligne.telephone,
                        ligne.code_filiere,
                        ligne.annee_universitaire,
                        ligne.rang_tranche,
                        ligne.date_echeance.strftime(FORMAT_DATE_AFFICHAGE),
                        ligne.jours_retard,
                        ligne.montant_en_retard,
                    ]
                )
        return chemin_fichier
    except OSError as erreur:
        raise FichierInvalideError(
            f"Impossible d'enregistrer le fichier CSV '{chemin_fichier}'."
        ) from erreur
