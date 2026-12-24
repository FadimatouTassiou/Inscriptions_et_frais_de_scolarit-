# Conception technique de Rahma

## 1. Architecture en couches

Le projet suit une separation stricte des responsabilites dans `src/rahma/` :

- **`constantes.py`** : regroupe uniquement les reglages configurables (`MOIS_DEBUT_ANNEE`, `JOURS_ALERTE`, `FRAIS_MIN`, `FRAIS_MAX`, `AGE_MIN`, `AGE_MAX`, `NOMBRE_ESSAIS`, formats des identifiants, noms de dossiers). Aucune donnee metier n'est codee en dur.
- **`erreurs.py`** : definit `RahmaError` et ses sous-classes terminees par `Error`, dont `VersementIntrouvableError` et `StockageError`. Chaque exception porte un message simple en francais sans accent, directement affichable a l'utilisateur.
- **`modeles.py`** : contient les enumerations (`StrEnum`), les objets immuables (`Tranche`, `FiltreRecherche`, `SituationInscription`, `LigneRetard` avec `@dataclass(frozen=True)`) et les classes du domaine (`Filiere`, `Etudiant`, `Inscription`, `Versement`) dont les proprietes refusent toute donnee incoherente. Ce module ne contient ni `print`, ni `input`, ni SQL.
- **`echeances.py`** : fonctions pures pour calculer l'annee universitaire, ajouter des mois avec `calendar.monthrange` (gestion des fins de mois comme le 30 novembre + 3 mois) et calculer dynamiquement les 3 tranches cumulatives.
- **`stockage.py` et `stockage_sqlite.py`** : `Stockage(ABC)` definit le contrat abstrait de persistance (y compris `modifier_versement`). `StockageSQLite` l'implemente avec `sqlite3`, des requetes strictement parametrees (`?`), des cles primaires, cles etrangeres (`ON DELETE RESTRICT`) et contraintes `CHECK`. Toute erreur technique SQLite est journalisee via `logging` et traduite en `StockageError`.
- **`fabrique.py`** : applique le pattern Fabrique (`creer_stockage`) et cree automatiquement `donnees/`, `sorties/` et `sorties/recus/` au premier lancement.
- **`service.py`** : applique toutes les regles de gestion R1 a R16 et les operations automatiques A1 a A8, sans saisie ni affichage.
- **`recus.py`, `fichiers.py`, `statistiques.py`** : gerent les recus texte (`REC-000001.txt`, regeneration avec `CORRIGE le JJ/MM/AAAA`), les imports/exports CSV (`;` et `utf-8-sig`) et JSON, les calculs statistiques avec `pandas` (sans boucle `for`) et le graphique cumule `Matplotlib` avec le backend `Agg`.
- **`saisie.py`, `affichage.py`, `main.py`** : `saisie.py` est le seul module utilisant `input()` ; `affichage.py` gere les tableaux alignes, le nettoyage d'ecran et la banniere de bienvenue animee (ANSI 256 rose/fuchsia/or, desactivee hors terminal) ; `main.py` orchestre les 6 menus en capturant uniquement `RahmaError`, `KeyboardInterrupt` et `EOFError`.
- **`retards.py` et `donnees.py`** : points d'entree CLI separes (`rahma-retards` et `rahma-donnees`).

## 2. Diagramme de cas d'utilisation (DCU)

