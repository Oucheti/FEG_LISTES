# Gestion des examens - Licence

Application Windows (Python / Tkinter) : l'administration importe **un seul fichier Excel**,
tout le reste (modules d'examen, moyennes, compensations, validation des années, CD, ABS) est calculé.

## Lancer
```
pip install -r requirements.txt
python main.py                                   # interface graphique
python main.py --import f1.xlsx f2.xlsx --export exports   # sans interface : génère les 8 fichiers
python -m unittest tests.test_regles -v          # tests des exemples de la spécification
build_exe.bat                                    # crée dist\GestionExamens.exe
```

## Fichier Excel attendu
Feuille « Etudiants + notes » : une ligne par étudiant, colonnes `CNE`, `Nom et prénom`, `Filière`, `Niveau`
et une colonne par module au format `S1 - Intitulé (EC11E)` (S5/S6 : `EC51E-E` Econométrie, `EC51E-P`
Politiques économiques). Valeurs : note, `ABS`, `CD` ou vide. Le code étudiant est le **CNE**.
Les lignes sans CNE (remarques) sont ignorées. Les modules sont détectés automatiquement (Économie `EC11E`, Gestion `EC11G`, parcours `EC51E-E`, `EC51E-P`,
`EC51G-CM`, `EC51G-CFF`). Plusieurs fichiers peuvent être importés ensemble (fusion par CNE).

## Règles implémentées (config.py)
- **Module validé** : note ≥ 10. Les notes ne sont jamais modifiées ; les statuts sont calculés à part
  (Validé / Validé (compensation semestre) / Validé (compensation annuelle) / Non validé / Éliminatoire / Sans note).
- **Éliminatoire** : note < 5, ABS, CD (non compensable). ABS et CD comptent 0 dans la moyenne.
- **Semestre** : moyenne des modules du semestre (arrondie à 2 décimales). Validé si ≥ 10 sans note éliminatoire.
  Si le semestre est validé, les modules entre 5 et 10 sont validés par compensation (même semestre uniquement).
  **Si le semestre contient une note éliminatoire (0-4, ABS, CD), il n'y a AUCUNE compensation dans ce semestre :
  tous les modules dont la note est < 10 sont non validés et reviennent à l'examen** (ex. 12 / 7,5 / 17 / 9 / 12,5 / 4 / 11,
  moyenne 10,43 : EC12E, EC14E et EC16E sont à repasser).
- **Année** : S1+S2, S3+S4, S5+S6. Validée par compensation si moyenne annuelle ≥ 10, chaque semestre ≥ 5,
  aucune note éliminatoire dans les deux semestres.
- **Modules d'examen (7 par étudiant)**, niveau par niveau (S1 → S3 → S5 en automne ; S2 → S4 → S6 au printemps) :
  1. tous les modules non validés de S1 (ou S2) restent à passer ;
  2. au niveau suivant, on ajoute d'abord les modules **équivalents** à ceux validés au niveau précédent
     (même position : EC13E validé → EC33E, EC16E validé → EC36E, EC17E validé → EC37E…) ;
  3. si la place le permet (7 modules), on complète avec les autres modules non validés du niveau, dans l'ordre,
     puis on passe au niveau suivant (S5 seulement quand S3 est épuisé).
  Exemple : S1 = 5, 5, 17, 5, 7, 11, 10 → EC11E, EC12E, EC14E, EC15E + EC33E, EC36E, EC37E.
- **Ajout de l'unité** : s'il reste 1 ou 2 modules non validés après les 7, ils sont ajoutés (8 ou 9 modules).
- Un module sans note n'est pas validé et empêche le calcul de la moyenne du semestre.

## Troncs communs et parcours de spécialité (S5 / S6)
- Deux troncs communs : **Économie** (parcours Econométrie, Politiques économiques) et **Gestion**
  (parcours Commerce et Marketing, Comptabilité Finance Fiscalité). Le tronc et le parcours sont lus dans la colonne Filière.
