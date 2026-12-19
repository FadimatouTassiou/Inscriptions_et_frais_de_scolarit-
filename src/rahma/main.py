"""Interface console principale et menus de l'application Rahma.

Ce module assemble les couches metier, saisie et affichage.
Il capture uniquement RahmaError (jamais Exception generique) ainsi que
KeyboardInterrupt et EOFError pour quitter proprement sans trace d'appels.
"""

import logging
import sys
from datetime import date
from pathlib import Path

from rahma.affichage import (
    afficher_au_revoir,
    afficher_banniere_bienvenue,
    afficher_dataframe,
    afficher_entete_menu,
    afficher_options,
    afficher_situation,
    afficher_tableau,
    effacer_ecran,
    formater_montant,
)
from rahma.constantes import (
    AGE_MAX,
    AGE_MIN,
    FORMAT_DATE_AFFICHAGE,
    FRAIS_MAX,
    FRAIS_MIN,
    NOM_FICHIER_LOG,
    NOM_GRAPHIQUE_DEFAUT,
)
from rahma.erreurs import RahmaError
from rahma.fabrique import creer_stockage, preparer_dossiers
from rahma.fichiers import (
    RapportImport,
    exporter_bilan_filieres_csv,
    exporter_fiche_etudiant_json,
    exporter_tranches_retard_csv,
    importer_etudiants_csv,
    importer_filieres_csv,
    importer_inscriptions_csv,
    importer_versements_csv,
)
from rahma.modeles import (
    Etudiant,
    FiltreRecherche,
    ModePaiement,
    Sexe,
    StatutInscription,
    valider_annee_universitaire,
)
from rahma.recus import enregistrer_recu, reimprimer_recu
from rahma.saisie import (
    attendre_entree,
    demander_bornes_dates,
    demander_bornes_entiers,
    demander_chemin_import,
    demander_choix_liste,
    demander_choix_menu,
    demander_code_filiere,
    demander_date,
    demander_date_naissance,
    demander_description_facultative,
    demander_montant,
    demander_nom,
    demander_nom_fichier,
    demander_nom_filiere,
    demander_oui_non,
    demander_telephone,
    demander_texte_non_vide,
)
from rahma.service import ServiceRahma
from rahma.statistiques import (
    calculer_bilan_filieres,
    calculer_repartitions,
    calculer_retards_par_filiere,
    generer_graphique_versements,
)


def _configurer_logging_app(dossier_sorties: Path) -> None:
    """Configure la journalisation technique dans sorties/rahma.log."""
    dossier_sorties.mkdir(parents=True, exist_ok=True)
    chemin_log = dossier_sorties / NOM_FICHIER_LOG
    logging.basicConfig(
        filename=chemin_log,
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s : %(message)s",
        encoding="utf-8",
    )


def _rechercher_etudiant_interactif(service: ServiceRahma) -> Etudiant:
    """Fonction unique de recherche intelligente d'un etudiant, reutilisee partout."""
    while True:
        motif = demander_texte_non_vide(
            "Rechercher un etudiant (nom, prenom, matricule ou telephone)",
            exemple="Diallo ou 2026-0001",
        )
        resultats = service.rechercher_etudiants(motif)
        if not resultats:
            print("Aucun etudiant trouve pour cette recherche. Essayez autrement.")
            continue
        if len(resultats) == 1:
            etudiant = resultats[0]
            print(
                f"Etudiant trouve : {etudiant.matricule} - {etudiant.nom} {etudiant.prenom} ({etudiant.telephone})"
            )
            if demander_oui_non("Est-ce bien cet etudiant ?"):
                return etudiant
            continue
        return demander_choix_liste(
            "Plusieurs etudiants correspondent :",
            resultats,
            lambda e: f"{e.matricule} | {e.nom} {e.prenom} | {e.telephone}",
        )


def _demander_annee_filtre_facultative() -> str | None:
    """Demande une annee universitaire facultative pour filtrer ou statistiquer."""
    if not demander_oui_non("Voulez-vous filtrer sur une annee universitaire ?"):
        return None
    while True:
        texte = demander_texte_non_vide(
            "Annee universitaire (AAAA-AAAA)",
            exemple="2025-2026",
        )
        try:
            return valider_annee_universitaire(texte)
        except RahmaError as erreur:
            print(f"Erreur : {erreur}")


