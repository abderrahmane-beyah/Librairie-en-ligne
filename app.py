from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import pymysql
from functools import wraps
from config import DB_CONFIG , SECRET_KEY
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
import uuid

app = Flask(__name__)
app.secret_key = SECRET_KEY

# Dossier pour les images

UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'images', 'books')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB max

# On cree le dossier s'il n'existe pas

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_image(file):
    if file and allowed_file(file.filename):
        # On genere un nom de fichier unique

        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f"{uuid.uuid4().hex}.{ext}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        return filename
    return None

def delete_image(filename):
    if filename and filename != 'default_book.jpg':
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        if os.path.exists(filepath):
            os.remove(filepath)

# Connexion a la base de donnees

def get_db_connection():
    return pymysql.connect(
        host=DB_CONFIG['host'],
        port=DB_CONFIG['port'],
        user=DB_CONFIG['user'],
        password=DB_CONFIG['password'],
        database=DB_CONFIG['database'],
        charset=DB_CONFIG['charset'],
        cursorclass=pymysql.cursors.DictCursor
    )

# Pour verifier si le client est connecte

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Veuillez vous connecter pour acceder a cette page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Pour verifier si c'est un admin

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Veuillez vous connecter pour acceder a cette page.', 'warning')
            return redirect(url_for('login'))
        if session.get('category') != 'admin':
            flash('Acces refuse. Vous devez etre administrateur.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

# Pour afficher le nombre d'articles dans le panier

@app.context_processor
def cart_count():
    count = 0
    if 'client_id' in session:
        try:
            conn = get_db_connection()
            with conn.cursor() as cursor:
                cursor.execute("SELECT SUM(Quantite) as count FROM Panier WHERE ClientId = %s", (session['client_id'],))
                result = cursor.fetchone()
                count = result['count'] if result['count'] else 0
            conn.close()
        except:
            pass
    return dict(cart_count=int(count))

# --- PAGES PUBLIQUES ---


@app.route('/')
def index():
    conn = get_db_connection()
    with conn.cursor() as cursor:
        # On recupere les livres recents

        cursor.execute("""
            SELECT p.*, c.Name as CategoryName
            FROM Produits p
            LEFT JOIN Category c ON p.Category = c.CategoryId
            ORDER BY p.DateAjout DESC LIMIT 8
        """)
        recent_books = cursor.fetchall()

        # On recupere les categories

        cursor.execute("SELECT * FROM Category WHERE Parentcategoryid IS NULL")
        categories = cursor.fetchall()
    conn.close()
    return render_template('index.html', recent_books=recent_books, categories=categories)

@app.route('/catalogue')
def catalogue():
    category_id = request.args.get('category', type=int)
    search = request.args.get('search', '')

    conn = get_db_connection()
    with conn.cursor() as cursor:
        # Toutes les categories pour le filtre

        cursor.execute("SELECT * FROM Category ORDER BY Name")
        categories = cursor.fetchall()

        # On prepare la requete

        query = """
            SELECT p.*, c.Name as CategoryName
            FROM Produits p
            LEFT JOIN Category c ON p.Category = c.CategoryId
            WHERE 1=1
        """
        params = []

        if category_id:
            query += " AND (p.Category = %s OR c.Parentcategoryid = %s)"
            params.extend([category_id, category_id])

        if search:
            query += " AND (p.NomLivre LIKE %s OR p.Auteur LIKE %s)"
            params.extend([f'%{search}%', f'%{search}%'])

        query += " ORDER BY p.NomLivre"
        cursor.execute(query, params)
        books = cursor.fetchall()
    conn.close()

    return render_template('catalogue.html', books=books, categories=categories,
                         selected_category=category_id, search=search)

@app.route('/livre/<int:book_id>')
def book_detail(book_id):
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute("""
            SELECT p.*, c.Name as CategoryName
            FROM Produits p
            LEFT JOIN Category c ON p.Category = c.CategoryId
            WHERE p.ProduitId = %s
        """, (book_id,))
        book = cursor.fetchone()

        if not book:
            flash('Livre non trouve.', 'danger')
            return redirect(url_for('catalogue'))

        # Livres du meme genre

        cursor.execute("""
            SELECT p.*, c.Name as CategoryName
            FROM Produits p
            LEFT JOIN Category c ON p.Category = c.CategoryId
            WHERE p.Category = %s AND p.ProduitId != %s
            LIMIT 4
        """, (book['Category'], book_id))
        related_books = cursor.fetchall()
    conn.close()

    return render_template('book_detail.html', book=book, related_books=related_books)

# --- CONNEXION ---


@app.route('/connexion', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user_id = request.form['user_id']
        password = request.form['password']

        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT l.*, c.Nom as ClientName
                FROM Login l
                LEFT JOIN Client c ON l.ClientId = c.ClientId
                WHERE l.UserId = %s
            """, (user_id,))
            user = cursor.fetchone()
        conn.close()

        if user and (user['Password'] == password or check_password_hash(user['Password'], password)):
            session['user_id'] = user['UserId']
            session['client_id'] = user['ClientId']
            session['client_name'] = user['ClientName']
            session['category'] = user['Category']
            flash(f'Bienvenue, {user["ClientName"]}!', 'success')

            if user['Category'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('index'))
        else:
            flash('Identifiant ou mot de passe incorrect.', 'danger')

    return render_template('login.html')

@app.route('/inscription', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        nom = request.form['nom']
        address = request.form['address']
        date_naissance = request.form['date_naissance']
        genre = request.form['genre']
        user_id = request.form['user_id']
        password = request.form['password']

        # On hashe le mot de passe

        hashed_password = generate_password_hash(password)

        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                # On regarde si l'id existe deja

                cursor.execute("SELECT UserId FROM Login WHERE UserId = %s", (user_id,))
                if cursor.fetchone():
                    flash('Cet identifiant est deja utilise.', 'danger')
                    return render_template('register.html')

                # On cree le client

                cursor.execute("""
                    INSERT INTO Client (Nom, Address, DateNaissance, Genre)
                    VALUES (%s, %s, %s, %s)
                """, (nom, address, date_naissance, genre))
                client_id = cursor.lastrowid

                # On cree le compte

                cursor.execute("""
                    INSERT INTO Login (UserId, Password, Category, ClientId)
                    VALUES (%s, %s, 'client', %s)
                """, (user_id, hashed_password, client_id))

            conn.commit()
            flash('Inscription reussie! Vous pouvez maintenant vous connecter.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            conn.rollback()
            flash(f'Erreur lors de l\'inscription: {str(e)}', 'danger')
        finally:
            conn.close()

    return render_template('register.html')

@app.route('/deconnexion')
def logout():
    session.clear()
    flash('Vous avez ete deconnecte.', 'info')
    return redirect(url_for('index'))

# --- PANIER ---


@app.route('/panier')
@login_required
def panier():
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute("""
            SELECT pa.*, p.NomLivre, p.Auteur, p.Prix, p.Image
            FROM Panier pa
            JOIN Produits p ON pa.ProductId = p.ProduitId
            WHERE pa.ClientId = %s
        """, (session['client_id'],))
        items = cursor.fetchall()
    conn.close()

    total = sum(item['Prix'] * item['Quantite'] for item in items)
    return render_template('panier.html', items=items, total=total)

@app.route('/panier/ajouter/<int:product_id>', methods=['POST'])
@login_required
def add_to_cart(product_id):
    quantite = int(request.form.get('quantite', 1))

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # On regarde si le livre est deja dedans

            cursor.execute("""
                SELECT Id, Quantite FROM Panier
                WHERE ClientId = %s AND ProductId = %s
            """, (session['client_id'], product_id))
            existing = cursor.fetchone()

            if existing:
                cursor.execute("""
                    UPDATE Panier SET Quantite = Quantite + %s
                    WHERE Id = %s
                """, (quantite, existing['Id']))
            else:
                cursor.execute("""
                    INSERT INTO Panier (ClientId, ProductId, Quantite)
                    VALUES (%s, %s, %s)
                """, (session['client_id'], product_id, quantite))
        conn.commit()
        flash('Livre ajoute au panier!', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Erreur: {str(e)}', 'danger')
    finally:
        conn.close()

    return redirect(request.referrer or url_for('catalogue'))

@app.route('/panier/modifier/<int:item_id>', methods=['POST'])
@login_required
def update_cart(item_id):
    quantite = int(request.form.get('quantite', 1))

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            if quantite <= 0:
                cursor.execute("DELETE FROM Panier WHERE Id = %s AND ClientId = %s",
                             (item_id, session['client_id']))
            else:
                cursor.execute("""
                    UPDATE Panier SET Quantite = %s
                    WHERE Id = %s AND ClientId = %s
                """, (quantite, item_id, session['client_id']))
        conn.commit()
        flash('Panier mis a jour.', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Erreur: {str(e)}', 'danger')
    finally:
        conn.close()

    return redirect(url_for('panier'))

@app.route('/panier/supprimer/<int:item_id>')
@login_required
def remove_from_cart(item_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM Panier WHERE Id = %s AND ClientId = %s",
                         (item_id, session['client_id']))
        conn.commit()
        flash('Article supprime du panier.', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Erreur: {str(e)}', 'danger')
    finally:
        conn.close()

    return redirect(url_for('panier'))

@app.route('/panier/commander', methods=['POST'])
@login_required
def checkout():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # Les articles du panier

            cursor.execute("""
                SELECT pa.*, p.Prix
                FROM Panier pa
                JOIN Produits p ON pa.ProductId = p.ProduitId
                WHERE pa.ClientId = %s
            """, (session['client_id'],))
            items = cursor.fetchall()

            if not items:
                flash('Votre panier est vide.', 'warning')
                return redirect(url_for('panier'))

            # On calcule le prix total

            total = sum(item['Prix'] * item['Quantite'] for item in items)

            # On cree la commande

            cursor.execute("""
                INSERT INTO Commande (Prix, Status, ClientId)
                VALUES (%s, 'En attente', %s)
            """, (total, session['client_id']))
            commande_id = cursor.lastrowid

            # On ajoute les livres a la commande

            for item in items:
                cursor.execute("""
                    INSERT INTO Products_commandes (ProduitCommande, CommandeId, Quantite, PrixUnitaire)
                    VALUES (%s, %s, %s, %s)
                """, (item['ProductId'], commande_id, item['Quantite'], item['Prix']))

            # On vide le panier

            cursor.execute("DELETE FROM Panier WHERE ClientId = %s", (session['client_id'],))

        conn.commit()
        flash(f'Commande #{commande_id} passee avec succes!', 'success')
        return redirect(url_for('mes_commandes'))
    except Exception as e:
        conn.rollback()
        flash(f'Erreur lors de la commande: {str(e)}', 'danger')
        return redirect(url_for('panier'))
    finally:
        conn.close()

# --- COMMANDES ---


@app.route('/mes-commandes')
@login_required
def mes_commandes():
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute("""
            SELECT * FROM Commande
            WHERE ClientId = %s
            ORDER BY CommandeDate DESC
        """, (session['client_id'],))
        commandes = cursor.fetchall()
    conn.close()
    return render_template('commandes.html', commandes=commandes)

@app.route('/commande/<int:commande_id>')
@login_required
def commande_detail(commande_id):
    conn = get_db_connection()
    with conn.cursor() as cursor:
        # Details de la commande

        cursor.execute("""
            SELECT * FROM Commande
            WHERE CommandeId = %s AND ClientId = %s
        """, (commande_id, session['client_id']))
        commande = cursor.fetchone()

        if not commande:
            flash('Commande non trouvee.', 'danger')
            return redirect(url_for('mes_commandes'))

        # Articles de la commande

        cursor.execute("""
            SELECT pc.*, p.NomLivre, p.Auteur
            FROM Products_commandes pc
            JOIN Produits p ON pc.ProduitCommande = p.ProduitId
            WHERE pc.CommandeId = %s
        """, (commande_id,))
        items = cursor.fetchall()
    conn.close()

    return render_template('commande_detail.html', commande=commande, items=items)

# --- PROFIL ---


@app.route('/profil')
@login_required
def profile():
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT * FROM Client WHERE ClientId = %s", (session['client_id'],))
        client = cursor.fetchone()
    conn.close()
    return render_template('profile.html', client=client)

@app.route('/profil/modifier', methods=['POST'])
@login_required
def update_profile():
    nom = request.form['nom']
    address = request.form['address']
    date_naissance = request.form['date_naissance']
    genre = request.form['genre']

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                UPDATE Client
                SET Nom = %s, Address = %s, DateNaissance = %s, Genre = %s
                WHERE ClientId = %s
            """, (nom, address, date_naissance, genre, session['client_id']))
        conn.commit()
        session['client_name'] = nom
        flash('Profil mis a jour avec succes!', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Erreur: {str(e)}', 'danger')
    finally:
        conn.close()

    return redirect(url_for('profile'))

# --- ADMIN ---


@app.route('/admin')
@admin_required
def admin_dashboard():
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) as count FROM Produits")
        books_count = cursor.fetchone()['count']

        cursor.execute("SELECT COUNT(*) as count FROM Client")
        clients_count = cursor.fetchone()['count']

        cursor.execute("SELECT COUNT(*) as count FROM Commande")
        orders_count = cursor.fetchone()['count']

        cursor.execute("SELECT SUM(Prix) as total FROM Commande WHERE Status = 'Livree'")
        result = cursor.fetchone()
        revenue = result['total'] if result['total'] else 0

        cursor.execute("""
            SELECT c.*, cl.Nom as ClientName
            FROM Commande c
            JOIN Client cl ON c.ClientId = cl.ClientId
            ORDER BY c.CommandeDate DESC LIMIT 5
        """)
        recent_orders = cursor.fetchall()
    conn.close()

    return render_template('admin/dashboard.html',
                         books_count=books_count,
                         clients_count=clients_count,
                         orders_count=orders_count,
                         revenue=revenue,
                         recent_orders=recent_orders)

# Admin - Books
@app.route('/admin/livres')
@admin_required
def admin_books():
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute("""
            SELECT p.*, c.Name as CategoryName
            FROM Produits p
            LEFT JOIN Category c ON p.Category = c.CategoryId
            ORDER BY p.NomLivre
        """)
        books = cursor.fetchall()

        cursor.execute("SELECT * FROM Category ORDER BY Name")
        categories = cursor.fetchall()
    conn.close()
    return render_template('admin/books.html', books=books, categories=categories)

@app.route('/admin/livres/ajouter', methods=['POST'])
@admin_required
def admin_add_book():
    nom = request.form['nom']
    auteur = request.form['auteur']
    description = request.form['description']
    prix = float(request.form['prix'])
    category = int(request.form['category']) if request.form['category'] else None
    stock = int(request.form['stock'])

    # Gestion de l'image

    image_filename = None
    if 'image' in request.files:
        file = request.files['image']
        if file and file.filename:
            image_filename = save_image(file)

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                INSERT INTO Produits (NomLivre, Auteur, Description, Prix, Category, Stock, Image)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (nom, auteur, description, prix, category, stock, image_filename))
        conn.commit()
        flash('Livre ajoute avec succes!', 'success')
    except Exception as e:
        conn.rollback()
        if image_filename:
            delete_image(image_filename)
        flash(f'Erreur: {str(e)}', 'danger')
    finally:
        conn.close()

    return redirect(url_for('admin_books'))

