"""Interface abstraite pour le stockage des donnees de Rahma.

Le reste de l'application depend uniquement de cette classe abstraite,
sans connaitre les details techniques de SQLite ou d'un autre support.
"""

from abc import ABC, abstractmethod

from rahma.modeles import (
    Etudiant,
    Filiere,
    Inscription,
    StatutInscription,
    Versement,
)


class Stockage(ABC):
    """Contrat abstrait que tout systeme de stockage doit respecter."""

    @abstractmethod
    def initialiser(self) -> None:
        """Cree les structures necessaires (tables, index) si elles manquent."""

    @abstractmethod
    def fermer(self) -> None:
        """Ferme proprement la connexion au stockage."""

    # --- Filieres ---

    @abstractmethod
    def ajouter_filiere(self, filiere: Filiere) -> None:
        """Enregistre une nouvelle filiere."""

    @abstractmethod
    def modifier_filiere(self, filiere: Filiere) -> None:
        """Met a jour une filiere existante."""

    @abstractmethod
    def obtenir_filiere(self, code: str) -> Filiere | None:
        """Retourne une filiere par son code, ou None si introuvable."""

    @abstractmethod
    def lister_filieres(self) -> list[Filiere]:
        """Retourne toutes les filieres enregistrees."""

    @abstractmethod
    def rechercher_filieres(self, motif: str) -> list[Filiere]:
        """Recherche les filieres dont le code ou le nom contient le motif."""

    # --- Etudiants ---

    @abstractmethod
    def ajouter_etudiant(self, etudiant: Etudiant) -> None:
        """Enregistre un nouvel etudiant."""

    @abstractmethod
    def modifier_etudiant(self, etudiant: Etudiant) -> None:
        """Met a jour un etudiant existant (sans changer son matricule)."""

    @abstractmethod
    def obtenir_etudiant(self, matricule: str) -> Etudiant | None:
        """Retourne un etudiant par son matricule, ou None si introuvable."""

    @abstractmethod
    def lister_etudiants(self) -> list[Etudiant]:
        """Retourne tous les etudiants enregistres."""

    @abstractmethod
    def rechercher_etudiants(self, motif: str) -> list[Etudiant]:
        """Recherche par morceau de nom, prenom, matricule ou telephone."""

    @abstractmethod
    def prochain_ordre_matricule(self, annee: int) -> int:
        """Retourne le prochain numero d'ordre pour un matricule de cette annee."""

    # --- Inscriptions ---

    @abstractmethod
    def ajouter_inscription(self, inscription: Inscription) -> None:
        """Enregistre une nouvelle inscription."""

    @abstractmethod
    def modifier_inscription(self, inscription: Inscription) -> None:
        """Met a jour une inscription existante."""

    @abstractmethod
    def obtenir_inscription(self, numero: str) -> Inscription | None:
        """Retourne une inscription par son numero, ou None si introuvable."""

    @abstractmethod
    def obtenir_inscription_etudiant_annee(
        self,
        matricule: str,
        annee_universitaire: str,
    ) -> Inscription | None:
        """Retourne l'inscription d'un etudiant pour une annee donnee."""

    @abstractmethod
    def lister_inscriptions(self) -> list[Inscription]:
        """Retourne toutes les inscriptions enregistrees."""

    @abstractmethod
    def prochain_ordre_inscription(self) -> int:
        """Retourne le prochain numero d'ordre pour une inscription."""

    # --- Versements ---

    @abstractmethod
    def ajouter_versement(
        self,
        versement: Versement,
        nouveau_statut: StatutInscription,
    ) -> None:
        """Enregistre un versement et met a jour le statut de l'inscription."""

    @abstractmethod
    def modifier_versement(
        self,
        versement: Versement,
        nouveau_statut: StatutInscription,
    ) -> None:
        """Met a jour un versement existant et le statut de son inscription."""

    @abstractmethod
    def obtenir_versement(self, numero: str) -> Versement | None:
        """Retourne un versement par son numero, ou None si introuvable."""

    @abstractmethod
    def lister_versements(
        self,
        numero_inscription: str | None = None,
    ) -> list[Versement]:
        """Retourne tous les versements, ou ceux d'une inscription donnee."""

    @abstractmethod
    def total_verse_inscription(self, numero_inscription: str) -> int:
        """Retourne la somme des montants verses pour une inscription."""

    @abstractmethod
    def prochain_ordre_versement(self) -> int:
        """Retourne le prochain numero d'ordre pour un versement."""

    @abstractmethod
    def prochain_ordre_recu(self) -> int:
        """Retourne le prochain numero d'ordre pour un recu."""