def _construire_filtre_interactif(
    service: ServiceRahma,
    mode: str,
) -> FiltreRecherche:
    """Construit un FiltreRecherche complet selon les choix de l'utilisateur."""
    texte: str | None = None
    sexe: Sexe | None = None
    code_filiere: str | None = None
    annee: str | None = None
    age_min: int | None = None
    age_max: int | None = None
    date_ins_deb: date | None = None
    date_ins_fin: date | None = None
    date_ver_deb: date | None = None
    date_ver_fin: date | None = None
    mode_paiement: ModePaiement | None = None

    if demander_oui_non("Appliquer des filtres ?"):
        if demander_oui_non("Filtrer par morceau de nom ou prenom ?"):
            texte = demander_texte_non_vide("Nom ou prenom", exemple="Fatou")
        if demander_oui_non("Filtrer par sexe ?"):
            sexe = demander_choix_liste(
                "Choisir le sexe :",
                list(Sexe),
                lambda s: s.value,
            )
        filieres = service.stockage.lister_filieres()
        if filieres and demander_oui_non("Filtrer par filiere ?"):
            filiere = demander_choix_liste(
                "Choisir la filiere :",
                filieres,
                lambda f: f"{f.code} - {f.nom}",
            )
            code_filiere = filiere.code
        annee = _demander_annee_filtre_facultative()
        if mode in {"etudiants", "inscriptions"} and demander_oui_non(
            "Filtrer par tranche d'age ?"
        ):
            age_min, age_max = demander_bornes_entiers(
                "Age minimum",
                "Age maximum",
                AGE_MIN,
                AGE_MAX,
            )
        if mode in {"etudiants", "inscriptions"} and demander_oui_non(
            "Filtrer par periode d'inscription ?"
        ):
            date_ins_deb, date_ins_fin = demander_bornes_dates(
                "Date d'inscription debut",
                "Date d'inscription fin",
            )
        if mode == "versements":
            if demander_oui_non("Filtrer par periode de versement ?"):
                date_ver_deb, date_ver_fin = demander_bornes_dates(
                    "Date de versement debut",
                    "Date de versement fin",
                )
            if demander_oui_non("Filtrer par mode de paiement ?"):
                mode_paiement = demander_choix_liste(
                    "Choisir le mode de paiement :",
                    list(ModePaiement),
                    lambda m: m.value,
                )

    if mode == "etudiants":
        tris = ["nom", "prenom", "matricule", "age"]
    elif mode == "inscriptions":
        tris = ["numero", "date", "annee", "filiere", "statut"]
    else:
        tris = ["date", "montant", "mode", "numero"]

    tri_choisi = demander_choix_liste(
        "Choisir le critere de tri :",
        tris,
        lambda t: t,
    )
    decroissant = demander_oui_non("Trier par ordre decroissant ?")

    return FiltreRecherche(
        texte=texte,
        sexe=sexe,
        code_filiere=code_filiere,
        annee_universitaire=annee,
        age_min=age_min,
        age_max=age_max,
        date_inscription_debut=date_ins_deb,
        date_inscription_fin=date_ins_fin,
        date_versement_debut=date_ver_deb,
        date_versement_fin=date_ver_fin,
        mode_paiement=mode_paiement,
        tri=tri_choisi,
        decroissant=decroissant,
    )


def _pause_menu() -> None:
    attendre_entree()
    effacer_ecran()


# =============================================================================
# 1. GESTION DES FILIERES
# =============================================================================


