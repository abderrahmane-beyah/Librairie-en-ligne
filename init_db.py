"""
Script d'initialisation de la base de donnees
Librairie en Ligne - Universite de Nouakchott
"""

import pymysql
from config import DB_CONFIG

def init_database():
    conn = pymysql.connect(
        host=DB_CONFIG['host'],
        port=DB_CONFIG['port'],
        user=DB_CONFIG['user'],
        password=DB_CONFIG['password'],
        charset=DB_CONFIG['charset']
    )

    try:
        with conn.cursor() as cursor:

            # Creer et utiliser la base de donnees
            cursor.execute("CREATE DATABASE IF NOT EXISTS librairie CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci")
            cursor.execute("USE librairie")

            # Supprimer les anciennes tables
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
            cursor.execute("DROP TABLE IF EXISTS products_commandes")
            cursor.execute("DROP TABLE IF EXISTS panier")
            cursor.execute("DROP TABLE IF EXISTS commande")
            cursor.execute("DROP TABLE IF EXISTS login")
            cursor.execute("DROP TABLE IF EXISTS produits")
            cursor.execute("DROP TABLE IF EXISTS category")
            cursor.execute("DROP TABLE IF EXISTS client")
            cursor.execute("SET FOREIGN_KEY_CHECKS = 1")

            # Table category
            cursor.execute("""
                CREATE TABLE category (
                    CategoryId INT NOT NULL AUTO_INCREMENT,
                    Parentcategoryid INT DEFAULT NULL,
                    Name VARCHAR(100) NOT NULL,
                    Description TEXT DEFAULT NULL,
                    PRIMARY KEY (CategoryId),
                    KEY Parentcategoryid (Parentcategoryid)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci
            """)

            # Table client
            cursor.execute("""
                CREATE TABLE client (
                    ClientId INT NOT NULL AUTO_INCREMENT,
                    Nom VARCHAR(100) NOT NULL,
                    Address VARCHAR(255) DEFAULT NULL,
                    DateNaissance DATE DEFAULT NULL,
                    Genre ENUM('Masculin','Feminin') DEFAULT 'Masculin',
                    PRIMARY KEY (ClientId)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci
            """)

            # Table produits
            cursor.execute("""
                CREATE TABLE produits (
                    ProduitId INT NOT NULL AUTO_INCREMENT,
                    NomLivre VARCHAR(200) NOT NULL,
                    Auteur VARCHAR(100) NOT NULL,
                    Description TEXT DEFAULT NULL,
                    Prix INT NOT NULL,
                    Category INT DEFAULT NULL,
                    Image VARCHAR(255) DEFAULT NULL,
                    Stock INT DEFAULT 10,
                    DateAjout TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (ProduitId),
                    KEY Category (Category)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci
            """)

            # Table commande
            cursor.execute("""
                CREATE TABLE commande (
                    CommandeId INT NOT NULL AUTO_INCREMENT,
                    CommandeDate TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    Prix INT NOT NULL,
                    Status ENUM('En attente','En cours','Expediee','Livree','Annulee') DEFAULT 'En attente',
                    ClientId INT NOT NULL,
                    PRIMARY KEY (CommandeId),
                    KEY ClientId (ClientId)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci
            """)

            # Table login
            cursor.execute("""
                CREATE TABLE login (
                    UserId VARCHAR(100) NOT NULL,
                    Password VARCHAR(255) NOT NULL,
                    Category ENUM('admin','client') DEFAULT 'client',
                    ClientId INT DEFAULT NULL,
                    PRIMARY KEY (UserId),
                    KEY ClientId (ClientId)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci
            """)

            # Table panier
            cursor.execute("""
                CREATE TABLE panier (
                    Id INT NOT NULL AUTO_INCREMENT,
                    ClientId INT NOT NULL,
                    ProductId INT NOT NULL,
                    Quantite INT DEFAULT 1,
                    DateAjout TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (Id),
                    KEY ClientId (ClientId),
                    KEY ProductId (ProductId)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci
            """)

            # Table products_commandes
            cursor.execute("""
                CREATE TABLE products_commandes (
                    IdCle INT NOT NULL AUTO_INCREMENT,
                    ProduitCommande INT NOT NULL,
                    CommandeId INT NOT NULL,
                    Quantite INT DEFAULT 1,
                    PrixUnitaire INT NOT NULL,
                    PRIMARY KEY (IdCle),
                    KEY ProduitCommande (ProduitCommande),
                    KEY CommandeId (CommandeId)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci
            """)

            # Ajouter les contraintes de cle etrangere
            cursor.execute("ALTER TABLE category ADD CONSTRAINT category_ibfk_1 FOREIGN KEY (Parentcategoryid) REFERENCES category (CategoryId) ON DELETE SET NULL")
            cursor.execute("ALTER TABLE commande ADD CONSTRAINT commande_ibfk_1 FOREIGN KEY (ClientId) REFERENCES client (ClientId) ON DELETE CASCADE")
            cursor.execute("ALTER TABLE login ADD CONSTRAINT login_ibfk_1 FOREIGN KEY (ClientId) REFERENCES client (ClientId) ON DELETE CASCADE")
            cursor.execute("ALTER TABLE panier ADD CONSTRAINT panier_ibfk_1 FOREIGN KEY (ClientId) REFERENCES client (ClientId) ON DELETE CASCADE")
            cursor.execute("ALTER TABLE panier ADD CONSTRAINT panier_ibfk_2 FOREIGN KEY (ProductId) REFERENCES produits (ProduitId) ON DELETE CASCADE")
            cursor.execute("ALTER TABLE products_commandes ADD CONSTRAINT products_commandes_ibfk_1 FOREIGN KEY (ProduitCommande) REFERENCES produits (ProduitId) ON DELETE CASCADE")
            cursor.execute("ALTER TABLE products_commandes ADD CONSTRAINT products_commandes_ibfk_2 FOREIGN KEY (CommandeId) REFERENCES commande (CommandeId) ON DELETE CASCADE")
            cursor.execute("ALTER TABLE produits ADD CONSTRAINT produits_ibfk_1 FOREIGN KEY (Category) REFERENCES category (CategoryId) ON DELETE SET NULL")

            # Ajouter le client admin
            cursor.execute("""
                INSERT INTO client (ClientId, Nom, Address, DateNaissance, Genre) VALUES
                (1, 'Administrateur', 'Siege Social Librairie, Nouakchott', '1990-01-01', 'Masculin')
            """)

            # Ajouter le compte admin (mot de passe en clair)
            cursor.execute("""
                INSERT INTO login (UserId, Password, Category, ClientId) VALUES
                ('admin', 'admin123', 'admin', 1)
            """)

        conn.commit()
        print("=" * 50)
        print("Base de donnees initialisee avec succes!")
        print("=" * 50)
        print("\nCompte admin:")
        print("-" * 50)
        print("Identifiant: admin")
        print("Mot de passe: admin123")
        print("-" * 50)
        print("\nLancez l'application avec: python app.py")
        print("Accedez a: http://localhost:5000")
        print("=" * 50)

    except Exception as e:
        print(f"Erreur: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == '__main__':
    init_database()
