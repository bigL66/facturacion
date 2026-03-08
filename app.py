from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
from datetime import datetime, date
from functools import wraps

app = Flask(__name__)
app.secret_key = 'facturacion_secret_key_2024'

DB_PATH = os.path.join(os.path.dirname(__file__), 'facturacion.db')

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def init_db():
    conn = get_db()
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        rol TEXT DEFAULT 'usuario',
        activo INTEGER DEFAULT 1,
        creado TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS clientes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        ruc TEXT,
        email TEXT,
        telefono TEXT,
        direccion TEXT,
        tipo TEXT DEFAULT 'cliente',
        activo INTEGER DEFAULT 1,
        creado TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS proveedores (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        ruc TEXT,
        email TEXT,
        telefono TEXT,
        direccion TEXT,
        activo INTEGER DEFAULT 1,
        creado TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS productos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        codigo TEXT UNIQUE,
        nombre TEXT NOT NULL,
        descripcion TEXT,
        categoria TEXT,
        precio_compra REAL DEFAULT 0,
        precio_venta REAL DEFAULT 0,
        stock INTEGER DEFAULT 0,
        stock_minimo INTEGER DEFAULT 5,
        unidad TEXT DEFAULT 'unidad',
        activo INTEGER DEFAULT 1,
        creado TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS facturas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        numero TEXT UNIQUE NOT NULL,
        cliente_id INTEGER,
        tipo TEXT DEFAULT 'venta',
        fecha TEXT DEFAULT CURRENT_DATE,
        subtotal REAL DEFAULT 0,
        iva REAL DEFAULT 0,
        total REAL DEFAULT 0,
        estado TEXT DEFAULT 'pendiente',
        observaciones TEXT,
        usuario_id INTEGER,
        creado TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(cliente_id) REFERENCES clientes(id),
        FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS factura_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        factura_id INTEGER,
        producto_id INTEGER,
        descripcion TEXT,
        cantidad REAL DEFAULT 1,
        precio_unitario REAL DEFAULT 0,
        subtotal REAL DEFAULT 0,
        FOREIGN KEY(factura_id) REFERENCES facturas(id),
        FOREIGN KEY(producto_id) REFERENCES productos(id)
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS compras (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        numero TEXT UNIQUE NOT NULL,
        proveedor_id INTEGER,
        fecha TEXT DEFAULT CURRENT_DATE,
        subtotal REAL DEFAULT 0,
        iva REAL DEFAULT 0,
        total REAL DEFAULT 0,
        estado TEXT DEFAULT 'recibido',
        observaciones TEXT,
        usuario_id INTEGER,
        creado TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(proveedor_id) REFERENCES proveedores(id)
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS compra_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        compra_id INTEGER,
        producto_id INTEGER,
        descripcion TEXT,
        cantidad REAL DEFAULT 1,
        precio_unitario REAL DEFAULT 0,
        subtotal REAL DEFAULT 0,
        FOREIGN KEY(compra_id) REFERENCES compras(id),
        FOREIGN KEY(producto_id) REFERENCES productos(id)
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS gastos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        descripcion TEXT NOT NULL,
        categoria TEXT,
        monto REAL DEFAULT 0,
        fecha TEXT DEFAULT CURRENT_DATE,
        comprobante TEXT,
        usuario_id INTEGER,
        activo INTEGER DEFAULT 1,
        creado TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS cuentas_cobrar (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        factura_id INTEGER,
        cliente_id INTEGER,
        monto_total REAL DEFAULT 0,
        monto_pagado REAL DEFAULT 0,
        fecha_vencimiento TEXT,
        estado TEXT DEFAULT 'pendiente',
        FOREIGN KEY(factura_id) REFERENCES facturas(id),
        FOREIGN KEY(cliente_id) REFERENCES clientes(id)
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS cuentas_pagar (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        compra_id INTEGER,
        proveedor_id INTEGER,
        monto_total REAL DEFAULT 0,
        monto_pagado REAL DEFAULT 0,
        fecha_vencimiento TEXT,
        estado TEXT DEFAULT 'pendiente',
        FOREIGN KEY(compra_id) REFERENCES compras(id),
        FOREIGN KEY(proveedor_id) REFERENCES proveedores(id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS pagos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tipo TEXT,
        referencia_id INTEGER,
        monto REAL DEFAULT 0,
        metodo TEXT DEFAULT 'efectivo',
        fecha TEXT DEFAULT CURRENT_DATE,
        observaciones TEXT,
        usuario_id INTEGER,
        creado TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    # Admin por defecto
    c.execute('SELECT id FROM usuarios WHERE email = ?', ('admin@sistema.com',))
    if not c.fetchone():
        c.execute('INSERT INTO usuarios (nombre, email, password, rol) VALUES (?, ?, ?, ?)',
                  ('Administrador', 'admin@sistema.com', generate_password_hash('admin123'), 'admin'))
    
    # Datos de demo
    c.execute('SELECT COUNT(*) FROM clientes')
    if c.fetchone()[0] == 0:
        clientes = [
            ('Juan Pérez', '80012345-6', 'juan@email.com', '0981-123456', 'Asunción, PY'),
            ('María López', '80098765-4', 'maria@email.com', '0982-654321', 'San Lorenzo, PY'),
            ('Empresa ABC SRL', '80055555-5', 'abc@empresa.com', '021-555555', 'Luque, PY'),
        ]
        c.executemany('INSERT INTO clientes (nombre, ruc, email, telefono, direccion) VALUES (?,?,?,?,?)', clientes)
        
        proveedores = [
            ('Distribuidora XYZ', '80011111-1', 'xyz@dist.com', '021-111111', 'Asunción, PY'),
            ('Importadora Global', '80022222-2', 'global@imp.com', '021-222222', 'CDE, PY'),
        ]
        c.executemany('INSERT INTO proveedores (nombre, ruc, email, telefono, direccion) VALUES (?,?,?,?,?)', proveedores)
        
        productos = [
            ('P001', 'Laptop HP 15"', 'Laptop Intel Core i5', 'Electrónica', 800000, 1200000, 10, 2, 'unidad'),
            ('P002', 'Mouse Inalámbrico', 'Mouse USB inalámbrico', 'Accesorios', 30000, 55000, 50, 5, 'unidad'),
            ('P003', 'Teclado USB', 'Teclado español USB', 'Accesorios', 40000, 70000, 30, 5, 'unidad'),
            ('P004', 'Monitor 24"', 'Monitor Full HD LED', 'Electrónica', 500000, 750000, 8, 2, 'unidad'),
            ('P005', 'Papel A4 x500', 'Resma papel A4', 'Papelería', 18000, 30000, 100, 10, 'resma'),
        ]
        c.executemany('INSERT INTO productos (codigo, nombre, descripcion, categoria, precio_compra, precio_venta, stock, stock_minimo, unidad) VALUES (?,?,?,?,?,?,?,?,?)', productos)
    
    conn.commit()
    conn.close()

# ============ AUTH ============
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        conn = get_db()
        user = conn.execute('SELECT * FROM usuarios WHERE email = ? AND activo = 1', (email,)).fetchone()
        conn.close()
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['user_nombre'] = user['nombre']
            session['user_rol'] = user['rol']
            return redirect(url_for('dashboard'))
        flash('Email o contraseña incorrectos', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ============ DASHBOARD ============
@app.route('/dashboard')
@login_required
def dashboard():
    conn = get_db()
    stats = {
        'clientes': conn.execute('SELECT COUNT(*) FROM clientes WHERE activo=1').fetchone()[0],
        'productos': conn.execute('SELECT COUNT(*) FROM productos WHERE activo=1').fetchone()[0],
        'facturas_mes': conn.execute("SELECT COUNT(*) FROM facturas WHERE strftime('%Y-%m', fecha) = strftime('%Y-%m', 'now')").fetchone()[0],
        'ventas_mes': conn.execute("SELECT COALESCE(SUM(total),0) FROM facturas WHERE strftime('%Y-%m', fecha) = strftime('%Y-%m', 'now') AND estado != 'anulada'").fetchone()[0],
        'cobrar': conn.execute("SELECT COALESCE(SUM(monto_total - monto_pagado),0) FROM cuentas_cobrar WHERE estado='pendiente'").fetchone()[0],
        'pagar': conn.execute("SELECT COALESCE(SUM(monto_total - monto_pagado),0) FROM cuentas_pagar WHERE estado='pendiente'").fetchone()[0],
        'stock_bajo': conn.execute('SELECT COUNT(*) FROM productos WHERE stock <= stock_minimo AND activo=1').fetchone()[0],
        'gastos_mes': conn.execute("SELECT COALESCE(SUM(monto),0) FROM gastos WHERE strftime('%Y-%m', fecha) = strftime('%Y-%m', 'now') AND activo=1").fetchone()[0],
    }
    facturas_recientes = conn.execute('''
        SELECT f.*, c.nombre as cliente_nombre FROM facturas f 
        LEFT JOIN clientes c ON f.cliente_id = c.id 
        ORDER BY f.creado DESC LIMIT 5
    ''').fetchall()
    productos_bajo_stock = conn.execute(
        'SELECT * FROM productos WHERE stock <= stock_minimo AND activo=1 LIMIT 5'
    ).fetchall()
    conn.close()
    return render_template('dashboard.html', stats=stats, facturas_recientes=facturas_recientes, productos_bajo_stock=productos_bajo_stock)

# ============ CLIENTES ============
@app.route('/clientes')
@login_required
def clientes():
    conn = get_db()
    lista = conn.execute('SELECT * FROM clientes WHERE activo=1 ORDER BY nombre').fetchall()
    conn.close()
    return render_template('clientes.html', clientes=lista)

@app.route('/clientes/nuevo', methods=['GET', 'POST'])
@login_required
def cliente_nuevo():
    if request.method == 'POST':
        conn = get_db()
        conn.execute('INSERT INTO clientes (nombre, ruc, email, telefono, direccion, tipo) VALUES (?,?,?,?,?,?)',
            (request.form['nombre'], request.form.get('ruc'), request.form.get('email'),
             request.form.get('telefono'), request.form.get('direccion'), request.form.get('tipo', 'cliente')))
        conn.commit(); conn.close()
        flash('Cliente creado exitosamente', 'success')
        return redirect(url_for('clientes'))
    return render_template('cliente_form.html', cliente=None)

@app.route('/clientes/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def cliente_editar(id):
    conn = get_db()
    if request.method == 'POST':
        conn.execute('UPDATE clientes SET nombre=?, ruc=?, email=?, telefono=?, direccion=?, tipo=? WHERE id=?',
            (request.form['nombre'], request.form.get('ruc'), request.form.get('email'),
             request.form.get('telefono'), request.form.get('direccion'), request.form.get('tipo', 'cliente'), id))
        conn.commit(); conn.close()
        flash('Cliente actualizado', 'success')
        return redirect(url_for('clientes'))
    cliente = conn.execute('SELECT * FROM clientes WHERE id=?', (id,)).fetchone()
    conn.close()
    return render_template('cliente_form.html', cliente=cliente)

@app.route('/clientes/<int:id>/eliminar', methods=['POST'])
@login_required
def cliente_eliminar(id):
    conn = get_db()
    conn.execute('UPDATE clientes SET activo=0 WHERE id=?', (id,))
    conn.commit(); conn.close()
    flash('Cliente eliminado', 'success')
    return redirect(url_for('clientes'))

# ============ PROVEEDORES ============
@app.route('/proveedores')
@login_required
def proveedores():
    conn = get_db()
    lista = conn.execute('SELECT * FROM proveedores WHERE activo=1 ORDER BY nombre').fetchall()
    conn.close()
    return render_template('proveedores.html', proveedores=lista)

@app.route('/proveedores/nuevo', methods=['GET', 'POST'])
@login_required
def proveedor_nuevo():
    if request.method == 'POST':
        conn = get_db()
        conn.execute('INSERT INTO proveedores (nombre, ruc, email, telefono, direccion) VALUES (?,?,?,?,?)',
            (request.form['nombre'], request.form.get('ruc'), request.form.get('email'),
             request.form.get('telefono'), request.form.get('direccion')))
        conn.commit(); conn.close()
        flash('Proveedor creado exitosamente', 'success')
        return redirect(url_for('proveedores'))
    return render_template('proveedor_form.html', proveedor=None)

@app.route('/proveedores/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def proveedor_editar(id):
    conn = get_db()
    if request.method == 'POST':
        conn.execute('UPDATE proveedores SET nombre=?, ruc=?, email=?, telefono=?, direccion=? WHERE id=?',
            (request.form['nombre'], request.form.get('ruc'), request.form.get('email'),
             request.form.get('telefono'), request.form.get('direccion'), id))
        conn.commit(); conn.close()
        flash('Proveedor actualizado', 'success')
        return redirect(url_for('proveedores'))
    prov = conn.execute('SELECT * FROM proveedores WHERE id=?', (id,)).fetchone()
    conn.close()
    return render_template('proveedor_form.html', proveedor=prov)

@app.route('/proveedores/<int:id>/eliminar', methods=['POST'])
@login_required
def proveedor_eliminar(id):
    conn = get_db()
    conn.execute('UPDATE proveedores SET activo=0 WHERE id=?', (id,))
    conn.commit(); conn.close()
    flash('Proveedor eliminado', 'success')
    return redirect(url_for('proveedores'))

# ============ PRODUCTOS ============
@app.route('/productos')
@login_required
def productos():
    conn = get_db()
    lista = conn.execute('SELECT * FROM productos WHERE activo=1 ORDER BY nombre').fetchall()
    conn.close()
    return render_template('productos.html', productos=lista)

@app.route('/productos/nuevo', methods=['GET', 'POST'])
@login_required
def producto_nuevo():
    if request.method == 'POST':
        conn = get_db()
        conn.execute('''INSERT INTO productos (codigo, nombre, descripcion, categoria, precio_compra, precio_venta, stock, stock_minimo, unidad) 
                        VALUES (?,?,?,?,?,?,?,?,?)''',
            (request.form.get('codigo'), request.form['nombre'], request.form.get('descripcion'),
             request.form.get('categoria'), float(request.form.get('precio_compra', 0)),
             float(request.form.get('precio_venta', 0)), int(request.form.get('stock', 0)),
             int(request.form.get('stock_minimo', 5)), request.form.get('unidad', 'unidad')))
        conn.commit(); conn.close()
        flash('Producto creado exitosamente', 'success')
        return redirect(url_for('productos'))
    return render_template('producto_form.html', producto=None)

@app.route('/productos/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def producto_editar(id):
    conn = get_db()
    if request.method == 'POST':
        conn.execute('''UPDATE productos SET codigo=?, nombre=?, descripcion=?, categoria=?, precio_compra=?, 
                        precio_venta=?, stock=?, stock_minimo=?, unidad=? WHERE id=?''',
            (request.form.get('codigo'), request.form['nombre'], request.form.get('descripcion'),
             request.form.get('categoria'), float(request.form.get('precio_compra', 0)),
             float(request.form.get('precio_venta', 0)), int(request.form.get('stock', 0)),
             int(request.form.get('stock_minimo', 5)), request.form.get('unidad', 'unidad'), id))
        conn.commit(); conn.close()
        flash('Producto actualizado', 'success')
        return redirect(url_for('productos'))
    prod = conn.execute('SELECT * FROM productos WHERE id=?', (id,)).fetchone()
    conn.close()
    return render_template('producto_form.html', producto=prod)

@app.route('/productos/<int:id>/eliminar', methods=['POST'])
@login_required
def producto_eliminar(id):
    conn = get_db()
    conn.execute('UPDATE productos SET activo=0 WHERE id=?', (id,))
    conn.commit(); conn.close()
    flash('Producto eliminado', 'success')
    return redirect(url_for('productos'))

@app.route('/api/productos')
@login_required
def api_productos():
    conn = get_db()
    prods = conn.execute('SELECT * FROM productos WHERE activo=1 ORDER BY nombre').fetchall()
    conn.close()
    return jsonify([dict(p) for p in prods])

@app.route('/api/clientes')
@login_required
def api_clientes():
    conn = get_db()
    clts = conn.execute('SELECT * FROM clientes WHERE activo=1 ORDER BY nombre').fetchall()
    conn.close()
    return jsonify([dict(c) for c in clts])

# ============ VENTAS / FACTURAS ============
@app.route('/ventas')
@login_required
def ventas():
    conn = get_db()
    lista = conn.execute('''
        SELECT f.*, c.nombre as cliente_nombre FROM facturas f 
        LEFT JOIN clientes c ON f.cliente_id = c.id 
        ORDER BY f.creado DESC
    ''').fetchall()
    conn.close()
    return render_template('ventas.html', facturas=lista)

@app.route('/ventas/nueva', methods=['GET', 'POST'])
@login_required
def venta_nueva():
    if request.method == 'POST':
        conn = get_db()
        # Generar número de factura
        ultimo = conn.execute("SELECT numero FROM facturas ORDER BY id DESC LIMIT 1").fetchone()
        if ultimo:
            try:
                num = int(ultimo['numero'].split('-')[1]) + 1
            except:
                num = 1
        else:
            num = 1
        numero = f"FAC-{num:06d}"
        
        cliente_id = request.form.get('cliente_id') or None
        fecha = request.form.get('fecha', date.today().isoformat())
        observaciones = request.form.get('observaciones', '')
        
        productos_ids = request.form.getlist('producto_id[]')
        cantidades = request.form.getlist('cantidad[]')
        precios = request.form.getlist('precio[]')
        descripciones = request.form.getlist('descripcion_item[]')
        
        subtotal = 0
        items = []
        for i in range(len(productos_ids)):
            if productos_ids[i] and cantidades[i] and precios[i]:
                cant = float(cantidades[i])
                precio = float(precios[i])
                sub = cant * precio
                subtotal += sub
                items.append((productos_ids[i], descripciones[i] if i < len(descripciones) else '', cant, precio, sub))
        
        iva = subtotal * 0.10
        total = subtotal + iva
        
        cur = conn.execute('''INSERT INTO facturas (numero, cliente_id, fecha, subtotal, iva, total, observaciones, usuario_id)
                              VALUES (?,?,?,?,?,?,?,?)''',
            (numero, cliente_id, fecha, subtotal, iva, total, observaciones, session['user_id']))
        factura_id = cur.lastrowid
        
        for prod_id, desc, cant, precio, sub in items:
            conn.execute('''INSERT INTO factura_items (factura_id, producto_id, descripcion, cantidad, precio_unitario, subtotal)
                            VALUES (?,?,?,?,?,?)''', (factura_id, prod_id, desc, cant, precio, sub))
            # Actualizar stock
            conn.execute('UPDATE productos SET stock = stock - ? WHERE id=?', (cant, prod_id))
        
        # Crear cuenta a cobrar
        conn.execute('''INSERT INTO cuentas_cobrar (factura_id, cliente_id, monto_total, fecha_vencimiento)
                        VALUES (?,?,?,date('now','+30 days'))''', (factura_id, cliente_id, total))
        
        conn.commit(); conn.close()
        flash(f'Factura {numero} creada exitosamente', 'success')
        return redirect(url_for('venta_ver', id=factura_id))
    
    conn = get_db()
    clientes = conn.execute('SELECT * FROM clientes WHERE activo=1 ORDER BY nombre').fetchall()
    productos = conn.execute('SELECT * FROM productos WHERE activo=1 ORDER BY nombre').fetchall()
    conn.close()
    return render_template('venta_form.html', clientes=clientes, productos=productos)

@app.route('/ventas/<int:id>')
@login_required
def venta_ver(id):
    conn = get_db()
    factura = conn.execute('''SELECT f.*, c.nombre as cliente_nombre, c.ruc as cliente_ruc, 
                              c.email as cliente_email, c.telefono as cliente_telefono,
                              c.direccion as cliente_direccion
                              FROM facturas f LEFT JOIN clientes c ON f.cliente_id = c.id WHERE f.id=?''', (id,)).fetchone()
    items = conn.execute('''SELECT fi.*, p.nombre as producto_nombre, p.codigo as producto_codigo
                            FROM factura_items fi LEFT JOIN productos p ON fi.producto_id = p.id
                            WHERE fi.factura_id=?''', (id,)).fetchall()
    conn.close()
    return render_template('venta_ver.html', factura=factura, items=items)

@app.route('/ventas/<int:id>/anular', methods=['POST'])
@login_required
def venta_anular(id):
    conn = get_db()
    factura = conn.execute('SELECT * FROM facturas WHERE id=?', (id,)).fetchone()
    if factura:
        conn.execute("UPDATE facturas SET estado='anulada' WHERE id=?", (id,))
        # Devolver stock
        items = conn.execute('SELECT * FROM factura_items WHERE factura_id=?', (id,)).fetchall()
        for item in items:
            conn.execute('UPDATE productos SET stock = stock + ? WHERE id=?', (item['cantidad'], item['producto_id']))
        conn.execute("UPDATE cuentas_cobrar SET estado='anulada' WHERE factura_id=?", (id,))
        conn.commit()
    conn.close()
    flash('Factura anulada', 'warning')
    return redirect(url_for('ventas'))

@app.route('/ventas/<int:id>/eliminar', methods=['POST'])
@login_required
def venta_eliminar(id):
    conn = get_db()
    conn.execute('DELETE FROM factura_items WHERE factura_id=?', (id,))
    conn.execute('DELETE FROM cuentas_cobrar WHERE factura_id=?', (id,))
    conn.execute('DELETE FROM facturas WHERE id=?', (id,))
    conn.commit(); conn.close()
    flash('Factura eliminada permanentemente', 'danger')
    return redirect(url_for('ventas'))

# ============ COMPRAS ============
@app.route('/compras')
@login_required
def compras():
    conn = get_db()
    lista = conn.execute('''SELECT c.*, p.nombre as proveedor_nombre FROM compras c
                            LEFT JOIN proveedores p ON c.proveedor_id = p.id ORDER BY c.creado DESC''').fetchall()
    conn.close()
    return render_template('compras.html', compras=lista)

@app.route('/compras/nueva', methods=['GET', 'POST'])
@login_required
def compra_nueva():
    if request.method == 'POST':
        conn = get_db()
        ultimo = conn.execute("SELECT numero FROM compras ORDER BY id DESC LIMIT 1").fetchone()
        num = int(ultimo['numero'].split('-')[1]) + 1 if ultimo else 1
        numero = f"COM-{num:06d}"
        
        proveedor_id = request.form.get('proveedor_id') or None
        fecha = request.form.get('fecha', date.today().isoformat())
        
        productos_ids = request.form.getlist('producto_id[]')
        cantidades = request.form.getlist('cantidad[]')
        precios = request.form.getlist('precio[]')
        descripciones = request.form.getlist('descripcion_item[]')
        
        subtotal = 0
        items = []
        for i in range(len(productos_ids)):
            if productos_ids[i] and cantidades[i] and precios[i]:
                cant = float(cantidades[i]); precio = float(precios[i]); sub = cant * precio
                subtotal += sub
                items.append((productos_ids[i], descripciones[i] if i < len(descripciones) else '', cant, precio, sub))
        
        iva = subtotal * 0.10; total = subtotal + iva
        
        cur = conn.execute('''INSERT INTO compras (numero, proveedor_id, fecha, subtotal, iva, total, usuario_id)
                              VALUES (?,?,?,?,?,?,?)''',
            (numero, proveedor_id, fecha, subtotal, iva, total, session['user_id']))
        compra_id = cur.lastrowid
        
        for prod_id, desc, cant, precio, sub in items:
            conn.execute('''INSERT INTO compra_items (compra_id, producto_id, descripcion, cantidad, precio_unitario, subtotal)
                            VALUES (?,?,?,?,?,?)''', (compra_id, prod_id, desc, cant, precio, sub))
            conn.execute('UPDATE productos SET stock = stock + ?, precio_compra = ? WHERE id=?', (cant, precio, prod_id))
        
        conn.execute('''INSERT INTO cuentas_pagar (compra_id, proveedor_id, monto_total, fecha_vencimiento)
                        VALUES (?,?,?,date('now','+30 days'))''', (compra_id, proveedor_id, total))
        
        conn.commit(); conn.close()
        flash(f'Compra {numero} registrada exitosamente', 'success')
        return redirect(url_for('compras'))
    
    conn = get_db()
    proveedores = conn.execute('SELECT * FROM proveedores WHERE activo=1 ORDER BY nombre').fetchall()
    productos = conn.execute('SELECT * FROM productos WHERE activo=1 ORDER BY nombre').fetchall()
    conn.close()
    return render_template('compra_form.html', proveedores=proveedores, productos=productos)

@app.route('/compras/<int:id>/eliminar', methods=['POST'])
@login_required
def compra_eliminar(id):
    conn = get_db()
    conn.execute('DELETE FROM compra_items WHERE compra_id=?', (id,))
    conn.execute('DELETE FROM cuentas_pagar WHERE compra_id=?', (id,))
    conn.execute('DELETE FROM compras WHERE id=?', (id,))
    conn.commit(); conn.close()
    flash('Compra eliminada', 'danger')
    return redirect(url_for('compras'))

# ============ GASTOS ============
@app.route('/gastos')
@login_required
def gastos():
    conn = get_db()
    lista = conn.execute('SELECT * FROM gastos WHERE activo=1 ORDER BY fecha DESC').fetchall()
    conn.close()
    return render_template('gastos.html', gastos=lista)

@app.route('/gastos/nuevo', methods=['GET', 'POST'])
@login_required
def gasto_nuevo():
    if request.method == 'POST':
        conn = get_db()
        conn.execute('INSERT INTO gastos (descripcion, categoria, monto, fecha, comprobante, usuario_id) VALUES (?,?,?,?,?,?)',
            (request.form['descripcion'], request.form.get('categoria'), float(request.form.get('monto', 0)),
             request.form.get('fecha', date.today().isoformat()), request.form.get('comprobante'), session['user_id']))
        conn.commit(); conn.close()
        flash('Gasto registrado', 'success')
        return redirect(url_for('gastos'))
    return render_template('gasto_form.html', gasto=None)

@app.route('/gastos/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def gasto_editar(id):
    conn = get_db()
    if request.method == 'POST':
        conn.execute('UPDATE gastos SET descripcion=?, categoria=?, monto=?, fecha=?, comprobante=? WHERE id=?',
            (request.form['descripcion'], request.form.get('categoria'), float(request.form.get('monto', 0)),
             request.form.get('fecha'), request.form.get('comprobante'), id))
        conn.commit(); conn.close()
        flash('Gasto actualizado', 'success')
        return redirect(url_for('gastos'))
    gasto = conn.execute('SELECT * FROM gastos WHERE id=?', (id,)).fetchone()
    conn.close()
    return render_template('gasto_form.html', gasto=gasto)

@app.route('/gastos/<int:id>/eliminar', methods=['POST'])
@login_required
def gasto_eliminar(id):
    conn = get_db()
    conn.execute('UPDATE gastos SET activo=0 WHERE id=?', (id,))
    conn.commit(); conn.close()
    flash('Gasto eliminado', 'success')
    return redirect(url_for('gastos'))

# ============ INVENTARIO ============
@app.route('/inventario')
@login_required
def inventario():
    conn = get_db()
    productos = conn.execute('SELECT * FROM productos WHERE activo=1 ORDER BY nombre').fetchall()
    conn.close()
    return render_template('inventario.html', productos=productos)

# ============ CUENTAS ============
@app.route('/cuentas-cobrar')
@login_required
def cuentas_cobrar():
    conn = get_db()
    lista = conn.execute('''SELECT cc.*, f.numero as factura_numero, c.nombre as cliente_nombre
                            FROM cuentas_cobrar cc 
                            LEFT JOIN facturas f ON cc.factura_id = f.id
                            LEFT JOIN clientes c ON cc.cliente_id = c.id
                            WHERE cc.estado != 'anulada'
                            ORDER BY cc.fecha_vencimiento''').fetchall()
    conn.close()
    return render_template('cuentas_cobrar.html', cuentas=lista)

@app.route('/cuentas-cobrar/<int:id>/pagar', methods=['POST'])
@login_required
def cobrar_pago(id):
    conn = get_db()
    monto = float(request.form.get('monto', 0))
    cc = conn.execute('SELECT * FROM cuentas_cobrar WHERE id=?', (id,)).fetchone()
    if cc:
        nuevo_pagado = cc['monto_pagado'] + monto
        estado = 'pagado' if nuevo_pagado >= cc['monto_total'] else 'parcial'
        conn.execute('UPDATE cuentas_cobrar SET monto_pagado=?, estado=? WHERE id=?', (nuevo_pagado, estado, id))
        if estado == 'pagado':
            conn.execute("UPDATE facturas SET estado='pagada' WHERE id=?", (cc['factura_id'],))
        conn.commit()
    conn.close()
    flash('Pago registrado', 'success')
    return redirect(url_for('cuentas_cobrar'))

@app.route('/cuentas-pagar')
@login_required
def cuentas_pagar():
    conn = get_db()
    lista = conn.execute('''SELECT cp.*, c.numero as compra_numero, p.nombre as proveedor_nombre
                            FROM cuentas_pagar cp
                            LEFT JOIN compras c ON cp.compra_id = c.id
                            LEFT JOIN proveedores p ON cp.proveedor_id = p.id
                            WHERE cp.estado != 'anulada'
                            ORDER BY cp.fecha_vencimiento''').fetchall()
    conn.close()
    return render_template('cuentas_pagar.html', cuentas=lista)

@app.route('/cuentas-pagar/<int:id>/pagar', methods=['POST'])
@login_required
def pagar_pago(id):
    conn = get_db()
    monto = float(request.form.get('monto', 0))
    cp = conn.execute('SELECT * FROM cuentas_pagar WHERE id=?', (id,)).fetchone()
    if cp:
        nuevo_pagado = cp['monto_pagado'] + monto
        estado = 'pagado' if nuevo_pagado >= cp['monto_total'] else 'parcial'
        conn.execute('UPDATE cuentas_pagar SET monto_pagado=?, estado=? WHERE id=?', (nuevo_pagado, estado, id))
        conn.commit()
    conn.close()
    flash('Pago registrado', 'success')
    return redirect(url_for('cuentas_pagar'))

# ============ REPORTES ============
@app.route('/reportes')
@login_required
def reportes():
    conn = get_db()
    # Ventas por mes (últimos 6 meses)
    ventas_mes = conn.execute("""
        SELECT strftime('%Y-%m', fecha) as mes, SUM(total) as total, COUNT(*) as cantidad
        FROM facturas WHERE estado != 'anulada'
        GROUP BY strftime('%Y-%m', fecha)
        ORDER BY mes DESC LIMIT 6
    """).fetchall()
    
    top_productos = conn.execute("""
        SELECT p.nombre, SUM(fi.cantidad) as total_vendido, SUM(fi.subtotal) as total_monto
        FROM factura_items fi JOIN productos p ON fi.producto_id = p.id
        GROUP BY fi.producto_id ORDER BY total_vendido DESC LIMIT 5
    """).fetchall()
    
    top_clientes = conn.execute("""
        SELECT c.nombre, COUNT(f.id) as total_facturas, SUM(f.total) as total_monto
        FROM facturas f JOIN clientes c ON f.cliente_id = c.id
        WHERE f.estado != 'anulada'
        GROUP BY f.cliente_id ORDER BY total_monto DESC LIMIT 5
    """).fetchall()
    
    resumen = {
        'total_ventas': conn.execute("SELECT COALESCE(SUM(total),0) FROM facturas WHERE estado!='anulada'").fetchone()[0],
        'total_compras': conn.execute("SELECT COALESCE(SUM(total),0) FROM compras").fetchone()[0],
        'total_gastos': conn.execute("SELECT COALESCE(SUM(monto),0) FROM gastos WHERE activo=1").fetchone()[0],
    }
    resumen['utilidad'] = resumen['total_ventas'] - resumen['total_compras'] - resumen['total_gastos']
    conn.close()
    return render_template('reportes.html', ventas_mes=ventas_mes, top_productos=top_productos, 
                           top_clientes=top_clientes, resumen=resumen)

# ============ USUARIOS ============
@app.route('/usuarios')
@login_required
def usuarios():
    if session.get('user_rol') != 'admin':
        flash('Acceso denegado', 'error')
        return redirect(url_for('dashboard'))
    conn = get_db()
    lista = conn.execute('SELECT id, nombre, email, rol, activo, creado FROM usuarios ORDER BY nombre').fetchall()
    conn.close()
    return render_template('usuarios.html', usuarios=lista)

@app.route('/usuarios/nuevo', methods=['GET', 'POST'])
@login_required
def usuario_nuevo():
    if session.get('user_rol') != 'admin':
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        conn = get_db()
        conn.execute('INSERT INTO usuarios (nombre, email, password, rol) VALUES (?,?,?,?)',
            (request.form['nombre'], request.form['email'],
             generate_password_hash(request.form['password']), request.form.get('rol', 'usuario')))
        conn.commit(); conn.close()
        flash('Usuario creado exitosamente', 'success')
        return redirect(url_for('usuarios'))
    return render_template('usuario_form.html', usuario=None)

@app.route('/usuarios/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def usuario_editar(id):
    if session.get('user_rol') != 'admin':
        return redirect(url_for('dashboard'))
    conn = get_db()
    if request.method == 'POST':
        if request.form.get('password'):
            conn.execute('UPDATE usuarios SET nombre=?, email=?, password=?, rol=? WHERE id=?',
                (request.form['nombre'], request.form['email'],
                 generate_password_hash(request.form['password']), request.form.get('rol', 'usuario'), id))
        else:
            conn.execute('UPDATE usuarios SET nombre=?, email=?, rol=? WHERE id=?',
                (request.form['nombre'], request.form['email'], request.form.get('rol', 'usuario'), id))
        conn.commit(); conn.close()
        flash('Usuario actualizado', 'success')
        return redirect(url_for('usuarios'))
    user = conn.execute('SELECT * FROM usuarios WHERE id=?', (id,)).fetchone()
    conn.close()
    return render_template('usuario_form.html', usuario=user)

@app.route('/usuarios/<int:id>/eliminar', methods=['POST'])
@login_required
def usuario_eliminar(id):
    if session.get('user_rol') != 'admin' or id == session.get('user_id'):
        flash('No puedes eliminar este usuario', 'error')
        return redirect(url_for('usuarios'))
    conn = get_db()
    conn.execute('UPDATE usuarios SET activo=0 WHERE id=?', (id,))
    conn.commit(); conn.close()
    flash('Usuario desactivado', 'success')
    return redirect(url_for('usuarios'))

@app.context_processor
def inject_globals():
    return {'now': datetime.now().strftime('%d/%m/%Y'), 'session': session}

if __name__ == '__main__':
    init_db()
    print("\n" + "="*55)
    print("  🧾 SISTEMA DE FACTURACIÓN - INICIADO")
    print("="*55)
    print(f"  URL: http://0.0.0.0:5000")
    print(f"  Usuario: admin@sistema.com")
    print(f"  Contraseña: admin123")
    print("="*55 + "\n")
    app.run(host='0.0.0.0', port=5000, debug=False)