def _menu_filieres(service: ServiceRahma) -> None:
    while True:
        effacer_ecran()
        nb_filieres = len(service.stockage.lister_filieres())
        afficher_entete_menu(
            "GESTION DES FILIERES",
            f"Nombre total de filieres : {nb_filieres}",
        )
        afficher_options(
            [
                "Ajouter une filiere",
                "Rechercher une filiere",
                "Lister les filieres (tris et filtre annee)",
                "Modifier une filiere",
                "Retour au menu principal",
            ]
        )
        try:
            choix = demander_choix_menu(5)
            if choix == 5:
                return
            if choix == 1:
                code = demander_code_filiere()
                nom = demander_nom_filiere()
                frais = demander_montant(
                    "Frais de scolarite (en FCFA)",
                    minimum=FRAIS_MIN,
                    maximum=FRAIS_MAX,
                )
                description = demander_description_facultative()
                filiere = service.ajouter_filiere(code, nom, frais, description)
                print(
                    f"\nFiliere ajoutee : {filiere.code} - {filiere.nom} ({formater_montant(filiere.frais)})."
                )
            elif choix == 2:
                motif = demander_texte_non_vide(
                    "Code ou mot du nom de la filiere",
                    exemple="INFO",
                )
                filieres = service.rechercher_filieres(motif)
                lignes = [
                    [
                        f.code,
                        f.nom,
                        formater_montant(f.frais),
                        str(f.date_creation.year),
                        f.description or "-",
                    ]
                    for f in filieres
                ]
                afficher_tableau(
                    ["Code", "Nom", "Frais", "Annee creation", "Description"],
                    lignes,
                    titre="Resultats de recherche",
                )
            elif choix == 3:
                annee_filtre = _demander_annee_filtre_facultative()
                tri = demander_choix_liste(
                    "Trier la liste par :",
                    ["code", "nom", "inscrits", "annee_creation"],
                    lambda t: (
                        "nombre d'inscrits (du plus grand au plus petit)"
                        if t == "inscrits"
                        else t
                    ),
                )
                resumes = service.lister_filieres(
                    annee_universitaire=annee_filtre,
                    tri=tri,
                )
                lignes = [
                    [
                        r.filiere.code,
                        r.filiere.nom,
                        formater_montant(r.filiere.frais),
                        str(r.filiere.date_creation.year),
                        f"{r.nb_inscrits} (F:{r.nb_feminin}, M:{r.nb_masculin})",
                    ]
                    for r in resumes
                ]
                afficher_tableau(
                    [
                        "Code",
                        "Nom",
                        "Frais",
                        "Annee creation",
                        "Nombre d'inscrits",
                    ],
                    lignes,
                    titre="Liste des filieres",
                )
            elif choix == 4:
                filieres = service.stockage.lister_filieres()
                if not filieres:
                    print("Aucune filiere enregistree.")
                else:
                    filiere = demander_choix_liste(
                        "Choisir la filiere a modifier :",
                        filieres,
                        lambda f: f"{f.code} - {f.nom} ({formater_montant(f.frais)})",
                    )
                    nouveau_nom = (
                        demander_nom_filiere()
                        if demander_oui_non("Modifier le nom ?")
                        else None
                    )
                    nouveaux_frais = (
                        demander_montant(
                            "Nouveaux frais (en FCFA)",
                            minimum=FRAIS_MIN,
                            maximum=FRAIS_MAX,
                        )
                        if demander_oui_non("Modifier les frais ?")
                        else None
                    )
                    nouvelle_desc = (
                        demander_description_facultative(
                            "Nouvelle description (Entree pour vider)"
                        )
                        if demander_oui_non("Modifier la description ?")
                        else None
                    )
                    maj = service.modifier_filiere(
                        filiere.code,
                        nouveau_nom=nouveau_nom,
                        nouveaux_frais=nouveaux_frais,
                        nouvelle_description=nouvelle_desc,
                    )
                    print(
                        f"\nFiliere {maj.code} mise a jour ({formater_montant(maj.frais)})."
                    )
        except RahmaError as erreur:
            print(f"\nAttention : {erreur}")
        _pause_menu()


# =============================================================================
# 2. GESTION DES ETUDIANTS
# =============================================================================


