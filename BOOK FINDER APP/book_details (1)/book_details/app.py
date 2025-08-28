from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import mysql.connector
import requests
import base64

app = Flask(__name__)
app.secret_key = '9b3cf9a1d2d84f3db3a23a982ef1b781'

def get_db_connection():
    return mysql.connector.connect(
        host='localhost',
        user='root',
        password='Divi@1810',
        database='library_data6_db'
    )

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM book_users WHERE username=%s AND password=%s", (username, password))
        user = cursor.fetchone()
        conn.close()
        if user:
            session['username'] = username
            return redirect(url_for('home'))
        else:
            return render_template('login.html', error='Invalid Credentials')
    return render_template('login.html')

@app.route('/home')
def home():
    if 'username' in session:
        return render_template('home.html')
    return redirect(url_for('login'))

@app.route('/search')
def search():
    return render_template('search.html')

@app.route('/search_book', methods=['POST'])
def search_book():
    isbn = request.form['isbn'].strip()
    if not isbn:
        return jsonify({"error": "ISBN cannot be empty"})

    
    db_result = search_in_database(isbn)
    if db_result:
        return jsonify(db_result)
    
    
    api_result = search_in_google_books(isbn)
    if api_result:
        return jsonify(api_result)
    
    return jsonify({"error": "Book not found in database or Google Books API"})

def search_in_database(isbn):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT b.*, bl.rack, bl.book_number, bl.department, 
                   TO_BASE64(b.image) as image 
            FROM book_data b
            LEFT JOIN book_library bl ON b.id = bl.book_id
            WHERE b.isbn = %s
        """, (isbn,))
        result = cursor.fetchone()
        
        if result:
            return {
                "source": "Database",
                "book": {
                    "isbn": result['isbn'],
                    "title": result['title'],
                    "authors": result['authors'],
                    "publisher": result['publisher'],
                    "published_date": result['published_date'],
                    "description": result['description'],
                    "categories": result['categories'],
                    "page_count": result['page_count'],
                    "language": result['language'],
                    "kind": result['kind'],
                    "industry_identifiers": result['industry_identifiers']
                },
                "storage": {
                    "rack": result.get('rack', ''),
                    "book_number": result.get('book_number', ''),
                    "department": result.get('department', '')
                },
                "image": result['image']
            }
        return None
        
    except mysql.connector.Error as err:
        print(f"Database error: {err}")
        return None
    finally:
        if conn:
            conn.close()

def search_in_google_books(isbn):
    try:
        response = requests.get(
            f"https://www.googleapis.com/books/v1/volumes?q=isbn:{isbn}",
            timeout=10
        )
        response.raise_for_status()
        data = response.json()
        
        if not data.get('items'):
            return None
            
        info = data['items'][0]['volumeInfo']
        image_url = info.get("imageLinks", {}).get("thumbnail", "")
        
        image_b64 = None
        if image_url:
            try:
                image_data = requests.get(image_url).content
                image_b64 = base64.b64encode(image_data).decode('utf-8')
            except:
                image_b64 = None
        
        return {
            "source": "Google Books API",
            "book": {
                "isbn": isbn,
                "title": info.get('title', ''),
                "authors": ', '.join(info.get('authors', [])),
                "publisher": info.get('publisher', ''),
                "published_date": info.get('publishedDate', ''),
                "description": info.get('description', ''),
                "categories": ', '.join(info.get('categories', [])),
                "page_count": info.get('pageCount', ''),
                "language": info.get('language', ''),
                "kind": data['items'][0].get('kind', ''),
                "industry_identifiers": ', '.join(
                    [f"{iden.get('type')}:{iden.get('identifier')}" 
                     for iden in info.get('industryIdentifiers', [])])
            },
            "storage": {
                "rack": "",
                "book_number": "",
                "department": ""
            },
            "image": image_b64
        }
        
    except requests.exceptions.RequestException as e:
        print(f"Google Books API error: {e}")
        return None

@app.route('/save_book', methods=['POST'])
def save_book():
    data = request.json
    book = data['book']
    storage = data['storage']
    image_b64 = data.get('image')
    image_blob = base64.b64decode(image_b64) if image_b64 else None

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT id FROM book_data WHERE isbn=%s", (book['isbn'],))
        existing = cursor.fetchone()
        
        if existing:
            book_id = existing[0]
            cursor.execute("""
                UPDATE book_data SET 
                title=%s, authors=%s, publisher=%s, published_date=%s, 
                description=%s, categories=%s, page_count=%s, language=%s, 
                kind=%s, industry_identifiers=%s, image=%s 
                WHERE id=%s
            """, (
                book['title'], book['authors'], book['publisher'], book['published_date'],
                book['description'], book['categories'], book.get('page_count'), book.get('language'),
                book.get('kind'), book.get('industry_identifiers'), image_blob, book_id
            ))
            
            cursor.execute("""
                UPDATE book_library SET 
                rack=%s, book_number=%s, department=%s 
                WHERE book_id=%s
            """, (
                storage['rack'], storage['book_number'], storage['department'], book_id
            ))
        else:
            cursor.execute("""
                INSERT INTO book_data (
                    isbn, title, authors, publisher, published_date, 
                    description, categories, page_count, language, 
                    kind, industry_identifiers, image
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                book['isbn'], book['title'], book['authors'], book['publisher'], book['published_date'],
                book['description'], book['categories'], book.get('page_count'), book.get('language'),
                book.get('kind'), book.get('industry_identifiers'), image_blob
            ))
            
            book_id = cursor.lastrowid
            cursor.execute("""
                INSERT INTO book_library (
                    book_id, rack, book_number, department
                ) VALUES (%s, %s, %s, %s)
            """, (
                book_id, storage['rack'], storage['book_number'], storage['department']
            ))

        conn.commit()
        return jsonify({"message": "Book saved successfully"})
    except mysql.connector.Error as err:
        conn.rollback()
        return jsonify({"error": f"Database error: {err}"})
    finally:
        conn.close()

@app.route('/add_edit', methods=['GET'])
def add_edit():
    mode = request.args.get('mode', 'add')
    return render_template('add_edit_book.html', mode=mode)

@app.route('/view_all')
def view_books():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT DISTINCT b.*, TO_BASE64(b.image) as image, ls.rack, ls.book_number, ls.department 
        FROM book_data b 
        JOIN book_library ls ON b.id = ls.book_id 
        ORDER BY b.title ASC
    """)
    books = cursor.fetchall()
    conn.close()
    return render_template('view_all.html', books=books)

@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)