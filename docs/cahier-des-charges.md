# CERTPortal — Cahier des charges v1

Statut : **validé le 12/12/2026** · Rédigé à partir du design « DFIR Portal » et des réponses du 12/12/2026.
Le code, les identifiants et l'interface sont en anglais ; ce document est en français pour la validation.

---

## 1. Objet

CERTPortal est le portail interne de l'équipe DFIR. Il centralise :

- le suivi des **cases** (incidents) : statut, étapes, heures, équipe, documents, journal d'activité ;
- la gestion des **personnes** : analystes de l'équipe et contacts client, et leur affectation aux cases ;
- le **planning** annuel de l'équipe, jour par jour et analyste par analyste ;
- l'**administration** : utilisateurs et rôles, types de tâches du planning, connexions aux outils (RTIR, DFIR-IRIS, Velociraptor), journal d'audit.

La v1 remplace les données d'exemple du front actuel par un vrai serveur avec base de données.

## 2. Architecture

| Élément | Choix |
| --- | --- |
| Front | Vue 3 + Vite + TypeScript (existant), servi en fichiers statiques |
| API | Python 3.13, FastAPI, SQLAlchemy 2, Alembic (migrations) |
| Base | PostgreSQL 16 |
| Annuaire | LDAP / Active Directory via `ldap3` |
| Outils | RTIR (API REST2), DFIR-IRIS (API REST, clé API), Velociraptor (API gRPC, `pyvelociraptor`) |
| Déploiement | Docker Compose : `db`, `api`, `web` (nginx : front + proxy `/api`) ; HTTPS assuré par votre reverse proxy |

Le front n'appelle que l'API CERTPortal ; seule l'API parle au LDAP et aux outils.

## 3. Rôles et droits

Les rôles sont attribués par **groupes LDAP** (correspondance réglée par configuration : `CERTPORTAL_LDAP_ROLE_GROUPS`).
Un utilisateur membre de plusieurs groupes reçoit le rôle le plus élevé. Sans groupe reconnu : connexion refusée.

| Action | Admin | Lead | Analyste | Lecture |
| --- | :-: | :-: | :-: | :-: |
| Consulter tableaux de bord, cases, planning, rapports | ✓ | ✓ | ✓ | ✓ |
| Créer un case, modifier ses métadonnées, changer statut / étape | ✓ | ✓ | ses cases¹ | — |
| Affecter / réaffecter lead et analystes d'un case | ✓ | ✓ | — | — |
| Saisir des heures | ✓ | ✓ | pour lui-même | — |
| Gérer les contacts client | ✓ | ✓ | — | — |
| Modifier le planning | ✓ | ✓ (tous) | sa colonne² | — |
| Confirmer une tâche provisoire du planning | ✓ | ✓ | — | — |
| Gérer membres de l'équipe (activer, désactiver, compléter la fiche) | ✓ | ✓ | — | — |
| Gérer types de tâches, connexions aux outils | ✓ | — | — | — |
| Consulter le journal d'audit | ✓ | — | — | — |

¹ Cases dont il est lead ou analyste. ² Uniquement des tâches *provisoires* ; la confirmation revient au lead.

## 4. Authentification

### 4.1 Connexion LDAP

- Écran de connexion : identifiant + mot de passe.
- L'API se connecte au LDAP avec un **compte de service** (lecture seule), cherche l'utilisateur, puis vérifie son mot de passe en se connectant **en son nom**. Le mot de passe n'est jamais stocké.
- À la première connexion, une fiche **membre de l'équipe** est créée (nom, e-mail, identifiant LDAP) ; le rôle est recalculé à chaque connexion.
- LDAPS ou StartTLS obligatoire ; certificat de l'annuaire vérifié (CA fournie par configuration).
- Configuration par variables d'environnement : URL, base de recherche, filtre utilisateur, compte de service, groupes ↔ rôles.

### 4.2 Compte brise-glace

Accès de secours quand le LDAP est indisponible.

- Compte **local unique**, rôle Admin, créé et réinitialisé **uniquement en ligne de commande** sur le serveur (`certportal break-glass set-password`) ; aucun écran ne permet de le créer ou de le modifier.
- Mot de passe de **20 caractères minimum**, stocké haché (Argon2id).
- Connexion via un lien discret « Accès de secours » sur l'écran de connexion.
- Chaque tentative (réussie ou non) est **journalisée** dans l'audit avec l'IP ; une connexion active affiche un **bandeau rouge** permanent « Session brise-glace ».
- Après 5 échecs, blocage de 15 minutes.
- Choix retenu : mot de passe seul (sans second facteur). Voir §12, point 5.

### 4.3 Sessions

- Cookie de session `HttpOnly`, `Secure`, `SameSite=Strict` ; protection CSRF sur toutes les requêtes qui modifient.
- Expiration après 8 h d'inactivité, 12 h maximum ; bouton « Se déconnecter ».
- Désactiver un membre ferme ses sessions.

## 5. Personnes

### 5.1 Membres de l'équipe