def _menu_etudiants(service: ServiceRahma) -> None:
    while True:
        effacer_ecran()
        nb_etudiants = len(service.stockage.lister_etudiants())
        nb_inscriptions = len(service.stockage.lister_inscriptions())
        afficher_entete_menu(
            "GESTION DES ETUDIANTS",
            f"Etudiants : {nb_etudiants} | Inscriptions enregistrees : {nb_inscriptions}",
        )
        afficher_options(
            [
                "Ajouter un etudiant",
                "Inscrire un etudiant dans une filiere",
                "Rechercher un etudiant",
                "Lister les etudiants (tris et filtres)",
                "Modifier un etudiant",
                "Rechercher / lister les inscriptions",
                "Modifier une inscription",
                "Retour au menu principal",
            ]
        )
        try:
            choix = demander_choix_menu(8)
            if choix == 8:
                return
            if choix == 1:
                nom = demander_nom("Nom")
                prenom = demander_nom("Prenom")
                sexe = demander_choix_liste(
                    "Sexe :",
                    list(Sexe),
                    lambda s: s.value,
                )
                date_naiss = demander_date_naissance()
                telephone = demander_telephone()
                etudiant = service.ajouter_etudiant(
                    nom=nom,
                    prenom=prenom,
                    sexe=sexe,
                    date_naissance=date_naiss,
                    telephone=telephone,
                )
                print(
                    f"\nEtudiant ajoute avec succes : matricule {etudiant.matricule} ({etudiant.nom} {etudiant.prenom})."
                )
            elif choix == 2:
                filieres = service.stockage.lister_filieres()
                if not filieres:
                    print("Creez d'abord une filiere avant d'inscrire un etudiant.")
                else:
                    etudiant = _rechercher_etudiant_interactif(service)
                    filiere = demander_choix_liste(
                        "Choisir la filiere :",
                        filieres,
                        lambda f: f"{f.code} - {f.nom} ({formater_montant(f.frais)})",
                    )
                    courante, suivante = service.annees_autorisees_inscription()
                    annee = demander_choix_liste(
                        "Choisir l'annee universitaire :",
                        [courante, suivante],
                        lambda a: a,
                    )
                    date_ins = demander_date(
                        "Date d'inscription",
                        defaut_aujourd_hui=True,
                    )
                    ins = service.inscrire_etudiant(
                        matricule=etudiant.matricule,
                        code_filiere=filiere.code,
                        annee_universitaire=annee,
                        date_inscription=date_ins,
                    )
                    print(
                        f"\nInscription creee : {ins.numero} pour {etudiant.nom} {etudiant.prenom} "
                        f"en {ins.code_filiere} ({ins.annee_universitaire}, frais dus : {formater_montant(ins.frais_dus)})."
                    )
            elif choix == 3:
                etudiant = _rechercher_etudiant_interactif(service)
                situations = service.obtenir_situations_etudiant(etudiant.matricule)
                if situations:
                    for sit in situations:
                        afficher_situation(sit)
                else:
                    print(
                        f"\n{etudiant.matricule} - {etudiant.nom} {etudiant.prenom} | Tel : {etudiant.telephone} (aucune inscription)."
                    )
            elif choix == 4:
                filtre = _construire_filtre_interactif(service, mode="etudiants")
                vues = service.filtrer_etudiants(filtre)
                lignes = [
                    [
                        v.etudiant.matricule,
                        v.etudiant.nom,
                        v.etudiant.prenom,
                        v.etudiant.sexe.value,
                        str(v.age),
                        v.etudiant.telephone,
                        v.derniere_inscription.code_filiere
                        if v.derniere_inscription
                        else "-",
                        v.derniere_inscription.annee_universitaire
                        if v.derniere_inscription
                        else "-",
                        v.derniere_inscription.statut.value
                        if v.derniere_inscription
                        else "NON_INSCRIT",
                    ]
                    for v in vues
                ]
                afficher_tableau(
                    [
                        "Matricule",
                        "Nom",
                        "Prenom",
                        "Sexe",
                        "Age",
                        "Telephone",
                        "Filiere",
                        "Annee",
                        "Statut",
                    ],
                    lignes,
                    titre="Liste des etudiants",
                )
            elif choix == 5:
                etudiant = _rechercher_etudiant_interactif(service)
                nouveau_nom = (
                    demander_nom("Nouveau nom")
                    if demander_oui_non("Modifier le nom ?")
                    else None
                )
                nouveau_prenom = (
                    demander_nom("Nouveau prenom")
                    if demander_oui_non("Modifier le prenom ?")
                    else None
                )
                nouveau_sexe = (
                    demander_choix_liste(
                        "Nouveau sexe :", list(Sexe), lambda s: s.value
                    )
                    if demander_oui_non("Modifier le sexe ?")
                    else None
                )
                nouvelle_date_naiss = (
                    demander_date_naissance()
                    if demander_oui_non("Modifier la date de naissance ?")
                    else None
                )
                nouveau_tel = (
                    demander_telephone()
                    if demander_oui_non("Modifier le telephone ?")
                    else None
                )
                etu_maj = service.modifier_etudiant(
                    etudiant.matricule,
                    nom=nouveau_nom,
                    prenom=nouveau_prenom,
                    sexe=nouveau_sexe,
                    date_naissance=nouvelle_date_naiss,
                    telephone=nouveau_tel,
                )
                print(f"\nEtudiant {etu_maj.matricule} modifie avec succes.")
            elif choix == 6:
                filtre = _construire_filtre_interactif(service, mode="inscriptions")
                inscriptions = service.filtrer_inscriptions(filtre)
                etudiants = {
                    e.matricule: e for e in service.stockage.lister_etudiants()
                }
                lignes = []
                for ins in inscriptions:
                    etu = etudiants.get(ins.matricule)
                    nom_complet = f"{etu.nom} {etu.prenom}" if etu else ins.matricule
                    lignes.append(
                        [
                            ins.numero,
                            ins.matricule,
                            nom_complet,
                            ins.code_filiere,
                            ins.annee_universitaire,
                            ins.date_inscription.strftime(FORMAT_DATE_AFFICHAGE),
                            formater_montant(ins.frais_dus),
                            ins.statut.value,
                        ]
                    )
                afficher_tableau(
                    [
                        "Numero",
                        "Matricule",
                        "Etudiant",
                        "Filiere",
                        "Annee",
                        "Date",
                        "Frais dus",
                        "Statut",
                    ],
                    lignes,
                    titre="Liste des inscriptions",
                )
            elif choix == 7:
                etudiant = _rechercher_etudiant_interactif(service)
                inscriptions_etu = [
                    ins
                    for ins in service.stockage.lister_inscriptions()
                    if ins.matricule == etudiant.matricule
                ]
                if not inscriptions_etu:
                    print("Cet etudiant n'a aucune inscription.")
                else:
                    inscr_cible = demander_choix_liste(
                        "Choisir l'inscription a modifier :",
                        inscriptions_etu,
                        lambda i: (
                            f"{i.numero} | {i.code_filiere} | {i.annee_universitaire} | {i.statut.value}"
                        ),
                    )
                    filieres = service.stockage.lister_filieres()
                    nouvelle_filiere = (
                        demander_choix_liste(
                            "Nouvelle filiere :",
                            filieres,
                            lambda f: (
                                f"{f.code} - {f.nom} ({formater_montant(f.frais)})"
                            ),
                        ).code
                        if demander_oui_non("Changer la filiere ?")
                        else None
                    )
                    courante, suivante = service.annees_autorisees_inscription()
                    nouvelle_annee = (
                        demander_choix_liste(
                            "Nouvelle annee universitaire :",
                            [courante, suivante],
                            lambda a: a,
                        )
                        if demander_oui_non("Changer l'annee universitaire ?")
                        else None
                    )
                    nouvelle_date_ins = (
                        demander_date(
                            "Nouvelle date d'inscription",
                            defaut_aujourd_hui=False,
                        )
                        if demander_oui_non("Changer la date d'inscription ?")
                        else None
                    )
                    inscr_maj = service.modifier_inscription(
                        inscr_cible.numero,
                        nouveau_code_filiere=nouvelle_filiere,
                        nouvelle_annee=nouvelle_annee,
                        nouvelle_date_inscription=nouvelle_date_ins,
                    )
                    print(
                        f"\nInscription {inscr_maj.numero} mise a jour : "
                        f"{inscr_maj.code_filiere} ({inscr_maj.annee_universitaire}) "
                        f"du {inscr_maj.date_inscription.strftime(FORMAT_DATE_AFFICHAGE)}."
                    )
        except RahmaError as erreur:
            print(f"\nAttention : {erreur}")
        _pause_menu()


