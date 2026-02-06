# Librairie en Ligne

Application web de gestion de librairie pour l'Universite de Nouakchott.

## Fonctionnalites

- Catalogue de livres avec categories
- Systeme d'authentification (admin/client)
- Panier d'achat
- Gestion des commandes
- Interface d'administration

## Technologies

- **Backend:** Python Flask
- **Base de donnees:** MySQL
- **Frontend:** HTML, CSS, Bootstrap

## Installation

1. Cloner le repository
```bash
git clone <url-du-repo>
cd library
```

2. Installer les dependances
```bash
pip install -r requirements.txt
```

3. Configurer la base de donnees
   - Copier `config.example.py` vers `config.py`
   - Modifier les parametres de connexion MySQL

4. Initialiser la base de donnees
```bash
python init_db.py
```

5. Lancer l'application
```bash
python app.py
```

6. Acceder a l'application: http://localhost:5000

## Comptes par defaut

| Type   | Identifiant       | Mot de passe |
|--------|-------------------|--------------|
| Admin  | admin             | admin123     |
 
vous pouvez créer une compte admin depuis la base 

## Structure du projet

```
library/
├── app.py              # Application principale Flask
├── config.py           # Configuration base de donnees
├── init_db.py          # Script d'initialisation
├── static/
│   ├── css/            # Styles
│   └── images/         # Images des livres
└── templates/          # Templates HTML
```

## Auteur

Universite de Nouakchott
