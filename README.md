# Rahma - Inscriptions et frais de scolarite

**Projet integrateur Programmation Python, Bachelor 3 (2026-2027)**
Universite Islamique du Niger - Departements d'Informatique et de Telecommunications
Enseignant : Mohamed Moubarak Samsoudine Boureima

**Sujet 1 : Inscriptions et frais de scolarite**
**Depot : [FadimatouTassiou/Inscriptions_et_frais_de_scolarit-](https://github.com/FadimatouTassiou/Inscriptions_et_frais_de_scolarit-)**

| Membre | Matricule (fictif) | GitHub |
| :--- | :--- | :--- |
| Fadimatou Tassiou | 2404028 | [FadimatouTassiou](https://github.com/FadimatouTassiou) |
| Maichatou MOCTAR SALEY | 2404019 | [hackmg05-bot](https://github.com/hackmg05-bot) |

---

## 1. Description du service gere

Le service de la scolarite enregistre chaque annee l'inscription administrative des etudiants dans une filiere et suit le paiement des frais, regles en trois tranches cumulatives (et non les notes).
L'application fonctionne dans un terminal propre via un menu interactif en 6 entrees et conserve ses donnees dans une base SQLite derriere une classe abstraite (`Stockage`).
Toute operation incoherente est refusee avec un message clair en francais sans jargon technique ni trace d'appels.
Elle genere des recus numerotes (`.txt`), des statistiques (`pandas`), un graphique cumule (`Matplotlib`), des imports/exports CSV et JSON, ainsi qu'une tache hebdomadaire (`rahma-retards`).
Toutes les donnees sont fictives.

## 2. Installation et lancement

### 2.1 Prerequis

[Git](https://git-scm.com/), un compte GitHub et [uv](https://docs.astral.sh/uv/). `uv` installe Python **3.14** et cree l'environnement virtuel `.venv` dans le projet.

| Systeme | Installation de uv |
| :--- | :--- |
| Windows (PowerShell) | `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 \| iex"` |
| Linux et macOS | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |

### 2.2 Cloner et installer

```bash
git clone https://github.com/FadimatouTassiou/Inscriptions_et_frais_de_scolarit-.git
cd Inscriptions_et_frais_de_scolarit-
uv sync
```

Au premier lancement, l'application cree automatiquement `donnees/rahma.db`, `sorties/` et `sorties/recus/` (ignores par `.gitignore`). Les 4 fichiers CSV fictifs de demonstration sont dans `donnees/`.

### 2.3 Lancer l'application et la tache automatique

```bash
uv run rahma-donnees   # (optionnel) regenere les 4 CSV fictifs dans donnees/
uv run rahma           # lance le menu interactif
uv run rahma-retards   # exporte les tranches en retard en CSV (code retour 0 ou 1)
```

Options de `rahma-retards` : `--sortie CHEMIN`, `--date AAAA-MM-JJ`, `--base CHEMIN`. Journal ecrit dans `sorties/rahma.log`.

- **Linux (`cron`, chaque lundi a 08h00)** :

```cron
0 8 * * 1 cd /chemin/vers/Inscriptions_et_frais_de_scolarit- && /chemin/vers/uv run rahma-retards >> /chemin/vers/Inscriptions_et_frais_de_scolarit-/sorties/cron.log 2>&1
```

- **Windows (Planificateur de taches)** :

```cmd
schtasks /Create /TN "RahmaRetardsHebdo" /TR "cmd /c cd /d C:\chemin\vers\Inscriptions_et_frais_de_scolarit- && uv run rahma-retards" /SC WEEKLY /D MON /ST 08:00
```

## 3. Fonctions de l'application (menus)

1. **Gestion des filieres** : ajouter, rechercher, lister (effectifs F/M, tris, filtre annee), modifier.
2. **Gestion des etudiants** : ajouter un etudiant, inscrire (recherche intelligente), rechercher, lister avec tris/filtres, modifier un etudiant, rechercher/lister les inscriptions, modifier une inscription (R15).
3. **Gestion des versements** : enregistrer un versement (recu `.txt` automatique), consulter la situation complete d'un etudiant, lister les versements avec filtres, modifier un versement (R16), afficher les tranches en retard, reimprimer un recu.
4. **Statistiques et graphique** : bilan par filiere, repartitions (sexe, statut, mode de paiement), retards par filiere, graphique PNG des versements cumules par mois dans `sorties/`.
5. **Importer / Exporter** : importer des CSV (filieres, etudiants, inscriptions, versements avec numeros des lignes fautives), exporter une fiche en JSON, le bilan ou les retards en CSV (`;`, `utf-8-sig`).
6. **Quitter** : sortie propre sans trace d'appels (comme `Ctrl+C` et `Ctrl+D`).

## 4. Regles de gestion

- **R1** : Un etudiant n'a qu'une seule inscription par annee universitaire.
- **R2** : L'etudiant et la filiere doivent exister avant de creer une inscription.
- **R3** : Un versement a un montant strictement positif en FCFA entiers et une date non future.
- **R4** : Le total des versements d'une inscription ne depasse jamais les frais dus.
- **R5** : Statut : `EN_ATTENTE` au depart, `VALIDEE` des que la tranche 1 est reglee, `SOLDEE` quand tout est paye.
- **R6** : Les frais dus sont copies depuis la filiere lors de l'inscription sans subir ses changements ulterieurs.
- **R7** : Le matricule (`AAAA-NNNN`) est unique et genere automatiquement.
- **R8** : Les frais d'une filiere sont des entiers compris entre `FRAIS_MIN` (1 000) et `FRAIS_MAX` (10 000 000) FCFA.
- **R9** : On ne peut plus ajouter de versement a une inscription deja `SOLDEE`.
- **R10** : L'annee universitaire respecte le format `AAAA-AAAA` avec la deuxieme annee egale a la premiere + 1.
- **R11** : En saisie normale, seule l'annee en cours ou suivante est permise et la date d'inscription n'est pas dans le passe.
- **R12** : La date d'un versement est comprise entre la date d'inscription et la date du jour.
- **R13** : La date de naissance n'est pas dans le futur et l'age reste entre `AGE_MIN` (15 ans) et `AGE_MAX` (70 ans).
- **R14** : Les frais sont suivis en 3 tranches cumulatives calculees (`frais // 3`, `(2 * frais) // 3`, `frais`) avec echeances a +3, +6 et +9 mois et alerte a 15 jours.
- **R15** : Une inscription soldee ne se modifie pas ; sa date peut etre corrigee (R11, R12) et sa filiere/annee uniquement s'il n'y a aucun versement.
- **R16** : Un versement peut etre modifie (montant, date, mode) en reverifiant R3, R4 et R12, en recalculant le statut, en regenerant le recu avec le meme numero (`CORRIGE le JJ/MM/AAAA`) et en journalisant l'operation.

## 5. Organisation du code (`src/rahma/`)

- `constantes.py` : regroupe uniquement les reglages configurables (aucune donnee metier).
- `erreurs.py` : definit `RahmaError` et toutes les exceptions metier et techniques (`StockageError`, `VersementIntrouvableError`, etc.).
- `modeles.py` : enumerations (`StrEnum`), dataclasses `frozen` et classes du domaine sans `print`, `input` ni SQL.
- `echeances.py` : fonctions pures pour les annees universitaires, l'ajout de mois et les 3 tranches calculees.
- `stockage.py` : classe abstraite `Stockage(ABC)` fixant le contrat de persistance.
- `stockage_sqlite.py` : implementation SQLite avec requetes parametrees (`?`), PK, FK et contraintes `CHECK`.
- `fabrique.py` : pattern Fabrique et creation automatique des dossiers locaux.
- `service.py` : applique les regles R1 a R16 et les operations automatiques A1 a A8 sans saisie ni affichage.
- `recus.py` : genere, reimprime et regenere les recus numerotes (avec mention `CORRIGE le JJ/MM/AAAA`).
- `fichiers.py` : imports CSV controles (numero de ligne en erreur) et exports CSV (`;`, `utf-8-sig`) / JSON.
- `statistiques.py` : calculs `pandas` sans boucle `for` et graphique `Matplotlib` en mode `Agg`.
- `saisie.py` : seul module utilisant `input()`, avec controles immediats et 3 essais maximum.
- `affichage.py` : tableaux alignes, fiche situation et nettoyage d'ecran Windows/Linux.
- `retards.py` : tache automatique hebdomadaire (`argparse`, `logging`, code retour 0/1).
- `donnees.py` : script de generation des 4 CSV de demonstration fictifs.
- `main.py` : menus interactifs capturant uniquement `RahmaError`, `KeyboardInterrupt` et `EOFError`.

## 6. Tests et qualite

```bash
uv run pytest
uv run ruff check
uv run ruff format --check
uv run mypy src
```

- Suite de tests : **41 tests executes** dans `tests/` sur bases et fichiers temporaires (`tmp_path`), couvrant R1 a R16, le filtre combine a 3 criteres, les saisies controlees, les recus, les exports/imports, les statistiques, le graphique, les donnees de demo et `rahma-retards`.
- Bibliotheques : `pandas`, `matplotlib`, `requests` (execution) ; `pytest`, `ruff`, `mypy` (developpement). `pytest-cov` a ete retire car non autorise par l'enseignant.

## 7. Repartition du travail

- **Membre A (Fadimatou Tassiou)** : mise en route du depot (`main`/`develop`, `pyproject.toml`, `.gitignore`), `constantes.py`, `erreurs.py`, `modeles.py`, `stockage.py`, `stockage_sqlite.py`, `fabrique.py`, `recus.py`, `fichiers.py`, `statistiques.py`, `main.py`, correctifs R15/R16 et `StockageError`/`VersementIntrouvableError`.
- **Membre B (Maichatou MOCTAR SALEY)** : documentation membre B dans `README.md`, `echeances.py`, `service.py`, `conftest.py`, `test_service.py` (incluant le test filtre 3 criteres et R15/R16), `saisie.py`, `affichage.py`, `retards.py`, `donnees.py`, `test_saisie_et_taches.py` et recette complete bout-en-bout.

## 8. Limites connues et extensions realisees

- **Extensions realisees** : echeancier de 3 tranches avec dates limites et alerte a 15 jours (R14) ; recus de versement numerotes en `.txt` avec regeneration sur correction (R16).
- **Limites connues** : aucune suppression d'enregistrement (choix de tracabilite comptable explique dans `CONCEPTION.md`) ; pas de gestion de notes ni de reductions ; interface console uniquement ; mesure automatique de couverture retiree suite au refus de `pytest-cov`.