# =============================================================================
# 3. GESTION DES VERSEMENTS
# =============================================================================


def _menu_versements(service: ServiceRahma, dossier_sorties: Path) -> None:
    while True:
        effacer_ecran()
        apercu = service.apercu_versements()
        resume = (
            f"Tranches : {apercu.tranches_en_retard} en retard | "
            f"{apercu.tranches_a_venir} a venir (dont {apercu.alertes_bientot} bientot) | "
            f"{apercu.tranches_reglees} reglees || "
            f"Inscriptions : {apercu.inscriptions_soldees} soldees | {apercu.inscriptions_en_attente} en attente"
        )
        afficher_entete_menu("GESTION DES VERSEMENTS", resume)
        afficher_options(
            [
                "Enregistrer un versement",
                "Consulter la situation d'un etudiant",
                "Lister les versements (avec filtres)",
                "Modifier un versement (R16)",
                "Liste des tranches en retard",
                "Reimprimer un recu",
                "Retour au menu principal",
            ]
        )
        try:
            choix = demander_choix_menu(7)
            if choix == 7:
                return
            if choix == 1:
                etudiant = _rechercher_etudiant_interactif(service)
                non_soldees = [
                    ins
                    for ins in service.stockage.lister_inscriptions()
                    if ins.matricule == etudiant.matricule
                    and ins.statut != StatutInscription.SOLDEE
                ]
                if not non_soldees:
                    print("Cet etudiant n'a aucune inscription non soldee.")
                else:
                    ins = demander_choix_liste(
                        "Choisir l'inscription a payer :",
                        non_soldees,
                        lambda i: (
                            f"{i.numero} | {i.code_filiere} | {i.annee_universitaire} | {i.statut.value}"
                        ),
                    )
                    situation_avant = service.obtenir_situation(ins.numero)
                    afficher_situation(situation_avant)
                    montant = demander_montant(
                        f"Montant a verser (reste {situation_avant.reste_a_payer} FCFA)",
                        minimum=1,
                        maximum=situation_avant.reste_a_payer,
                    )
                    mode = demander_choix_liste(
                        "Mode de paiement :",
                        list(ModePaiement),
                        lambda m: m.value,
                    )
                    date_vers = demander_date(
                        "Date du versement",
                        defaut_aujourd_hui=True,
                    )
                    versement, reglees, situation_apres = service.enregistrer_versement(
                        numero_inscription=ins.numero,
                        montant=montant,
                        mode_paiement=mode,
                        date_versement=date_vers,
                    )
                    chemin_recu = enregistrer_recu(
                        situation_apres,
                        versement,
                        dossier_sorties,
                        tranches_reglees=reglees,
                    )
                    print("\nVersement enregistre !")
                    print(chemin_recu.read_text(encoding="utf-8"))
                    print(f"Recu enregistre dans : {chemin_recu.resolve()}")
            elif choix == 2:
                etudiant = _rechercher_etudiant_interactif(service)
                situations = service.obtenir_situations_etudiant(etudiant.matricule)
                if not situations:
                    print("Cet etudiant n'a aucune inscription.")
                elif len(situations) == 1:
                    afficher_situation(situations[0])
                else:
                    sit = demander_choix_liste(
                        "Choisir l'inscription a consulter :",
                        situations,
                        lambda s: (
                            f"{s.inscription.numero} | {s.filiere.code} | {s.inscription.annee_universitaire}"
                        ),
                    )
                    afficher_situation(sit)
            elif choix == 3:
                filtre = _construire_filtre_interactif(service, mode="versements")
                versements = service.filtrer_versements(filtre)
                lignes = [
                    [
                        v.numero,
                        v.numero_inscription,
                        v.date_versement.strftime(FORMAT_DATE_AFFICHAGE),
                        formater_montant(v.montant),
                        v.mode_paiement.value,
                        v.numero_recu,
                    ]
                    for v in versements
                ]
                afficher_tableau(
                    ["Numero", "Inscription", "Date", "Montant", "Mode", "Recu"],
                    lignes,
                    titre="Liste des versements",
                )
                total = sum(v.montant for v in versements)
                print(
                    f"\nNombre de versements : {len(versements)} | Total : {formater_montant(total)}"
                )
            elif choix == 4:
                etudiant = _rechercher_etudiant_interactif(service)
                situations = service.obtenir_situations_etudiant(etudiant.matricule)
                tous_versements = [
                    vers for sit in situations for vers in sit.versements
                ]
                if not tous_versements:
                    print("Cet etudiant n'a effectue aucun versement.")
                else:
                    vers_cible = demander_choix_liste(
                        "Choisir le versement a modifier :",
                        tous_versements,
                        lambda v: (
                            f"{v.numero} ({v.numero_recu}) | "
                            f"{v.date_versement.strftime(FORMAT_DATE_AFFICHAGE)} | "
                            f"{formater_montant(v.montant)} | {v.mode_paiement.value}"
                        ),
                    )
                    sit_avant = service.obtenir_situation(vers_cible.numero_inscription)
                    max_autorise = sit_avant.inscription.frais_dus - (
                        sit_avant.total_verse - vers_cible.montant
                    )
                    nouveau_montant = (
                        demander_montant(
                            f"Nouveau montant (max {max_autorise} FCFA)",
                            minimum=1,
                            maximum=max_autorise,
                        )
                        if demander_oui_non("Modifier le montant ?")
                        else None
                    )
                    nouvelle_date_vers = (
                        demander_date(
                            "Nouvelle date du versement",
                            defaut_aujourd_hui=False,
                        )
                        if demander_oui_non("Modifier la date du versement ?")
                        else None
                    )
                    nouveau_mode = (
                        demander_choix_liste(
                            "Nouveau mode de paiement :",
                            list(ModePaiement),
                            lambda m: m.value,
                        )
                        if demander_oui_non("Modifier le mode de paiement ?")
                        else None
                    )
                    vers_maj, reglees_maj, sit_apres = service.modifier_versement(
                        vers_cible.numero,
                        nouveau_montant=nouveau_montant,
                        nouvelle_date=nouvelle_date_vers,
                        nouveau_mode=nouveau_mode,
                    )
                    chemin_recu = enregistrer_recu(
                        sit_apres,
                        vers_maj,
                        dossier_sorties,
                        tranches_reglees=reglees_maj,
                        corrige_le=date.today(),
                    )
                    print("\nVersement modifie et recu regenere !")
                    print(chemin_recu.read_text(encoding="utf-8"))
                    print(f"Recu mis a jour dans : {chemin_recu.resolve()}")
            elif choix == 5:
                annee_filtre = _demander_annee_filtre_facultative()
                retards = service.lister_tranches_en_retard(
                    annee_universitaire=annee_filtre
                )
                lignes = [
                    [
                        r.matricule,
                        f"{r.nom} {r.prenom}",
                        r.telephone,
                        r.code_filiere,
                        r.annee_universitaire,
                        f"Tranche {r.rang_tranche}",
                        r.date_echeance.strftime(FORMAT_DATE_AFFICHAGE),
                        f"{r.jours_retard} j",
                        formater_montant(r.montant_en_retard),
                    ]
                    for r in retards
                ]
                afficher_tableau(
                    [
                        "Matricule",
                        "Etudiant",
                        "Telephone",
                        "Filiere",
                        "Annee",
                        "Tranche",
                        "Echeance",
                        "Retard",
                        "Montant du",
                    ],
                    lignes,
                    titre="Tranches en retard",
                )
            elif choix == 6:
                etudiant = _rechercher_etudiant_interactif(service)
                situations = service.obtenir_situations_etudiant(etudiant.matricule)
                tous_versements = [
                    vers for sit in situations for vers in sit.versements
                ]
                if not tous_versements:
                    print("Cet etudiant n'a effectue aucun versement.")
                else:
                    vers = demander_choix_liste(
                        "Choisir le versement a reimprimer :",
                        tous_versements,
                        lambda v: (
                            f"{v.numero_recu} | {v.date_versement.strftime(FORMAT_DATE_AFFICHAGE)} | {formater_montant(v.montant)}"
                        ),
                    )
                    texte, chemin = reimprimer_recu(
                        service,
                        vers.numero,
                        dossier_sorties=dossier_sorties,
                    )
                    print(f"\n{texte}")
                    if chemin is not None:
                        print(f"Recu sauvegarde dans : {chemin.resolve()}")
        except RahmaError as erreur:
            print(f"\nAttention : {erreur}")
        _pause_menu()