@app.route('/admin/livres/modifier/<int:book_id>', methods=['POST'])
@admin_required
def admin_edit_book(book_id):
    nom = request.form['nom']
    auteur = request.form['auteur']
    description = request.form['description']
    prix = float(request.form['prix'])
    category = int(request.form['category']) if request.form['category'] else None
    stock = int(request.form['stock'])

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
        # L'image actuelle

            cursor.execute("SELECT Image FROM Produits WHERE ProduitId = %s", (book_id,))
            current = cursor.fetchone()
            old_image = current['Image'] if current else None

            # Nouvelle image si besoin

            new_image = old_image
            if 'image' in request.files:
                file = request.files['image']
                if file and file.filename:
                    new_image = save_image(file)
                    # On supprime l'ancienne image

                    if new_image and old_image:
                        delete_image(old_image)

            cursor.execute("""
                UPDATE Produits
                SET NomLivre = %s, Auteur = %s, Description = %s, Prix = %s, Category = %s, Stock = %s, Image = %s
                WHERE ProduitId = %s
            """, (nom, auteur, description, prix, category, stock, new_image, book_id))
        conn.commit()
        flash('Livre modifie avec succes!', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Erreur: {str(e)}', 'danger')
    finally:
        conn.close()

    return redirect(url_for('admin_books'))

@app.route('/admin/livres/supprimer/<int:book_id>')
@admin_required
def admin_delete_book(book_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # On recupere le nom de l'image avant de supprimer

            cursor.execute("SELECT Image FROM Produits WHERE ProduitId = %s", (book_id,))
            book = cursor.fetchone()
            if book and book['Image']:
                delete_image(book['Image'])

            cursor.execute("DELETE FROM Produits WHERE ProduitId = %s", (book_id,))
        conn.commit()
        flash('Livre supprime avec succes!', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Erreur: {str(e)}', 'danger')
    finally:
        conn.close()

    return redirect(url_for('admin_books'))

# Admin - Categories
@app.route('/admin/categories')
@admin_required
def admin_categories():
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute("""
            SELECT c.*, p.Name as ParentName
            FROM Category c
            LEFT JOIN Category p ON c.Parentcategoryid = p.CategoryId
            ORDER BY c.Name
        """)
        categories = cursor.fetchall()

        cursor.execute("SELECT * FROM Category WHERE Parentcategoryid IS NULL ORDER BY Name")
        parent_categories = cursor.fetchall()
    conn.close()
    return render_template('admin/categories.html', categories=categories, parent_categories=parent_categories)

@app.route('/admin/categories/ajouter', methods=['POST'])
@admin_required
def admin_add_category():
    name = request.form['name']
    description = request.form['description']
    parent_id = int(request.form['parent_id']) if request.form['parent_id'] else None

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                INSERT INTO Category (Name, Description, Parentcategoryid)
                VALUES (%s, %s, %s)
            """, (name, description, parent_id))
        conn.commit()
        flash('Categorie ajoutee avec succes!', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Erreur: {str(e)}', 'danger')
    finally:
        conn.close()

    return redirect(url_for('admin_categories'))

@app.route('/admin/categories/modifier/<int:cat_id>', methods=['POST'])
@admin_required
def admin_edit_category(cat_id):
    name = request.form['name']
    description = request.form['description']
    parent_id = int(request.form['parent_id']) if request.form['parent_id'] else None

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                UPDATE Category
                SET Name = %s, Description = %s, Parentcategoryid = %s
                WHERE CategoryId = %s
            """, (name, description, parent_id, cat_id))
        conn.commit()
        flash('Categorie modifiee avec succes!', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Erreur: {str(e)}', 'danger')
    finally:
        conn.close()

    return redirect(url_for('admin_categories'))

@app.route('/admin/categories/supprimer/<int:cat_id>')
@admin_required
def admin_delete_category(cat_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM Category WHERE CategoryId = %s", (cat_id,))
        conn.commit()
        flash('Categorie supprimee avec succes!', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Erreur: {str(e)}', 'danger')
    finally:
        conn.close()

    return redirect(url_for('admin_categories'))

# Admin - Clients
@app.route('/admin/clients')
@admin_required
def admin_clients():
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute("""
            SELECT c.*, l.UserId, l.Category as UserCategory
            FROM Client c
            LEFT JOIN Login l ON c.ClientId = l.ClientId
            ORDER BY c.Nom
        """)
        clients = cursor.fetchall()
    conn.close()
    return render_template('admin/clients.html', clients=clients)

@app.route('/admin/clients/supprimer/<int:client_id>')
@admin_required
def admin_delete_client(client_id):
    if client_id == session.get('client_id'):
        flash('Vous ne pouvez pas supprimer votre propre compte.', 'danger')
        return redirect(url_for('admin_clients'))

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM Client WHERE ClientId = %s", (client_id,))
        conn.commit()
        flash('Client supprime avec succes!', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Erreur: {str(e)}', 'danger')
    finally:
        conn.close()

    return redirect(url_for('admin_clients'))

# Admin - Orders
@app.route('/admin/commandes')
@admin_required
def admin_orders():
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute("""
            SELECT c.*, cl.Nom as ClientName
            FROM Commande c
            JOIN Client cl ON c.ClientId = cl.ClientId
            ORDER BY c.CommandeDate DESC
        """)
        orders = cursor.fetchall()
    conn.close()
    return render_template('admin/orders.html', orders=orders)

@app.route('/admin/commandes/<int:order_id>')
@admin_required
def admin_order_detail(order_id):
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute("""
            SELECT c.*, cl.Nom as ClientName, cl.Address as ClientAddress
            FROM Commande c
            JOIN Client cl ON c.ClientId = cl.ClientId
            WHERE c.CommandeId = %s
        """, (order_id,))
        order = cursor.fetchone()

        if not order:
            flash('Commande non trouvee.', 'danger')
            return redirect(url_for('admin_orders'))

        cursor.execute("""
            SELECT pc.*, p.NomLivre, p.Auteur
            FROM Products_commandes pc
            JOIN Produits p ON pc.ProduitCommande = p.ProduitId
            WHERE pc.CommandeId = %s
        """, (order_id,))
        items = cursor.fetchall()
    conn.close()

    return render_template('admin/order_detail.html', order=order, items=items)

@app.route('/admin/commandes/status/<int:order_id>', methods=['POST'])
@admin_required
def admin_update_order_status(order_id):
    status = request.form['status']

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("UPDATE Commande SET Status = %s WHERE CommandeId = %s", (status, order_id))
        conn.commit()
        flash('Statut de la commande mis a jour!', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Erreur: {str(e)}', 'danger')
    finally:
        conn.close()

    return redirect(url_for('admin_order_detail', order_id=order_id))

# ==========================================
# ERROR HANDLERS
# ==========================================

@app.errorhandler(404)
def not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def server_error(e):
    return render_template('500.html'), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