- Les modules de spécialité S5/S6 ne sont proposés qu'aux étudiants du parcours concerné.
- **Étudiant concerné** par S5 (ou S6) = il doit passer au moins un module de S5 (ou S6), même s'il lui reste
  des modules non validés de S1 à S4 (qui restent comptés selon la règle des 7 modules).
- Étudiant encore en tronc commun : statut « À choisir » ; le nombre de modules de spécialité est calculé,
  le détail est donné pour chacun des deux parcours possibles.
- Écran **Spécialité S5/S6** : boutons « Afficher les étudiants concernés par S5 / S6 », « … par parcours »,
  « Exporter la liste Excel » (Etudiants_Specialite.xlsx).
- **Choix de spécialité** : (1) « Créer le formulaire de choix (HTML) » génère une page à publier sur un site
  ou un espace de partage (e-mail de réception ou adresse de collecte à renseigner) ; (2) « Exporter la liste à
  informer + message » donne les étudiants « À choisir » (avec e-mail) et le texte du message contenant le lien ;
  (3) « Importer les choix reçus » lit un Excel/CSV (colonnes CNE et Parcours), rejette les CNE inconnus, les
  étudiants déjà inscrits en parcours et les parcours incompatibles avec le tronc commun, puis recalcule tout.
  Les choix sont sauvegardés localement.

## Listes nominatives provisoires (écran « Étudiants »)
Bouton **« Créer les listes nominatives (PDF / Excel)… »** : génère des listes comme `EIS_S1.pdf`
(A4 paysage, CNE masqué, une colonne par module, « Groupe n » si l'étudiant est inscrit au module, case vide sinon).
- Choix de la période (automne : S1/S3/S5, printemps : S2/S4/S6), des semestres, des filières, du nombre de groupes (3 par défaut).
- Une liste par **tronc commun** pour S1-S4 (Économie, Gestion) et par **parcours** pour S5-S6.
- Un étudiant figure dans la liste s'il a au moins un module de ce semestre dans son planning d'examens
  (modules restants et « Ajout de l'unité » compris). Pour chaque module, les inscrits sont triés par ordre
  alphabétique (nom, prénom) puis répartis en groupes consécutifs de même effectif (écart maximum de 1).
- Les étudiants « À choisir » (parcours non choisi) n'apparaissent pas dans les listes S5/S6 tant que leur choix n'est pas importé.
- Colonnes **Nom** et **Prénom séparées** par défaut ; case à cocher pour les regrouper dans une seule colonne « Nom et prénom ».
- **Nombre de groupes = 0** : plus de « Groupe n », une croix **X** marque chaque module où l'étudiant est inscrit (note explicative adaptée).
- Options : masquer le CNE (M14****502), en-tête en arabe, établissement, année universitaire, logo.
- Sorties : un PDF par liste (`Liste_TC-E_S1.pdf`…) et un classeur Excel (toutes les listes + feuille « Effectifs » par groupe).
- Nécessite les colonnes **Nom** et **Prénom** séparées (sinon tri sur le nom complet) et `reportlab`
  (+ `arabic-reshaper`, `python-bidi` pour l'arabe).

## Points de la spécification à confirmer (section 10)
1. Table officielle des correspondances : ici, correspondance par ordre (EC14E→EC31E…) = ordre de progression.
2. Tronc commun sans parcours choisi : voir « Troncs communs et parcours » ci-dessus (statut « À choisir »).
3. (réglé) Une note éliminatoire bloque toute compensation entre les modules du semestre.
4. Les notes sont celles de 2025-26 ; les plannings donnent les modules à passer en 2026-27.
Toutes ces valeurs sont dans `config.py` / `services/compensation_service.py`.

## Structure
`main.py`, `config.py`, `database/` (sauvegarde SQLite de la dernière session), `services/` (import, modules,
compensation, planning, résultats, export), `interfaces/` (écrans Tkinter), `tests/`, `exports/`.