# =============================================================================
# 4. STATISTIQUES ET GRAPHIQUE
# =============================================================================


def _menu_statistiques(service: ServiceRahma, dossier_sorties: Path) -> None:
    while True:
        effacer_ecran()
        afficher_entete_menu("STATISTIQUES ET GRAPHIQUE")
        afficher_options(
            [
                "Bilan financier par filiere",
                "Repartitions (sexe, statut, mode de paiement)",
                "Retards de paiement par filiere",
                "Generer le graphique des versements cumules (PNG)",
                "Retour au menu principal",
            ]
        )
        try:
            choix = demander_choix_menu(5)
            if choix == 5:
                return
            if choix == 1:
                annee = _demander_annee_filtre_facultative()
                bilan = calculer_bilan_filieres(service, annee_universitaire=annee)
                afficher_dataframe(bilan, titre="Bilan par filiere")
            elif choix == 2:
                annee = _demander_annee_filtre_facultative()
                rep = calculer_repartitions(service, annee_universitaire=annee)
                afficher_dataframe(rep["par_sexe"], titre="Inscrits par sexe")
                afficher_dataframe(rep["par_statut"], titre="Inscrits par statut")
                afficher_dataframe(
                    rep["par_mode_paiement"],
                    titre="Versements par mode de paiement",
                )
            elif choix == 3:
                annee = _demander_annee_filtre_facultative()
                retards = calculer_retards_par_filiere(
                    service,
                    annee_universitaire=annee,
                )
                afficher_dataframe(retards, titre="Retards par filiere")
            elif choix == 4:
                annee = _demander_annee_filtre_facultative()
                if annee is not None:
                    inscr_ids = {
                        i.numero
                        for i in service.stockage.lister_inscriptions()
                        if i.annee_universitaire == annee
                    }
                    versements = [
                        v
                        for v in service.stockage.lister_versements()
                        if v.numero_inscription in inscr_ids
                    ]
                else:
                    versements = service.stockage.lister_versements()
                chemin = demander_nom_fichier(
                    "Nom du fichier image",
                    NOM_GRAPHIQUE_DEFAUT,
                    ".png",
                    dossier_sorties,
                )
                cree = generer_graphique_versements(
                    versements,
                    chemin,
                    annee_universitaire=annee,
                )
                print(f"\nGraphique genere avec succes : {cree.resolve()}")
        except RahmaError as erreur:
            print(f"\nAttention : {erreur}")
        _pause_menu()


