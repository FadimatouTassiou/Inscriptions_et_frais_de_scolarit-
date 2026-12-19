\# Conception technique de Rahma



\## 1. Architecture en couches



Le projet suit une separation stricte des responsabilites dans `src/rahma/` :



\- \*\*`constantes.py`\*\* : regroupe uniquement les reglages configurables (`MOIS\_DEBUT\_ANNEE`, `JOURS\_ALERTE`, `FRAIS\_MIN`, `FRAIS\_MAX`, `AGE\_MIN`, `AGE\_MAX`, `NOMBRE\_ESSAIS`, formats des identifiants, noms de dossiers). Aucune donnee metier n'est codee en dur.

\- \*\*`erreurs.py`\*\* : definit `RahmaError` et ses sous-classes terminees par `Error`, dont `VersementIntrouvableError` et `StockageError`. Chaque exception porte un message simple en francais sans accent, directement affichable a l'utilisateur.

\- \*\*`modeles.py`\*\* : contient les enumerations (`StrEnum`), les objets immuables (`Tranche`, `FiltreRecherche`, `SituationInscription`, `LigneRetard` avec `@dataclass(frozen=True)`) et les classes du domaine (`Filiere`, `Etudiant`, `Inscription`, `Versement`) dont les proprietes refusent toute donnee incoherente. Ce module ne contient ni `print`, ni `input`, ni SQL.

\- \*\*`echeances.py`\*\* : fonctions pures pour calculer l'annee universitaire, ajouter des mois avec `calendar.monthrange` (gestion des fins de mois comme le 30 novembre + 3 mois) et calculer dynamiquement les 3 tranches cumulatives.

\- \*\*`stockage.py` et `stockage\_sqlite.py`\*\* : `Stockage(ABC)` definit le contrat abstrait de persistance (y compris `modifier\_versement`). `StockageSQLite` l'implemente avec `sqlite3`, des requetes strictement parametrees (`?`), des cles primaires, cles etrangeres (`ON DELETE RESTRICT`) et contraintes `CHECK`. Toute erreur technique SQLite est journalisee via `logging` et traduite en `StockageError`.

\- \*\*`fabrique.py`\*\* : applique le pattern Fabrique (`creer\_stockage`) et cree automatiquement `donnees/`, `sorties/` et `sorties/recus/` au premier lancement.

\- \*\*`service.py`\*\* : applique toutes les regles de gestion R1 a R16 et les operations automatiques A1 a A8, sans saisie ni affichage.

\- \*\*`recus.py`, `fichiers.py`, `statistiques.py`\*\* : gerent les recus texte (`REC-000001.txt`, regeneration avec `CORRIGE le JJ/MM/AAAA`), les imports/exports CSV (`;` et `utf-8-sig`) et JSON, les calculs statistiques avec `pandas` (sans boucle `for`) et le graphique cumule `Matplotlib` avec le backend `Agg`.

\- \*\*`saisie.py`, `affichage.py`, `main.py`\*\* : `saisie.py` est le seul module utilisant `input()` ; `affichage.py` gere les tableaux alignes et le nettoyage d'ecran ; `main.py` orchestre les 6 menus en capturant uniquement `RahmaError`, `KeyboardInterrupt` et `EOFError`.

\- \*\*`retards.py` et `donnees.py`\*\* : points d'entree CLI separes (`rahma-retards` et `rahma-donnees`).



\## 2. Regles metier principales et absence de suppression



\- \*\*Tranches calculees (`Tranche`)\*\* : les tranches ne sont jamais stockees en base. Elles sont recalculees a chaque consultation a partir de `frais\_dus`, `date\_inscription`, du total des versements et de `aujourd\_hui` (`frais // 3`, `(2 \* frais) // 3`, `frais`), ce qui evite toute desynchronisation.

\- \*\*Copie des frais (R6)\*\* : `Inscription.frais\_dus` copie `Filiere.frais` lors de l'inscription. Modifier les frais d'une filiere plus tard n'impacte que les nouvelles inscriptions.

\- \*\*Correction d'inscription (R15) et de versement (R16)\*\* : la date d'inscription peut etre corrigee en respectant R11 et R12, et la filiere/annee uniquement s'il n'y a aucun versement. Un versement peut etre corrige (montant, date, mode) en reverifiant R3, R4 et R12 ; le statut est recalcule (il peut redescendre de `SOLDEE` a `VALIDEE`), le recu est regenere avec le meme numero et la mention `CORRIGE le JJ/MM/AAAA`, et chaque correction (ancienne et nouvelle valeur) est ecrite dans `sorties/rahma.log`.

\- \*\*Pourquoi aucune suppression n'est proposee\*\* : dans un service de scolarite gerant de l'argent, supprimer un versement, une inscription, un etudiant lie ou une filiere detruirait la tracabilite comptable et les recus deja delivres. On corrige donc via R15 et R16 au lieu de supprimer.



\## 3. Choix techniques (`pyproject.toml` et `mypy`)



\- \*\*Python 3.14 et dependances\*\* : `requires-python = ">=3.14,<3.15"` impose Python 3.14 conformement au cahier des charges. `pytest-cov` a ete retire de `\[dependency-groups] dev` car non autorise par l'enseignant.

\- \*\*`mypy` en mode strict\*\* : `pyproject.toml` active `\[tool.mypy] strict = true`. Comme `pandas` et `matplotlib` ne fournissent pas toujours des annotations de types completes selon l'environnement, nous ajoutons :



```toml

\[\[tool.mypy.overrides]]

module = \["pandas", "pandas.\*", "matplotlib", "matplotlib.\*"]

ignore\_missing\_imports = true

```



Tout le code de `src/rahma/` reste ainsi type strictement et verifie par `uv run mypy src` sans desactiver le mode strict sur nos propres modules.