![Diagramme de cas d'utilisation de Rahma](docs/dcu_rahma.svg)

## 3. Diagramme de classes simplifie (UML)

```mermaid
classDiagram
    class Filiere {
        +str code
        +str nom
        +int frais
    }

    class Etudiant {
        +str matricule
        +str nom
        +str prenom
        +Sexe sexe
        +date date_naissance
        +str telephone
        +age(aujourd_hui) int
    }

    class Inscription {
        +str numero
        +str matricule
        +str code_filiere
        +str annee_universitaire
        +int frais_dus
        +date date_inscription
        +StatutInscription statut
    }

    class Versement {
        +str numero
        +str numero_inscription
        +int montant
        +date date_versement
        +ModePaiement mode_paiement
        +str numero_recu
    }

    class Tranche {
        <<calculee>>
        +int rang
        +date echeance
        +int seuil
        +EtatTranche etat
    }

    class Stockage {
        <<abstract>>
        +initialiser()
        +ajouter_*(...)
        +modifier_*(...)
        +obtenir_*(...)
        +lister_*(...)
    }

    class StockageSQLite {
        +Path chemin_base
    }

    class ServiceRahma {
        +Stockage stockage
        +inscrire_etudiant(...)
        +modifier_inscription(...)
        +enregistrer_versement(...)
        +modifier_versement(...)
        +obtenir_situation(...)
    }

    Stockage <|-- StockageSQLite : heritage
    ServiceRahma --> Stockage : utilise
    Filiere "1" --> "0..*" Inscription : code_filiere
    Etudiant "1" --> "0..*" Inscription : matricule
    Inscription "1" --> "0..*" Versement : numero_inscription
    Inscription ..> Tranche : calcule dynamiquement
```

## 4. Schema de la base de donnees SQLite

```mermaid
erDiagram
    FILIERES ||--o{ INSCRIPTIONS : "code_filiere (RESTRICT)"
    ETUDIANTS ||--o{ INSCRIPTIONS : "matricule (RESTRICT)"
    INSCRIPTIONS ||--o{ VERSEMENTS : "numero_inscription (RESTRICT)"

    FILIERES {
        TEXT code PK
        TEXT nom "NOT NULL"
        INTEGER frais "CHECK 1000..10000000"
        TEXT description "DEFAULT ''"
        TEXT date_creation "ISO AAAA-MM-JJ"
    }

    ETUDIANTS {
        TEXT matricule PK
        TEXT nom "NOT NULL"
        TEXT prenom "NOT NULL"
        TEXT sexe "CHECK FEMININ | MASCULIN"
        TEXT date_naissance "ISO AAAA-MM-JJ"
        TEXT telephone "NOT NULL"
    }

    INSCRIPTIONS {
        TEXT numero PK
        TEXT matricule FK "UNIQUE avec annee"
        TEXT code_filiere FK
        TEXT annee_universitaire "UNIQUE avec matricule"
        INTEGER frais_dus "CHECK 1000..10000000"
        TEXT date_inscription "ISO AAAA-MM-JJ"
        TEXT statut "CHECK EN_ATTENTE | VALIDEE | SOLDEE"
    }

    VERSEMENTS {
        TEXT numero PK
        TEXT numero_inscription FK
        INTEGER montant "CHECK > 0"
        TEXT date_versement "ISO AAAA-MM-JJ"
        TEXT mode_paiement "CHECK ESPECES | WAVE | ORANGE_MONEY | VIREMENT"
        TEXT numero_recu UK "NOT NULL UNIQUE"
    }
```

- **Integrite referentielle** : `PRAGMA foreign_keys = ON;` est active a chaque connexion, et toutes les cles etrangeres utilisent `ON DELETE RESTRICT`.
- **Unicite** : `UNIQUE (matricule, annee_universitaire)` garantit la regle R1 directement en base, et `numero_recu` est `UNIQUE` dans `versements`.
- **Tranches absentes de la base** : les tranches ne possedent volontairement aucune table SQL ; elles sont calculees dynamiquement par `echeances.py`.

## 5. Regles metier principales et absence de suppression

- **Tranches calculees (`Tranche`)** : les tranches ne sont jamais stockees en base. Elles sont recalculees a chaque consultation a partir de `frais_dus`, `date_inscription`, du total des versements et de `aujourd_hui` (`frais // 3`, `(2 * frais) // 3`, `frais`), ce qui evite toute desynchronisation.
- **Copie des frais (R6)** : `Inscription.frais_dus` copie `Filiere.frais` lors de l'inscription. Modifier les frais d'une filiere plus tard n'impacte que les nouvelles inscriptions.
- **Correction d'inscription (R15) et de versement (R16)** : la date d'inscription peut etre corrigee en respectant R11 et R12, et la filiere/annee uniquement s'il n'y a aucun versement. Un versement peut etre corrige (montant, date, mode) en reverifiant R3, R4 et R12 ; le statut est recalcule (il peut redescendre de `SOLDEE` a `VALIDEE`), le recu est regenere avec le meme numero et la mention `CORRIGE le JJ/MM/AAAA`, et chaque correction (ancienne et nouvelle valeur) est ecrite dans `sorties/rahma.log`.
- **Pourquoi aucune suppression n'est proposee** : dans un service de scolarite gerant de l'argent, supprimer un versement, une inscription, un etudiant lie ou une filiere detruirait la tracabilite comptable et les recus deja delivres. On corrige donc via R15 et R16 au lieu de supprimer.

## 6. Choix techniques (`pyproject.toml`, `mypy` et tests)

- **Python 3.14 et dependances** : `requires-python = ">=3.14,<3.15"` impose Python 3.14 conformement au cahier des charges. `pytest-cov` a ete retire de `[dependency-groups] dev` car non autorise par l'enseignant.
- **Couverture des tests sans `pytest-cov`** : la mesure automatique du pourcentage de couverture (objectif initial de 80 %) n'est plus executee depuis le retrait de `pytest-cov`. En remplacement, la suite `pytest` regroupe **41 cas de test** repartis sur les 7 fichiers de tests (`test_bases.py`, `test_echeances.py`, `test_modeles.py`, `test_recus_fichiers.py`, `test_saisie_et_taches.py`, `test_service.py`, `test_statistiques.py`), couvrant les regles R1 a R16, le filtre combine a 3 criteres, les imports/exports CSV/JSON, les recus, les statistiques, le graphique PNG et la tache `rahma-retards`.
- **`mypy` en mode strict** : `pyproject.toml` active `[tool.mypy] strict = true`. Comme `pandas` et `matplotlib` ne fournissent pas toujours des annotations de types completes selon l'environnement, nous ajoutons :

```toml
[[tool.mypy.overrides]]
module = ["pandas", "pandas.*", "matplotlib", "matplotlib.*"]
ignore_missing_imports = true
```

Tout le code de `src/rahma/` reste ainsi type strictement et verifie par `uv run mypy src` (et `uv run mypy .`) sans desactiver le mode strict sur nos propres modules.