# =============================================================================
# 5. IMPORTER / EXPORTER
# =============================================================================


def _afficher_rapport_import(rapport: RapportImport) -> None:
    print("\n--- Resume de l'importation ---")
    print(f"Lignes lues     : {rapport.total_lignes}")
    print(f"Lignes reussies : {rapport.nb_reussis}")
    print(f"Lignes ignorees : {rapport.nb_ignores}")
    if rapport.erreurs:
        print("\nLignes fautives :")
        for numero_ligne, raison in rapport.erreurs:
            print(f"  - Ligne {numero_ligne} : {raison}")


def _menu_import_export(
    service: ServiceRahma,
    dossier_donnees: Path,
    dossier_sorties: Path,
) -> None:
    while True:
        effacer_ecran()
        afficher_entete_menu("IMPORTER / EXPORTER")
        afficher_options(
            [
                "Importer des filieres (CSV)",
                "Importer des etudiants (CSV)",
                "Importer des inscriptions (CSV)",
                "Importer des versements (CSV)",
                "Exporter la fiche d'un etudiant (JSON)",
                "Exporter le bilan par filiere (CSV)",
                "Exporter la liste des tranches en retard (CSV)",
                "Retour au menu principal",
            ]
        )
        try:
            choix = demander_choix_menu(8)
            if choix == 8:
                return
            if choix == 1:
                print(
                    "\nColonnes attendues : code;nom;frais;description;date_creation\n"
                    "Exemple de ligne   : INFO;Informatique;450000;Systemes;2025-09-01\n"
                    "Exemple de chemin  : donnees/filieres.csv ou C:\\Users\\Fatou\\Documents\\filieres.csv\n"
                )
                chemin = demander_chemin_import(dossier_donnees)
                _afficher_rapport_import(importer_filieres_csv(service, chemin))
            elif choix == 2:
                print(
                    "\nColonnes attendues : matricule;nom;prenom;sexe;date_naissance;telephone\n"
                    "Exemple de ligne   : ;Diallo;Fatou;FEMININ;12/04/2004;+22790000001\n"
                    "Exemple de chemin  : donnees/etudiants.csv ou C:\\Users\\Fatou\\Documents\\etudiants.csv\n"
                )
                chemin = demander_chemin_import(dossier_donnees)
                _afficher_rapport_import(importer_etudiants_csv(service, chemin))
            elif choix == 3:
                print(
                    "\nColonnes attendues : numero;matricule;code_filiere;annee_universitaire;date_inscription\n"
                    "Exemple de ligne   : INS-000001;2025-0001;INFO;2025-2026;10/10/2025\n"
                    "Exemple de chemin  : donnees/inscriptions.csv ou C:\\Users\\Fatou\\Documents\\inscriptions.csv\n"
                )
                chemin = demander_chemin_import(dossier_donnees)
                _afficher_rapport_import(importer_inscriptions_csv(service, chemin))
            elif choix == 4:
                print(
                    "\nColonnes attendues : numero;numero_inscription;montant;date_versement;mode_paiement;numero_recu\n"
                    "Exemple de ligne   : VER-000001;INS-000001;150000;15/10/2025;WAVE;REC-000001\n"
                    "Exemple de chemin  : donnees/versements.csv ou C:\\Users\\Fatou\\Documents\\versements.csv\n"
                )
                chemin = demander_chemin_import(dossier_donnees)
                _afficher_rapport_import(importer_versements_csv(service, chemin))
            elif choix == 5:
                etudiant = _rechercher_etudiant_interactif(service)
                situations = service.obtenir_situations_etudiant(etudiant.matricule)
                chemin = demander_nom_fichier(
                    "Nom du fichier JSON",
                    f"fiche_{etudiant.matricule}.json",
                    ".json",
                    dossier_sorties,
                )
                cree = exporter_fiche_etudiant_json(etudiant, situations, chemin)
                print(f"\nFiche exportee : {cree.resolve()}")
            elif choix == 6:
                annee = _demander_annee_filtre_facultative()
                bilan = calculer_bilan_filieres(service, annee_universitaire=annee)
                chemin = demander_nom_fichier(
                    "Nom du fichier CSV",
                    "bilan_filieres.csv",
                    ".csv",
                    dossier_sorties,
                )
                cree = exporter_bilan_filieres_csv(bilan, chemin)
                print(f"\nBilan exporte : {cree.resolve()}")
            elif choix == 7:
                annee = _demander_annee_filtre_facultative()
                lignes = service.lister_tranches_en_retard(annee_universitaire=annee)
                chemin = demander_nom_fichier(
                    "Nom du fichier CSV",
                    "tranches_retard.csv",
                    ".csv",
                    dossier_sorties,
                )
                cree = exporter_tranches_retard_csv(lignes, chemin)
                print(f"\nListe des retards exportee : {cree.resolve()}")
        except RahmaError as erreur:
            print(f"\nAttention : {erreur}")
        _pause_menu()


