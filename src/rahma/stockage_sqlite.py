"""Implementation SQLite du stockage de l'application Rahma.

Toutes les requetes SQL sont strictement parametrees avec des '?'
pour empecher toute injection SQL et gerer les caracteres speciaux.
Les erreurs techniques SQLite sont journalisees et traduites en
exceptions simples de l'application.
"""

import logging
import sqlite3
from datetime import date
from pathlib import Path

from rahma.erreurs import (
    EtudiantIntrouvableError,
    FiliereDejaExistanteError,
    FiliereIntrouvableError,
    InscriptionDejaExistanteError,
    RahmaError,
    StockageError,
    VersementIntrouvableError,
)
from rahma.modeles import (
    Etudiant,
    Filiere,
    Inscription,
    ModePaiement,
    Sexe,
    StatutInscription,
    Versement,
)
from rahma.stockage import Stockage

journal = logging.getLogger(__name__)


def _echapper_like(motif: str) -> str:
    """Echappe les caracteres speciaux SQL LIKE (% et _ et \\)."""
    return motif.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _extraire_ordre_fin(identifiant: str) -> int:
    """Extrait le numero final d'un identifiant du type PREFIXE-000123."""
    if "-" not in identifiant:
        return 0
    morceau = identifiant.rsplit("-", maxsplit=1)[-1]
    if all("0" <= c <= "9" for c in morceau) and morceau:
        return int(morceau)
    return 0


