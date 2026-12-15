# Rahma - Inscriptions et frais de scolarite

**Projet integrateur Programmation Python, Bachelor 3 (2026-2027)**
Universite Islamique du Niger - Departements d'Informatique et de Telecommunications
Enseignant : Mohamed Moubarak Samsoudine Boureima

**Sujet 1 : Inscriptions et frais de scolarite**
**Depot : [FadimatouTassiou/Inscriptions_et_frais_de_scolarit-](https://github.com/FadimatouTassiou/Inscriptions_et_frais_de_scolarit-)**

| Membre | GitHub |
| :--- | :--- |
| Fadimatou Tassiou | [FadimatouTassiou](https://github.com/FadimatouTassiou) |
| Maïchatou MOCTAR SALEY (2404019) | [hackmg05-bot](https://github.com/hackmg05-bot) |


---

## 1. Description

Le service de la scolarite enregistre chaque annee l'inscription administrative des etudiants dans une filiere et suit le paiement des frais, regles en trois tranches cumulatives.
L'application fonctionne dans un terminal propre, par un menu interactif. Elle conserve ses donnees dans une base SQLite derriere une classe abstraite et refuse toute operation incoherente avec un message clair sans jargon technique.
Elle genere des recus numerotes (`.txt`), des statistiques de recouvrement (`pandas`), un graphique des versements cumules par mois (`Matplotlib`), des imports/exports CSV et JSON, ainsi qu'une tache automatique hebdomadaire (`rahma-retards`) qui exporte en CSV les etudiants en retard de paiement.
Toutes les donnees sont fictives.

### Regles de gestion retenues

- **R1** : Un etudiant n'a qu'une seule inscription par annee universitaire.
- **R2** : L'etudiant et la filiere doivent exister avant de creer une inscription.
- **R3** : Un versement a un montant strictement positif (en FCFA entiers) et une date non future.
- **R4** : Le total des versements d'une inscription ne depasse jamais les frais dus.
- **R5** : Statut de l'inscription : `EN_ATTENTE` au depart, `VALIDEE` des que la tranche 1 est reglee, `SOLDEE` quand tout est paye.
- **R6** : Les frais dus sont copies depuis la filiere au moment de l'inscription ; modifier les frais d'une filiere ne touche pas les inscriptions deja creees.
- **R7** : Le matricule (`AAAA-NNNN`) est unique et genere automatiquement.
- **R8** : Les frais d'une filiere sont compris entre `FRAIS_MIN` (1 000 FCFA) et `FRAIS_MAX` (10 000 000 FCFA).
- **R9** : On ne peut plus ajouter de versement a une inscription deja `SOLDEE`.
- **R10** : L'annee universitaire respecte le format `AAAA-AAAA` avec la deuxieme annee egale a la premiere + 1.
- **R11** : En saisie normale, seule l'annee en cours ou l'annee suivante est autorisee et la date d'inscription n'est pas dans le passe.
- **R12** : La date d'un versement est comprise entre la date d'inscription et la date du jour.
- **R13** : La date de naissance n'est pas dans le futur et l'age reste compris entre `AGE_MIN` (15 ans) et `AGE_MAX` (70 ans).
- **R14** : Les frais sont suivis en 3 tranches cumulatives calculees (`frais // 3`, `(2 * frais) // 3`, `frais`) avec echeances a +3, +6 et +9 mois (`REGLEE`, `A_VENIR`, `EN_RETARD`, alerte a 15 jours).
- **R15** : Une inscription soldee ne se modifie pas, une inscription avec versements ne change ni de filiere ni d'annee, et aucun versement n'est modifiable ou supprimable.

## 2. Installer et lancer le projet

### 2.1 Prerequis

[Git](https://git-scm.com/), un compte GitHub et [uv](https://docs.astral.sh/uv/). `uv` installe lui-meme Python (3.11 ou plus, cible 3.14) et cree l'environnement virtuel : il n'y a rien d'autre a installer.

| Systeme | Installation de uv |
| :--- | :--- |
| Windows (PowerShell) | `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 \| iex"` |
| Linux et macOS | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |

Fermer puis rouvrir le terminal, et verifier avec `uv --version`.

### 2.2 Cloner le depot

```bash
git clone https://github.com/FadimatouTassiou/PY_ProjectTest.git
cd PY_ProjectTest
git switch develop
```

### 2.3 Creer l'environnement virtuel et installer les dependances

```bash
uv sync
```

`uv sync` cree le dossier `.venv` a la racine du projet, telecharge Python si besoin et y installe toutes les dependances de `pyproject.toml` aux versions exactes de `uv.lock`. Rien n'est installe en dehors de `.venv`.

**Activer l'environnement.** Depuis la racine du projet, apres `uv sync` :

| Systeme et terminal | Commande d'activation |
| :--- | :--- |
| Windows, PowerShell | `.venv\Scripts\Activate.ps1` |
| Windows, invite de commandes (cmd) | `.venv\Scripts\activate.bat` |
| Windows, Git Bash | `source .venv/Scripts/activate` |
| Linux et macOS, bash ou zsh | `source .venv/bin/activate` |
| Linux et macOS, fish | `source .venv/bin/activate.fish` |
| Linux et macOS, csh ou tcsh | `source .venv/bin/activate.csh` |

Pour verifier que le bon Python est utilise :

| Systeme | Commande |
| :--- | :--- |
| Windows | `where python` puis `python --version` |
| Linux et macOS | `which python` puis `python --version` |

Pour quitter l'environnement : `deactivate`. Apres chaque `git pull` modifiant `pyproject.toml` ou `uv.lock`, relancer `uv sync`.

### 2.4 Configuration locale et dossiers automatiques

Aucune configuration `.env` ni mot de passe n'est requis : au premier lancement, l'application cree automatiquement les dossiers `donnees/`, `sorties/`, `sorties/recus/` ainsi que la base `donnees/rahma.db` (tous ignores par `.gitignore`).

### 2.5 Lancer l'application et charger les donnees fictives

`uv run` utilise automatiquement `.venv`, active ou non :

```bash
uv run rahma-donnees   # genere les 4 fichiers CSV fictifs dans donnees/
uv run rahma           # lance le menu interactif
```

Dans le menu `5. Importer / Exporter`, importer ensuite les fichiers CSV dans l'ordre : `filieres.csv`, `etudiants.csv`, `inscriptions.csv`, `versements.csv`.

### 2.6 Tache automatique hebdomadaire (`rahma-retards`)

Exporte en CSV les tranches en retard et journalise l'execution dans `sorties/rahma.log` (code retour `0` en cas de succes, `1` en cas d'erreur) :

```bash
uv run rahma-retards
```

Options disponibles : `--sortie CHEMIN`, `--date AAAA-MM-JJ`, `--base CHEMIN`.

- **Linux (`cron`, chaque lundi a 08h00)** :

```cron
0 8 * * 1 cd /chemin/vers/PY_ProjectTest && /chemin/vers/uv run rahma-retards >> /chemin/vers/PY_ProjectTest/sorties/cron.log 2>&1
```

- **Windows (Planificateur de taches)** :

```cmd
schtasks /Create /TN "RahmaRetardsHebdo" /TR "cmd /c cd /d C:\chemin\vers\PY_ProjectTest && uv run rahma-retards" /SC WEEKLY /D MON /ST 08:00
```

## 3. Fonctions du menu

1. **Gestion des filieres** : ajouter, rechercher, lister (effectifs F/M, tris, filtre annee), modifier.
2. **Gestion des etudiants** : ajouter un etudiant, inscrire (recherche intelligente), rechercher, lister avec tris/filtres, modifier un etudiant, lister/filtrer les inscriptions, modifier une inscription (R15).
3. **Gestion des versements** : enregistrer un versement (recu `.txt` automatique), consulter la situation complete, lister les versements avec filtres, afficher les tranches en retard, reimprimer un recu.
4. **Statistiques et graphique** : bilan par filiere, repartitions, retards par filiere, graphique PNG cumule par mois dans `sorties/`.
5. **Importer / Exporter** : importer des CSV (filieres, etudiants, inscriptions, versements avec numeros des lignes fautives), exporter une fiche en JSON, le bilan ou les retards en CSV (`;`, `utf-8-sig`).
6. **Quitter** : sortie propre sans trace d'appels (comme `Ctrl+C` et `Ctrl+D`).

## 4. Organisation du code

```text
PY_ProjectTest/
├── pyproject.toml              configuration du projet, scripts, ruff, mypy, pytest
├── uv.lock                     versions exactes des dependances (commite)
├── .gitignore
├── README.md
├── CONCEPTION.md               architecture, regles metier et choix techniques
├── donnees/                    cree au lancement : base SQLite et CSV de demonstration
├── sorties/                    cree au lancement : recus/, graphiques PNG, exports, rahma.log
├── src/rahma/
│   ├── __init__.py
│   ├── constantes.py           constantes de reglage uniquement (aucune donnee metier)
│   ├── erreurs.py              exceptions propres (base : RahmaError)
│   ├── modeles.py              enumerations, dataclasses frozen, objets du domaine
│   ├── echeances.py            fonctions pures : annees universitaires et 3 tranches
│   ├── stockage.py             classe abstraite Stockage(ABC)
│   ├── stockage_sqlite.py      SQLite avec requetes parametrees, PK, FK et CHECK
│   ├── fabrique.py             pattern Fabrique et creation des dossiers
│   ├── service.py              regles de gestion R1 a R15 et operations automatiques
│   ├── recus.py                generation et reimpression des recus numerotes
│   ├── fichiers.py             imports CSV controles et exports CSV/JSON
│   ├── statistiques.py         calculs pandas sans boucle for et graphique Matplotlib Agg
│   ├── saisie.py               seul module utilisant input(), controles et 3 essais max
│   ├── affichage.py            tableaux alignes, fiche situation et nettoyage d'ecran
│   ├── retards.py              tache automatique hebdomadaire (argparse + logging)
│   ├── donnees.py              script de generation des CSV fictifs
│   └── main.py                 menus interactifs
└── tests/                      conftest.py et 36 fonctions de test pytest (bases temporaires)
```

Dependances declarees dans `pyproject.toml` :

| Groupe | Paquets |
| :--- | :--- |
| Execution | `pandas`, `matplotlib`, `requests` |
| Developpement | `pytest`, `pytest-cov`, `ruff`, `mypy` |

Pour ajouter une dependance autorisee, ne pas modifier `pyproject.toml` a la main :

```bash
uv add <paquet>
uv add --dev <paquet>
```

**Qualite exigee avant chaque fusion :**

```bash
uv run pytest --cov=rahma.modeles --cov=rahma.echeances --cov=rahma.service --cov-report=term-missing
uv run ruff check
uv run ruff format --check
uv run mypy src
```

## 5. Collaborer sur le depot

### 5.1 Branches

| Branche | Role |
| :--- | :--- |
| `main` | Versions stables et livrees. On n'y travaille jamais. Recoit `develop` uniquement a la remise (`v1.0`). |
| `develop` | Branche d'integration, toujours a jour et fonctionnelle. On n'y commite pas directement non plus. |
| `feature/...` | Une branche par nouvelle fonctionnalite, creee depuis `develop`. |

Les autres types suivent le meme principe : `fix/`, `test/`, `docs/`, `refactor/`, `chore/`. Exemple : `feature/domaine`.

### 5.2 Proposer une nouvelle fonctionnalite

```bash
# 1. Partir d'un develop a jour
git switch develop
git pull
uv sync

# 2. Creer sa branche
git switch -c feature/domaine

# 3. Coder, tester, commiter souvent
git add src/rahma/constantes.py src/rahma/erreurs.py src/rahma/modeles.py src/rahma/echeances.py tests/test_modeles.py tests/test_echeances.py
git commit -m "feat(domaine): ajouter modeles, erreurs et calcul des tranches"

# 4. Verifier, puis pousser
uv run pytest && uv run ruff check && uv run ruff format --check && uv run mypy src
git push -u origin feature/domaine
```

Ensuite, sur GitHub :

1. Ouvrir une **Pull Request** de `feature/...` vers `develop`, avec un titre clair et les resultats de `pytest`, `ruff` et `mypy`.
2. Relire et valider les modifications (chaque membre doit connaitre tout le code).
3. Fusionner avec **Create a merge commit** ou **Rebase and merge**, pas **Squash** (qui efface l'historique des commits individuels).
4. Supprimer la branche fusionnee, puis `git switch develop && git pull`.

**Messages de commit** : `<type>(<module>): ce qui a ete fait`, avec les types `feat`, `fix`, `test`, `docs`, `refactor`, `chore`.

### 5.3 Regles d'equipe

- Jamais de commit direct sur `main` ni sur `develop` : tout passe par une Pull Request.
- Se mettre a jour avant de commencer : `git switch develop && git pull && uv sync`.
- En cas de conflit : sur sa branche, `git merge develop`, corriger, relancer les tests (pour `uv.lock`, garder la version de `develop` puis lancer `uv lock`).
- Ne jamais commiter `.venv`, base de donnees (`*.db`), `donnees/`, `sorties/`, mot de passe, cle ou donnee personnelle reelle.
- Tout probleme d'organisation dans le groupe doit etre signale a l'enseignant sans attendre la veille de la remise.