# =============================================================================
# POINT D'ENTREE PRINCIPAL
# =============================================================================


def lancer_application(racine: Path | None = None) -> int:
    """Lance la boucle principale de l'application console Rahma."""
    dossier_donnees, dossier_sorties = preparer_dossiers(racine=racine)
    _configurer_logging_app(dossier_sorties)
    stockage = creer_stockage("sqlite", racine=racine)
    service = ServiceRahma(stockage)

    try:
        effacer_ecran()
        afficher_banniere_bienvenue()
        attendre_entree()
        while True:
            effacer_ecran()
            afficher_entete_menu("RAHMA - MENU PRINCIPAL")
            afficher_options(
                [
                    "Gestion des filieres",
                    "Gestion des etudiants",
                    "Gestion des versements",
                    "Statistiques et graphique",
                    "Importer / Exporter",
                    "Quitter",
                ]
            )
            try:
                choix = demander_choix_menu(6)
            except RahmaError as erreur:
                print(f"\nAttention : {erreur}")
                _pause_menu()
                continue

            if choix == 1:
                _menu_filieres(service)
            elif choix == 2:
                _menu_etudiants(service)
            elif choix == 3:
                _menu_versements(service, dossier_sorties)
            elif choix == 4:
                _menu_statistiques(service, dossier_sorties)
            elif choix == 5:
                _menu_import_export(service, dossier_donnees, dossier_sorties)
            elif choix == 6:
                afficher_au_revoir()
                return 0
    except KeyboardInterrupt, EOFError:
        afficher_au_revoir()
        return 0
    finally:
        stockage.fermer()


def main() -> int:
    """Point d'entree declare dans pyproject.toml pour `uv run rahma`."""
    return lancer_application()


if __name__ == "__main__":
    sys.exit(main())