class StockageSQLite(Stockage):
    """Stockage persistant base sur SQLite avec requetes parametrees."""

    def __init__(self, chemin_base: Path) -> None:
        self.chemin_base = chemin_base
        self._connexion: sqlite3.Connection | None = None

    def _obtenir_connexion(self) -> sqlite3.Connection:
        """Ouvre la connexion SQLite si besoin et active les cles etrangeres."""
        if self._connexion is None:
            try:
                self.chemin_base.parent.mkdir(parents=True, exist_ok=True)
                connexion = sqlite3.connect(self.chemin_base)
                connexion.row_factory = sqlite3.Row
                connexion.execute("PRAGMA foreign_keys = ON;")
                self._connexion = connexion
            except (sqlite3.Error, OSError) as erreur:
                journal.error("Impossible d'ouvrir la base SQLite : %s", erreur)
                raise StockageError(
                    "Impossible d'acceder a la base de donnees locale."
                ) from erreur
        return self._connexion

    def initialiser(self) -> None:
        """Cree les tables avec cles primaires, etrangeres et contraintes CHECK."""
        connexion = self._obtenir_connexion()
        try:
            with connexion:
                connexion.execute(
                    """
                    CREATE TABLE IF NOT EXISTS filieres (
                        code TEXT PRIMARY KEY,
                        nom TEXT NOT NULL,
                        frais INTEGER NOT NULL CHECK (frais >= 1000 AND frais <= 10000000),
                        description TEXT NOT NULL DEFAULT '',
                        date_creation TEXT NOT NULL
                    );
                    """
                )
                connexion.execute(
                    """
                    CREATE TABLE IF NOT EXISTS etudiants (
                        matricule TEXT PRIMARY KEY,
                        nom TEXT NOT NULL,
                        prenom TEXT NOT NULL,
                        sexe TEXT NOT NULL CHECK (sexe IN ('FEMININ', 'MASCULIN')),
                        date_naissance TEXT NOT NULL,
                        telephone TEXT NOT NULL
                    );
                    """
                )
                connexion.execute(
                    """
                    CREATE TABLE IF NOT EXISTS inscriptions (
                        numero TEXT PRIMARY KEY,
                        matricule TEXT NOT NULL,
                        code_filiere TEXT NOT NULL,
                        annee_universitaire TEXT NOT NULL,
                        frais_dus INTEGER NOT NULL CHECK (frais_dus >= 1000 AND frais_dus <= 10000000),
                        date_inscription TEXT NOT NULL,
                        statut TEXT NOT NULL CHECK (statut IN ('EN_ATTENTE', 'VALIDEE', 'SOLDEE')),
                        UNIQUE (matricule, annee_universitaire),
                        FOREIGN KEY (matricule) REFERENCES etudiants (matricule) ON DELETE RESTRICT,
                        FOREIGN KEY (code_filiere) REFERENCES filieres (code) ON DELETE RESTRICT
                    );
                    """
                )
                connexion.execute(
                    """
                    CREATE TABLE IF NOT EXISTS versements (
                        numero TEXT PRIMARY KEY,
                        numero_inscription TEXT NOT NULL,
                        montant INTEGER NOT NULL CHECK (montant > 0),
                        date_versement TEXT NOT NULL,
                        mode_paiement TEXT NOT NULL CHECK (
                            mode_paiement IN ('ESPECES', 'WAVE', 'ORANGE_MONEY', 'VIREMENT')
                        ),
                        numero_recu TEXT NOT NULL UNIQUE,
                        FOREIGN KEY (numero_inscription) REFERENCES inscriptions (numero) ON DELETE RESTRICT
                    );
                    """
                )
        except sqlite3.Error as erreur:
            journal.error("Erreur lors de l'initialisation SQLite : %s", erreur)
            raise StockageError(
                "La creation des tables de la base de donnees a echoue."
            ) from erreur

    def fermer(self) -> None:
        """Ferme proprement la connexion SQLite."""
        if self._connexion is not None:
            try:
                self._connexion.close()
            except sqlite3.Error as erreur:
                journal.error("Erreur a la fermeture SQLite : %s", erreur)
            finally:
                self._connexion = None

    # --- Conversions internes ligne SQL -> objet du domaine ---

    def _ligne_vers_filiere(self, ligne: sqlite3.Row) -> Filiere:
        return Filiere(
            code=str(ligne["code"]),
            nom=str(ligne["nom"]),
            frais=int(ligne["frais"]),
            description=str(ligne["description"]),
            date_creation=date.fromisoformat(str(ligne["date_creation"])),
        )

    def _ligne_vers_etudiant(self, ligne: sqlite3.Row) -> Etudiant:
        date_naiss = date.fromisoformat(str(ligne["date_naissance"]))
        # On passe une date de reference coherente avec la date de naissance
        # deja enregistree pour recharger des donnees historiques sans blocage.
        reference = date(
            date_naiss.year + 20, date_naiss.month, min(date_naiss.day, 28)
        )
        return Etudiant(
            matricule=str(ligne["matricule"]),
            nom=str(ligne["nom"]),
            prenom=str(ligne["prenom"]),
            sexe=Sexe(str(ligne["sexe"])),
            date_naissance=date_naiss,
            telephone=str(ligne["telephone"]),
            aujourd_hui=reference,
        )

    def _ligne_vers_inscription(self, ligne: sqlite3.Row) -> Inscription:
        return Inscription(
            numero=str(ligne["numero"]),
            matricule=str(ligne["matricule"]),
            code_filiere=str(ligne["code_filiere"]),
            annee_universitaire=str(ligne["annee_universitaire"]),
            frais_dus=int(ligne["frais_dus"]),
            date_inscription=date.fromisoformat(str(ligne["date_inscription"])),
            statut=StatutInscription(str(ligne["statut"])),
        )

    def _ligne_vers_versement(self, ligne: sqlite3.Row) -> Versement:
        date_vers = date.fromisoformat(str(ligne["date_versement"]))
        return Versement(
            numero=str(ligne["numero"]),
            numero_inscription=str(ligne["numero_inscription"]),
            montant=int(ligne["montant"]),
            date_versement=date_vers,
            mode_paiement=ModePaiement(str(ligne["mode_paiement"])),
            numero_recu=str(ligne["numero_recu"]),
            aujourd_hui=date_vers,
        )

    # --- Filieres ---

    def ajouter_filiere(self, filiere: Filiere) -> None:
        connexion = self._obtenir_connexion()
        try:
            with connexion:
                connexion.execute(
                    """
                    INSERT INTO filieres (code, nom, frais, description, date_creation)
                    VALUES (?, ?, ?, ?, ?);
                    """,
                    (
                        filiere.code,
                        filiere.nom,
                        filiere.frais,
                        filiere.description,
                        filiere.date_creation.isoformat(),
                    ),
                )
        except sqlite3.IntegrityError as erreur:
            journal.warning("Doublon filiere (%s) : %s", filiere.code, erreur)
            raise FiliereDejaExistanteError(
                f"Cette filiere existe deja (code {filiere.code})."
            ) from erreur
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite ajout filiere : %s", erreur)
            raise StockageError("Impossible d'enregistrer la filiere.") from erreur

    def modifier_filiere(self, filiere: Filiere) -> None:
        connexion = self._obtenir_connexion()
        try:
            with connexion:
                curseur = connexion.execute(
                    """
                    UPDATE filieres
                    SET nom = ?, frais = ?, description = ?
                    WHERE code = ?;
                    """,
                    (
                        filiere.nom,
                        filiere.frais,
                        filiere.description,
                        filiere.code,
                    ),
                )
            if curseur.rowcount == 0:
                raise FiliereIntrouvableError(
                    f"Filiere introuvable (code {filiere.code})."
                )
        except FiliereIntrouvableError:
            raise
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite modification filiere : %s", erreur)
            raise StockageError("Impossible de modifier la filiere.") from erreur

    def obtenir_filiere(self, code: str) -> Filiere | None:
        connexion = self._obtenir_connexion()
        try:
            curseur = connexion.execute(
                """
                SELECT code, nom, frais, description, date_creation
                FROM filieres
                WHERE code = ?;
                """,
                (code.strip().upper(),),
            )
            ligne = curseur.fetchone()
            return self._ligne_vers_filiere(ligne) if ligne is not None else None
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite lecture filiere : %s", erreur)
            raise StockageError("Impossible de lire la filiere.") from erreur

    def lister_filieres(self) -> list[Filiere]:
        connexion = self._obtenir_connexion()
        try:
            curseur = connexion.execute(
                """
                SELECT code, nom, frais, description, date_creation
                FROM filieres
                ORDER BY code ASC;
                """
            )
            return [self._ligne_vers_filiere(ligne) for ligne in curseur.fetchall()]
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite liste filieres : %s", erreur)
            raise StockageError(
                "Impossible de charger la liste des filieres."
            ) from erreur

    def rechercher_filieres(self, motif: str) -> list[Filiere]:
        connexion = self._obtenir_connexion()
        motif_like = f"%{_echapper_like(motif.strip().lower())}%"
        try:
            curseur = connexion.execute(
                """
                SELECT code, nom, frais, description, date_creation
                FROM filieres
                WHERE LOWER(code) LIKE ? ESCAPE '\\'
                   OR LOWER(nom) LIKE ? ESCAPE '\\'
                ORDER BY code ASC;
                """,
                (motif_like, motif_like),
            )
            return [self._ligne_vers_filiere(ligne) for ligne in curseur.fetchall()]
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite recherche filieres : %s", erreur)
            raise StockageError("La recherche de filieres a echoue.") from erreur

    # --- Etudiants ---

    def ajouter_etudiant(self, etudiant: Etudiant) -> None:
        connexion = self._obtenir_connexion()
        try:
            with connexion:
                connexion.execute(
                    """
                    INSERT INTO etudiants (
                        matricule, nom, prenom, sexe, date_naissance, telephone
                    )
                    VALUES (?, ?, ?, ?, ?, ?);
                    """,
                    (
                        etudiant.matricule,
                        etudiant.nom,
                        etudiant.prenom,
                        etudiant.sexe.value,
                        etudiant.date_naissance.isoformat(),
                        etudiant.telephone,
                    ),
                )
        except sqlite3.IntegrityError as erreur:
            journal.warning("Doublon matricule (%s) : %s", etudiant.matricule, erreur)
            raise RahmaError(
                f"Un etudiant avec le matricule {etudiant.matricule} existe deja."
            ) from erreur
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite ajout etudiant : %s", erreur)
            raise StockageError("Impossible d'enregistrer l'etudiant.") from erreur

    def modifier_etudiant(self, etudiant: Etudiant) -> None:
        connexion = self._obtenir_connexion()
        try:
            with connexion:
                curseur = connexion.execute(
                    """
                    UPDATE etudiants
                    SET nom = ?, prenom = ?, sexe = ?, date_naissance = ?, telephone = ?
                    WHERE matricule = ?;
                    """,
                    (
                        etudiant.nom,
                        etudiant.prenom,
                        etudiant.sexe.value,
                        etudiant.date_naissance.isoformat(),
                        etudiant.telephone,
                        etudiant.matricule,
                    ),
                )
            if curseur.rowcount == 0:
                raise EtudiantIntrouvableError(
                    f"Etudiant introuvable (matricule {etudiant.matricule})."
                )
        except EtudiantIntrouvableError:
            raise
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite modification etudiant : %s", erreur)
            raise StockageError("Impossible de modifier l'etudiant.") from erreur

    def obtenir_etudiant(self, matricule: str) -> Etudiant | None:
        connexion = self._obtenir_connexion()
        try:
            curseur = connexion.execute(
                """
                SELECT matricule, nom, prenom, sexe, date_naissance, telephone
                FROM etudiants
                WHERE matricule = ?;
                """,
                (matricule.strip().upper(),),
            )
            ligne = curseur.fetchone()
            return self._ligne_vers_etudiant(ligne) if ligne is not None else None
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite lecture etudiant : %s", erreur)
            raise StockageError(
                "Impossible de lire les informations de l'etudiant."
            ) from erreur

    def lister_etudiants(self) -> list[Etudiant]:
        connexion = self._obtenir_connexion()
        try:
            curseur = connexion.execute(
                """
                SELECT matricule, nom, prenom, sexe, date_naissance, telephone
                FROM etudiants
                ORDER BY nom ASC, prenom ASC;
                """
            )
            return [self._ligne_vers_etudiant(ligne) for ligne in curseur.fetchall()]
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite liste etudiants : %s", erreur)
            raise StockageError(
                "Impossible de charger la liste des etudiants."
            ) from erreur

    def rechercher_etudiants(self, motif: str) -> list[Etudiant]:
        connexion = self._obtenir_connexion()
        motif_nettoye = motif.strip().lower()
        if not motif_nettoye:
            return []
        motif_like = f"%{_echapper_like(motif_nettoye)}%"
        try:
            curseur = connexion.execute(
                """
                SELECT matricule, nom, prenom, sexe, date_naissance, telephone
                FROM etudiants
                WHERE LOWER(matricule) LIKE ? ESCAPE '\\'
                   OR LOWER(nom) LIKE ? ESCAPE '\\'
                   OR LOWER(prenom) LIKE ? ESCAPE '\\'
                   OR LOWER(telephone) LIKE ? ESCAPE '\\'
                   OR LOWER(nom || ' ' || prenom) LIKE ? ESCAPE '\\'
                   OR LOWER(prenom || ' ' || nom) LIKE ? ESCAPE '\\'
                ORDER BY nom ASC, prenom ASC;
                """,
                (
                    motif_like,
                    motif_like,
                    motif_like,
                    motif_like,
                    motif_like,
                    motif_like,
                ),
            )
            return [self._ligne_vers_etudiant(ligne) for ligne in curseur.fetchall()]
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite recherche etudiants : %s", erreur)
            raise StockageError("La recherche d'etudiant a echoue.") from erreur

    def prochain_ordre_matricule(self, annee: int) -> int:
        connexion = self._obtenir_connexion()
        prefixe_like = f"{annee}-%"
        try:
            curseur = connexion.execute(
                """
                SELECT matricule
                FROM etudiants
                WHERE matricule LIKE ? ESCAPE '\\';
                """,
                (prefixe_like,),
            )
            ordres = [
                _extraire_ordre_fin(str(ligne["matricule"]))
                for ligne in curseur.fetchall()
            ]
            return (max(ordres) if ordres else 0) + 1
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite ordre matricule : %s", erreur)
            raise StockageError(
                "Impossible de generer le prochain matricule."
            ) from erreur

    # --- Inscriptions ---

    def ajouter_inscription(self, inscription: Inscription) -> None:
        connexion = self._obtenir_connexion()
        try:
            with connexion:
                connexion.execute(
                    """
                    INSERT INTO inscriptions (
                        numero, matricule, code_filiere, annee_universitaire,
                        frais_dus, date_inscription, statut
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        inscription.numero,
                        inscription.matricule,
                        inscription.code_filiere,
                        inscription.annee_universitaire,
                        inscription.frais_dus,
                        inscription.date_inscription.isoformat(),
                        inscription.statut.value,
                    ),
                )
        except sqlite3.IntegrityError as erreur:
            journal.warning(
                "Contrainte inscription (%s) : %s", inscription.numero, erreur
            )
            raise InscriptionDejaExistanteError(
                f"Cet etudiant est deja inscrit pour l'annee {inscription.annee_universitaire}."
            ) from erreur
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite ajout inscription : %s", erreur)
            raise StockageError("Impossible d'enregistrer l'inscription.") from erreur

    def modifier_inscription(self, inscription: Inscription) -> None:
        connexion = self._obtenir_connexion()
        try:
            with connexion:
                curseur = connexion.execute(
                    """
                    UPDATE inscriptions
                    SET code_filiere = ?, annee_universitaire = ?,
                        frais_dus = ?, date_inscription = ?, statut = ?
                    WHERE numero = ?;
                    """,
                    (
                        inscription.code_filiere,
                        inscription.annee_universitaire,
                        inscription.frais_dus,
                        inscription.date_inscription.isoformat(),
                        inscription.statut.value,
                        inscription.numero,
                    ),
                )
            if curseur.rowcount == 0:
                raise RahmaError(f"Inscription introuvable ({inscription.numero}).")
        except sqlite3.IntegrityError as erreur:
            journal.warning("Contrainte modification inscription : %s", erreur)
            raise InscriptionDejaExistanteError(
                f"Cet etudiant a deja une inscription pour l'annee {inscription.annee_universitaire}."
            ) from erreur
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite modification inscription : %s", erreur)
            raise StockageError("Impossible de modifier l'inscription.") from erreur

    def obtenir_inscription(self, numero: str) -> Inscription | None:
        connexion = self._obtenir_connexion()
        try:
            curseur = connexion.execute(
                """
                SELECT numero, matricule, code_filiere, annee_universitaire,
                       frais_dus, date_inscription, statut
                FROM inscriptions
                WHERE numero = ?;
                """,
                (numero.strip().upper(),),
            )
            ligne = curseur.fetchone()
            return self._ligne_vers_inscription(ligne) if ligne is not None else None
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite lecture inscription : %s", erreur)
            raise StockageError("Impossible de lire l'inscription.") from erreur

    def obtenir_inscription_etudiant_annee(
        self,
        matricule: str,
        annee_universitaire: str,
    ) -> Inscription | None:
        connexion = self._obtenir_connexion()
        try:
            curseur = connexion.execute(
                """
                SELECT numero, matricule, code_filiere, annee_universitaire,
                       frais_dus, date_inscription, statut
                FROM inscriptions
                WHERE matricule = ? AND annee_universitaire = ?;
                """,
                (matricule.strip().upper(), annee_universitaire.strip()),
            )
            ligne = curseur.fetchone()
            return self._ligne_vers_inscription(ligne) if ligne is not None else None
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite lecture inscription annee : %s", erreur)
            raise StockageError(
                "Impossible de verifier l'inscription de l'etudiant."
            ) from erreur

    def lister_inscriptions(self) -> list[Inscription]:
        connexion = self._obtenir_connexion()
        try:
            curseur = connexion.execute(
                """
                SELECT numero, matricule, code_filiere, annee_universitaire,
                       frais_dus, date_inscription, statut
                FROM inscriptions
                ORDER BY date_inscription DESC, numero DESC;
                """
            )
            return [self._ligne_vers_inscription(ligne) for ligne in curseur.fetchall()]
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite liste inscriptions : %s", erreur)
            raise StockageError(
                "Impossible de charger la liste des inscriptions."
            ) from erreur

    def prochain_ordre_inscription(self) -> int:
        connexion = self._obtenir_connexion()
        try:
            curseur = connexion.execute("SELECT numero FROM inscriptions;")
            ordres = [
                _extraire_ordre_fin(str(ligne["numero"]))
                for ligne in curseur.fetchall()
            ]
            return (max(ordres) if ordres else 0) + 1
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite ordre inscription : %s", erreur)
            raise StockageError(
                "Impossible de generer le numero d'inscription."
            ) from erreur

    # --- Versements ---

    def ajouter_versement(
        self,
        versement: Versement,
        nouveau_statut: StatutInscription,
    ) -> None:
        connexion = self._obtenir_connexion()
        try:
            with connexion:
                connexion.execute(
                    """
                    INSERT INTO versements (
                        numero, numero_inscription, montant, date_versement,
                        mode_paiement, numero_recu
                    )
                    VALUES (?, ?, ?, ?, ?, ?);
                    """,
                    (
                        versement.numero,
                        versement.numero_inscription,
                        versement.montant,
                        versement.date_versement.isoformat(),
                        versement.mode_paiement.value,
                        versement.numero_recu,
                    ),
                )
                connexion.execute(
                    """
                    UPDATE inscriptions
                    SET statut = ?
                    WHERE numero = ?;
                    """,
                    (nouveau_statut.value, versement.numero_inscription),
                )
        except sqlite3.IntegrityError as erreur:
            journal.warning("Contrainte versement (%s) : %s", versement.numero, erreur)
            raise RahmaError(
                "Impossible d'enregistrer ce versement (doublon ou inscription invalide)."
            ) from erreur
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite ajout versement : %s", erreur)
            raise StockageError("Impossible d'enregistrer le versement.") from erreur

    def modifier_versement(
        self,
        versement: Versement,
        nouveau_statut: StatutInscription,
    ) -> None:
        connexion = self._obtenir_connexion()
        try:
            with connexion:
                curseur = connexion.execute(
                    """
                    UPDATE versements
                    SET montant = ?, date_versement = ?, mode_paiement = ?
                    WHERE numero = ?;
                    """,
                    (
                        versement.montant,
                        versement.date_versement.isoformat(),
                        versement.mode_paiement.value,
                        versement.numero,
                    ),
                )
                if curseur.rowcount == 0:
                    raise VersementIntrouvableError(
                        f"Aucun versement trouve avec le numero {versement.numero}."
                    )
                connexion.execute(
                    """
                    UPDATE inscriptions
                    SET statut = ?
                    WHERE numero = ?;
                    """,
                    (nouveau_statut.value, versement.numero_inscription),
                )
        except VersementIntrouvableError:
            raise
        except sqlite3.IntegrityError as erreur:
            journal.warning(
                "Contrainte modification versement (%s) : %s",
                versement.numero,
                erreur,
            )
            raise RahmaError(
                "Modification du versement refusee par les regles de la base."
            ) from erreur
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite modification versement : %s", erreur)
            raise StockageError("Impossible de modifier le versement.") from erreur

    def obtenir_versement(self, numero: str) -> Versement | None:
        connexion = self._obtenir_connexion()
        try:
            curseur = connexion.execute(
                """
                SELECT numero, numero_inscription, montant, date_versement,
                       mode_paiement, numero_recu
                FROM versements
                WHERE numero = ?;
                """,
                (numero.strip().upper(),),
            )
            ligne = curseur.fetchone()
            return self._ligne_vers_versement(ligne) if ligne is not None else None
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite lecture versement : %s", erreur)
            raise StockageError("Impossible de lire le versement.") from erreur

    def lister_versements(
        self,
        numero_inscription: str | None = None,
    ) -> list[Versement]:
        connexion = self._obtenir_connexion()
        try:
            if numero_inscription is not None:
                curseur = connexion.execute(
                    """
                    SELECT numero, numero_inscription, montant, date_versement,
                           mode_paiement, numero_recu
                    FROM versements
                    WHERE numero_inscription = ?
                    ORDER BY date_versement ASC, numero ASC;
                    """,
                    (numero_inscription.strip().upper(),),
                )
            else:
                curseur = connexion.execute(
                    """
                    SELECT numero, numero_inscription, montant, date_versement,
                           mode_paiement, numero_recu
                    FROM versements
                    ORDER BY date_versement ASC, numero ASC;
                    """
                )
            return [self._ligne_vers_versement(ligne) for ligne in curseur.fetchall()]
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite liste versements : %s", erreur)
            raise StockageError(
                "Impossible de charger la liste des versements."
            ) from erreur

    def total_verse_inscription(self, numero_inscription: str) -> int:
        connexion = self._obtenir_connexion()
        try:
            curseur = connexion.execute(
                """
                SELECT COALESCE(SUM(montant), 0) AS total
                FROM versements
                WHERE numero_inscription = ?;
                """,
                (numero_inscription.strip().upper(),),
            )
            ligne = curseur.fetchone()
            return int(ligne["total"]) if ligne is not None else 0
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite somme versements : %s", erreur)
            raise StockageError("Impossible de calculer le total verse.") from erreur

    def prochain_ordre_versement(self) -> int:
        connexion = self._obtenir_connexion()
        try:
            curseur = connexion.execute("SELECT numero FROM versements;")
            ordres = [
                _extraire_ordre_fin(str(ligne["numero"]))
                for ligne in curseur.fetchall()
            ]
            return (max(ordres) if ordres else 0) + 1
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite ordre versement : %s", erreur)
            raise StockageError(
                "Impossible de generer le numero de versement."
            ) from erreur

    def prochain_ordre_recu(self) -> int:
        connexion = self._obtenir_connexion()
        try:
            curseur = connexion.execute("SELECT numero_recu FROM versements;")
            ordres = [
                _extraire_ordre_fin(str(ligne["numero_recu"]))
                for ligne in curseur.fetchall()
            ]
            return (max(ordres) if ordres else 0) + 1
        except sqlite3.Error as erreur:
            journal.error("Erreur SQLite ordre recu : %s", erreur)
            raise StockageError("Impossible de generer le numero de recu.") from erreur
