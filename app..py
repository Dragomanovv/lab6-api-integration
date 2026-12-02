from flask import Flask, request, jsonify, render_template_string, g
import sqlite3

app = Flask(__name__)
app.config['DATABASE'] = 'db.sqlite'

# --- 1. РОБОТА З БАЗОЮ ДАНИХ ---
def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    db = get_db()
    db.executescript('''
        CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, price REAL);
    ''')
    count = db.execute('SELECT COUNT(*) FROM products').fetchone()[0]
    if count == 0:
        db.execute("INSERT INTO products (title, price) VALUES ('Ноутбук Lenovo', 25000)")
        db.execute("INSERT INTO products (title, price) VALUES ('Мишка Logitech', 1200)")
        db.commit()

# --- 2. API (З 5-Ї ЛАБИ) ---
@app.route('/api/v1/products', methods=['GET'])
def api_get_products():
    db = get_db()
    rows = db.execute('SELECT * FROM products').fetchall()
    return jsonify([dict(row) for row in rows]), 200

@app.route('/api/v1/products', methods=['POST'])
def api_create_product():
    data = request.get_json(silent=True)
    if not data or 'title' not in data or 'price' not in data:
        return jsonify({'error': 'Потрібні поля: title та price'}), 400
    
    db = get_db()
    cursor = db.execute('INSERT INTO products (title, price) VALUES (?, ?)', (data['title'], data['price']))
    db.commit()
    return jsonify({'id': cursor.lastrowid, 'title': data['title'], 'price': data['price']}), 201

# --- 3. СТОРІНКА ДЛЯ 6-Ї ЛАБИ (HTML + JS) ---
HTML_PAGE = """
<!DOCTYPE html>
<html lang="uk">
<head>
    <meta charset="UTF-8">
    <title>Лаба 6</title>
    <style>
        body { font-family: Arial; background: #f4f7f6; padding: 20px; }
        .container { max-width: 600px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 4px 8px rgba(0,0,0,0.1); }
        h1 { color: #2c3e50; text-align: center; }
        form { display: flex; gap: 10px; margin-bottom: 20px; }
        input { flex: 1; padding: 10px; border: 1px solid #ccc; border-radius: 4px; }
        button { background-color: #3498db; color: white; border: none; padding: 10px 20px; border-radius: 4px; cursor: pointer; font-weight: bold; }
        button:hover { background-color: #2980b9; }
        .item { border-bottom: 1px solid #eee; padding: 10px 0; display: flex; justify-content: space-between; }
        .item-title { font-weight: bold; color: #2c3e50; }
        .item-price { color: #27ae60; font-weight: bold; }
        #message { padding: 10px; border-radius: 4px; margin-bottom: 15px; display: none; text-align: center; font-weight: bold; }
        #message.success { display: block; background-color: #d4edda; color: #155724; }
        #message.error { display: block; background-color: #f8d7da; color: #721c24; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Товари з API</h1>
        <div id="message"></div>
        <form id="addForm">
            <input type="text" id="title" placeholder="Назва товару" required>
            <input type="number" id="price" placeholder="Ціна" step="0.01" required>
            <button type="submit">Додати</button>
        </form>
        <div id="dataList"></div>
    </div>
    <script>
        const API_URL = '/api/v1/products';
        const form = document.getElementById('addForm');
        const dataList = document.getElementById('dataList');
        const messageBox = document.getElementById('message');

        function showMessage(text, type) {
            messageBox.textContent = text;
            messageBox.className = type;
            setTimeout(() => { messageBox.className = ''; }, 3000);
        }

        async function loadProducts() {
            try {
                const response = await fetch(API_URL);
                if (!response.ok) throw new Error('Помилка сервера');
                const products = await response.json();
                dataList.innerHTML = '';
                
                if (products.length === 0) {
                    dataList.innerHTML = '<p style="text-align:center;">Товарів немає.</p>';
                    return;
                }
                products.forEach(p => {
                    const div = document.createElement('div');
                    div.className = 'item';
                    div.innerHTML = '<span class="item-title">' + p.title + '</span><span class="item-price">' + p.price + ' грн</span>';
                    dataList.appendChild(div);
                });
            } catch (error) {
                showMessage('Помилка завантаження', 'error');
            }
        }

        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            const title = document.getElementById('title').value.trim();
            const price = parseFloat(document.getElementById('price').value);
            
            if(title.length < 2) { showMessage('Назва занадто коротка', 'error'); return; }
            
            try {
                const response = await fetch(API_URL, {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({title: title, price: price})
                });
                if (!response.ok) throw new Error('Помилка додавання');
                showMessage('Успішно додано!', 'success');
                form.reset();
                loadProducts();
            } catch (error) {
                showMessage('Помилка', 'error');
            }
        });
        
        loadProducts();
    </script>
</body>
</html>
"""

@app.route('/api-demo')
def api_demo():
    return render_template_string(HTML_PAGE)

# --- 4. ЗАПУСК ---
if __name__ == '__main__':
    with app.app_context():
        init_db()
    app.run(debug=True)