Fiche : nom, initiales, e-mail, identifiant LDAP (vide pour le compte brise-glace), rôle (lecture seule, vient du LDAP), fonction (ex. « Analyste forensic »), **couleur d'avatar**, actif / inactif, et **ordre d'affichage dans le planning**.
Un membre inactif disparaît des listes d'affectation et du planning, mais reste visible dans l'historique.

### 5.2 Rotation hebdomadaire

Le panneau « Équipe » du design (coordinateur, astreinte, triage de la semaine) est **déduit du planning** : les types de tâches *Astreinte*, *Coordination* et *Triage* posés sur la semaine en cours.

### 5.3 Contacts client

Fiche : client (organisation), nom, fonction (ex. RSSI, PM), e-mail, téléphone. Un contact est rattaché à un client et peut être associé à un ou plusieurs cases.

### 5.4 Clients

Fiche : nom. Les cases d'un client sont listés sur sa fiche.

## 6. Cases

### 6.1 Données

| Champ | Détail |
| --- | --- |
| Identifiant | `INC-0001`, généré, incrémental |
| Codename | Généré (deux mots, ex. PALE HORIZON), modifiable avant le premier rapport |
| Client, type, priorité (P1–P3) | Type = **classification RTIR** du ticket lié (liste lue dans RTIR, §9) |
| Statut | New · Ongoing · Pending · Cleaning · Billing (Billing = clos côté opérationnel) |
| Étape | Acquisition → Analysis → Report → Review → Cleaning → Validation, avec sous-tâches d'analyse |
| Équipe | Un **lead** + des **analystes** (chacun avec un rôle sur le case : forensic, malware, triage…) |
| Contacts client | Contacts associés au case, dont un **PM** |
| Contrat | Libellé + **enveloppe d'heures** (pool) |
| Facturation | Libellé libre (ex. « Mensuelle · T3 ») |
| Liens outils | Identifiant de ticket **DFIR-IRIS** et/ou **RTIR** (lien cliquable, titre et statut lus dans l'outil) |
| Tags DRPS | Liste libre |

### 6.2 Heures

- Écran **« Mes heures »** : chaque analyste saisit le temps passé sur un incident : case, date, **heure de début, heure de fin** (une plage peut passer minuit), commentaire. Le lead peut saisir pour tous.
- Chaque plage est convertie en **heures pondérées**, décomptées de l'enveloppe du case :

  | Période | Coefficient |
  | --- | --- |
  | 08:00 – 18:00 | ×1 |
  | 18:00 – 21:00 | ×1,2 |
  | 21:00 – 08:00 | ×1,5 |
  | Dimanche et jour férié (toute la journée) | ×2 |

  Règles : le calcul se fait minute par minute ; quand plusieurs coefficients s'appliquent, **le plus élevé l'emporte** (pas de cumul) ; le samedi suit les coefficients horaires ; les jours fériés sont ceux de France métropolitaine.
- Le case affiche les heures **réelles** et **pondérées** ; la consommation de l'enveloppe se base sur les heures pondérées.
- Le planning ne contient pas d'heures et ne génère aucune saisie.

### 6.3 Journal d'activité

Chaque changement (statut, étape, affectation, heures, lien outil) crée une entrée horodatée avec son auteur, affichée sur le case.

### 6.4 Actions du panneau latéral

Les actions du design qui produisent des fichiers ou contactent l'extérieur (générer un rapport, action plan PDF, espace SFTP, e-mail automatique, WDN, export timeline) **ne sont pas dans la v1**. Elles restent visibles, **désactivées** avec la mention « Bientôt ». Elles n'affichent plus de faux succès.
Restent actives : modifier les métadonnées, réaffecter, changer statut / étape, clôturer (passage en Cleaning).

## 7. Planning

### 7.1 Vue

- Onglet **Planning** dans la navigation (section Organisation).
- Tableau type Excel : **une ligne par jour ouvré** (lundi → vendredi) de l'année choisie, colonne **Date** figée à gauche (ex. « lun. 14/12 »), puis **une colonne par analyste actif** (en-tête figé, ordre réglable).
- Séparation visuelle entre semaines, numéro de semaine affiché ; **jours fériés français** grisés et non saisissables.
- Sélecteur d'année, bouton « Aujourd'hui » (défile jusqu'à la date du jour, ligne surlignée).
- Filtre pour masquer certains analystes.

### 7.2 Tâches

- **Une tâche par analyste et par jour** : type, statut **provisoire / confirmée**, note courte. Le type *Incident* signifie que l'analyste est **disponible pour être affecté** à des incidents (il peut en traiter plusieurs) : la cellule ne pointe vers aucun case.
- La cellule prend la couleur du type ; si le type a une couleur « provisoire » et que la tâche n'est pas confirmée, cette couleur est utilisée (ex. IRP bleu clair → bleu foncé une fois confirmée). Le libellé court du type est écrit dans la cellule.
- Saisie : clic sur une cellule, ou **sélection d'une plage** (plusieurs jours et/ou analystes, à la souris ou au clavier Maj+flèches), puis choix du type dans un petit panneau. Supprimer vide la cellule.
- Navigation clavier dans la grille (flèches, Entrée pour éditer, Suppr pour vider).
- Légende des types en haut de page.

### 7.3 Types de tâches (administrables)

Fiche : nom, libellé court (≤ 4 caractères affichés dans la cellule), couleur, couleur provisoire (optionnelle), actif.
Livrés par défaut (modifiables) :

| Type | Couleur | Provisoire |
| --- | --- | --- |
| Incident | rouge | — |
| Threat hunt | orange | — |
| IRP | bleu foncé | bleu clair |
| Astreinte | violet | — |
| Coordination | gris-bleu | — |
| Triage | sarcelle | — |
| Formation | vert | — |
| Congés | gris clair | — |

Les couleurs sont choisies dans une palette contrôlée qui garantit la lisibilité du texte (contraste ≥ 4,5:1).

## 8. Administration

Onglet **Admin**, réservé au rôle Admin.

1. **Connexions aux outils** — liste des connexions avec état (OK / erreur / jamais testée), date du dernier test et de la dernière synchronisation.
   - Ajouter / modifier / désactiver / supprimer une connexion ; bouton **Tester**.
   - Plusieurs connexions possibles par outil (ex. deux instances IRIS).
   - Secrets **chiffrés en base** (clé fournie par variable d'environnement), **jamais renvoyés au navigateur** : après enregistrement, le champ affiche « •••• enregistré » et ne peut qu'être remplacé.
   - Champs par outil :

     | Outil | Champs |
     | --- | --- |
     | RTIR | URL, jeton d'API (REST2), file des incidents (défaut `Incidents`), champ de classification (défaut `Classification`), vérification TLS (oui/non + CA) |
     | DFIR-IRIS | URL, clé API, vérification TLS (oui/non + CA) |
     | Velociraptor | fichier de configuration client API (`api.config.yaml` : adresse + certificats), généré avec `velociraptor config api_client` |

2. **Types de tâches** du planning (§7.3).
3. **Membres de l'équipe** : liste, activer / désactiver, compléter les fiches.
4. **Journal d'audit** : connexions (dont brise-glace), modifications de connexions, changements de rôle, actions admin ; filtrable par date, utilisateur, type.

## 9. Intégrations (lecture seule en v1)

Synchronisation **toutes les 5 minutes** et sur demande (« Synchroniser maintenant »). **Aucune écriture** vers les outils.

| Outil | Ce que le portail lit | Où c'est affiché |
| --- | --- | --- |
| DFIR-IRIS | Cases (id, titre, client, statut, dates) | Lien sur le case ; écran « Importer depuis IRIS » qui crée un case CERTPortal pré-rempli |
| RTIR | Incidents de la file choisie (id, sujet, statut, propriétaire, classification) et **liste des classifications** | Import, lien sur le case ; type du case = classification RTIR |
| Velociraptor | État du serveur (joignable, version), nombre de clients en ligne / total, dernière activité | Carte « Collecteur » de la barre latérale, bandeau d'alerte sur les cases quand le serveur est injoignable |

Un outil injoignable n'empêche jamais d'utiliser le portail : l'erreur est affichée sur la connexion et dans la carte concernée.

## 10. Exigences transverses

- **Sécurité** : toutes les routes API protégées par rôle côté serveur ; entrées validées ; secrets jamais journalisés ; en-têtes de sécurité (CSP, HSTS via reverse proxy) ; dépendances figées.
- **Audit** : table en ajout seul, conservée 1 an.
- **Sauvegarde** : procédure `pg_dump` documentée ; la clé de chiffrement des secrets doit être sauvegardée à part (sans elle, les secrets des connexions sont perdus).
- **Tests** : tests automatisés de l'API (droits, authentification, planning, chiffrement) et du front (logique) ; les intégrations sont testées sur des réponses simulées — le test sur vos vrais serveurs se fait chez vous (§12, point 4).
- **Interface** : états chargement / vide / erreur partout ; accessible au clavier ; design actuel (palette Thales).

## 11. Hors périmètre v1

- Écriture vers RTIR / IRIS / Velociraptor (création de tickets, lancement de collectes).
- Génération de rapports, PDF, WDN, espaces SFTP, e-mails automatiques.
- Authentification SSO (SAML / OIDC), second facteur.
- Application mobile, notifications push / e-mail.
- Facturation réelle (le champ reste un libellé).
- Planning à la demi-journée ou multi-tâches par jour.

## 12. Décisions du 12/12/2026

1. Le planning n'est pas lié aux heures ni aux cases : *Incident* = analyste disponible pour des incidents.
2. Les heures se saisissent par plage horaire dans « Mes heures », avec coefficients (§6.2).
3. Les types d'incident viennent de RTIR (champ de classification).
4. Versions cibles : **RTIR 5**, **DFIR-IRIS 2.4**, **Velociraptor 0.76**. Les intégrations sont livrées avec des tests sur réponses simulées ; la recette sur vos serveurs se fait chez vous (procédure dans `docs/exploitation.md`).
5. Compte brise-glace sans second facteur : confirmé.
6. Démarrage sur base vide (jeu de démonstration disponible uniquement en développement).
