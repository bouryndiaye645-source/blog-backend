# Blog Personnel — API (Flask + SQLite)

## Lancer en local
```bash
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
python wsgi.py                   # http://localhost:5000/api/health
```
Tests : `pip install pytest` puis `python -m pytest`.

## Variables d'environnement (facultatives en local)
| Nom | Rôle | Défaut |
|---|---|---|
| `SECRET_KEY` | Signature des jetons JWT | générée dans `instance/` |
| `CORS_ORIGINS` | Sites autorisés, séparés par des virgules | `http://localhost:5173` |
| `DATABASE` | Chemin du fichier SQLite | `instance/blog.db` |

## Mise en ligne sur PythonAnywhere (gratuit)
1. Créer un compte, ouvrir une console **Bash** :
   ```bash
   git clone https://github.com/VOTRE_PSEUDO/blog-backend.git
   mkvirtualenv --python=/usr/bin/python3.13 blog
   pip install -r blog-backend/requirements.txt
   ```
2. Onglet **Web** > *Add a new web app* > *Manual configuration* (même version de Python).
3. Champ **Virtualenv** : `blog`.
4. Ouvrir le **WSGI configuration file**, remplacer tout son contenu par :
   ```python
   import os, sys
   sys.path.insert(0, "/home/VOTRE_COMPTE/blog-backend")
   # L'origine seulement : sans le nom du dépôt ni « / » final.
   os.environ["CORS_ORIGINS"] = "https://VOTRE_PSEUDO.github.io"
   from wsgi import app as application
   ```
5. Cliquer **Reload**, puis vérifier `https://VOTRE_COMPTE.pythonanywhere.com/api/health`.

Un compte gratuit désactive l'application après un mois sans renouvellement :
la prolonger depuis l'onglet **Web** avant la correction du projet.

## Routes
| Méthode | Route | Rôle |
|---|---|---|
| POST | `/api/auth/register`, `/api/auth/login` | Inscription, connexion |
| GET | `/api/auth/me` | Utilisateur connecté |
| GET, POST | `/api/articles?scope=all\|mine\|friends` | Liste, création |
| GET, PUT, DELETE | `/api/articles/<id>` | Lecture, modification, suppression |
| GET | `/api/users/search?username=` | Recherche |
| GET | `/api/friends` | Liste d'amis |
| POST, DELETE | `/api/friends/<user_id>` | Ajouter, retirer |
| GET, POST | `/api/articles/<id>/comments` | Commentaires |
| DELETE | `/api/comments/<id>` | Supprimer son commentaire |

## Règles d'accès
- Un article privé n'est visible que par son auteur.
- Un article public est visible par les amis de l'auteur.
- L'amitié est réciproque : ajouter quelqu'un crée le lien dans les deux sens.
- Seul l'auteur modifie ou supprime un article ou un commentaire.
