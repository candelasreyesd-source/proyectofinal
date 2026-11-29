# Importa Flask y sus funciones principales para renderizar plantillas, leer formularios, redirigir, manejar sesiones y alertas
from flask import Flask, render_template, request, redirect, url_for, session, flash
# Importa sqlite3 para crear y consultar la base de datos relacional local de usuarios
import sqlite3
# Importa funciones de seguridad para encriptar contraseñas (hash) y verificarlas al iniciar sesión
from werkzeug.security import generate_password_hash, check_password_hash
# Importa MongoClient para establecer conexión con el servidor de MongoDB
from pymongo import MongoClient
# Importa ObjectId para convertir cadenas de texto en identificadores válidos de documentos en MongoDB
from bson.objectid import ObjectId
# Importa datetime para registrar la fecha y hora exacta en que se realiza cada pedido
from datetime import datetime
def crear_app():
    # Crea la instancia principal de la aplicación web Flask
    app = Flask(__name__)
    # Define una clave secreta para cifrar las cookies de sesión y permitir mensajes flash
    app.secret_key = "ebano-secreto-2026"


    # ===== CONFIGURACIÓN DE SQLITE (USUARIOS Y ROLES) =====
    def crear_tabla():
        # Abre o crea el archivo local 'database.db' para almacenar los usuarios
        conn = sqlite3.connect('database.db')
        # Crea un cursor para ejecutar instrucciones SQL sobre la base de datos
        cursor = conn.cursor()
        # Crea la tabla 'usuarios' si aún no existe, con rol 'cliente' por defecto
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                correo TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                rol TEXT NOT NULL DEFAULT 'cliente'
            )
        ''')
        # Busca si ya existe el usuario administrador predeterminado
        cursor.execute("SELECT * FROM usuarios WHERE correo = ?", ("admin@ebano.com",))
        # Si no existe ningún registro para el administrador, lo inserta automáticamente
        if not cursor.fetchone():
            # Inserta el usuario administrador con su contraseña encriptada
            cursor.execute(
                "INSERT INTO usuarios (nombre, correo, password, rol) VALUES (?, ?, ?, ?)",
                ("Administrador", "admin@ebano.com", generate_password_hash("admin123"), "admin")
            )
        # Guarda (confirma) los cambios realizados en la base de datos SQLite
        conn.commit()
        # Cierra la conexión con SQLite para liberar recursos
        conn.close()


    # Ejecuta la función anterior al arrancar el servidor para asegurar que la tabla exista
    crear_tabla()


    # ===== CONFIGURACIÓN DE MONGODB (PRODUCTOS Y PEDIDOS) =====
    # Conecta con el servidor local de MongoDB en el puerto estándar 27017
    client = MongoClient("mongodb://localhost:27017/")
    # Selecciona o crea la base de datos llamada 'ebano_db'
    db = client["ebano_db"]
    # Selecciona la colección 'productos' donde se guarda el catálogo del menú
    productos = db["productos"]
    # Selecciona la colección 'pedidos' donde se almacenan las órdenes de los clientes
    pedidos = db["pedidos"]


    # ===== RUTAS DE NAVEGACIÓN Y CLIENTES =====

    # Define la ruta raíz (página de inicio de la cafetería)
    @app.route('/')
    def index():
        # Verifica si hay un usuario autenticado en la sesión; si no, lo envía al login
        if 'usuario' not in session:
            return redirect(url_for('login'))

        # Obtiene todos los documentos de la colección 'productos' en forma de lista
        lista = list(productos.find())
        # Busca los pedidos pertenecientes al correo del usuario actual, ordenados del más reciente al más antiguo
        mis_pedidos = list(pedidos.find({"cliente_correo": session['correo']}).sort("_id", -1))
        # Renderiza 'index.html' enviando los productos, los pedidos del cliente y su nombre
        return render_template('index.html', productos=lista, mis_pedidos=mis_pedidos, usuario=session['usuario'])


    # Define la ruta para procesar un nuevo pedido (solo acepta peticiones POST)
    @app.route('/pedir/<id>', methods=['POST'])
    def pedir(id):
        # Comprueba que el usuario haya iniciado sesión antes de permitir pedir
        if 'usuario' not in session:
            return redirect(url_for('login'))

        # Busca en MongoDB el producto correspondiente al ObjectId recibido en la URL
        producto = productos.find_one({"_id": ObjectId(id)})
        # Si el producto no existe en la base de datos, muestra un aviso y vuelve al inicio
        if not producto:
            flash('El producto no existe')
            return redirect(url_for('index'))

        # Obtiene la cantidad enviada desde el formulario (valor 1 por defecto) y la convierte a entero
        cantidad = int(request.form.get('cantidad', 1))
        # Evita que un usuario envíe cantidades negativas o iguales a cero
        if cantidad < 1:
            cantidad = 1

        # Construye el diccionario con toda la información del pedido que se guardará en MongoDB
        nuevo_pedido = {
            "cliente_nombre": session['usuario'],
            "cliente_correo": session['correo'],
            "producto_id": str(producto['_id']),
            "producto_nombre": producto['nombre'],
            "precio_unitario": float(producto['precio']),
            "cantidad": cantidad,
            "total": round(float(producto['precio']) * cantidad, 2),
            "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "estado": "Pendiente"
        }

        # Inserta el documento del nuevo pedido en la colección 'pedidos' de MongoDB
        pedidos.insert_one(nuevo_pedido)
        # Crea un mensaje flash de confirmación para mostrarlo en la página principal
        flash(f"Pedido guardado: {cantidad} x {producto['nombre']} (${nuevo_pedido['total']})")
        # Redirige de vuelta a la página principal
        return redirect(url_for('index'))


    # Define la ruta de inicio de sesión para mostrar el formulario (GET) y validar datos (POST)
    @app.route('/login', methods=['GET', 'POST'])
    def login():
        # Si el usuario envió el formulario de acceso (método POST)
        if request.method == 'POST':
            # Recupera el correo escrito en el formulario
            correo = request.form['correo']
            # Recupera la contraseña escrita en el formulario
            password = request.form['password']

            # Conecta con SQLite para buscar al usuario por su correo electrónico
            conn = sqlite3.connect('database.db')
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM usuarios WHERE correo = ?", (correo,))
            # Obtiene la fila del usuario encontrado (o None si no existe)
            usuario = cursor.fetchone()
            # Cierra la conexión con SQLite
            conn.close()

            # Verifica que el usuario exista y que el hash de la contraseña coincida
            if usuario and check_password_hash(usuario[3], password):
                # Guarda el nombre del usuario en la sesión activa
                session['usuario'] = usuario[1]
                # Guarda el correo electrónico en la sesión activa
                session['correo'] = usuario[2]
                # Guarda el rol ('admin' o 'cliente') en la sesión activa
                session['rol'] = usuario[4]

                # Si el rol es 'admin', lo redirige directamente al panel de control
                if usuario[4] == 'admin':
                    return redirect(url_for('dashboard'))
                # Si el rol es 'cliente', lo redirige al menú principal de la tienda
                else:
                    return redirect(url_for('index'))
            else:
                # Si las credenciales fallan, envía un mensaje de error y recarga el login
                flash('Correo o contraseña incorrectos')
                return redirect(url_for('login'))
        # Si la petición es GET, simplemente muestra la plantilla 'login.html'
        return render_template('login.html')


    # Define la ruta de registro para crear cuentas nuevas de clientes
    @app.route('/registro', methods=['GET', 'POST'])
    def registro():
        # Si el usuario envió el formulario de registro (método POST)
        if request.method == 'POST':
            # Lee el nombre completo desde el formulario
            nombre = request.form['nombre']
            # Lee el correo electrónico desde el formulario
            correo = request.form['correo']
            # Encripta la contraseña antes de guardarla en la base de datos
            password = generate_password_hash(request.form['password'])
            try:
                # Conecta con SQLite e inserta el nuevo usuario con rol 'cliente'
                conn = sqlite3.connect('database.db')
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO usuarios (nombre, correo, password, rol) VALUES (?, ?, ?, ?)",
                    (nombre, correo, password, 'cliente')
                )
                # Guarda el nuevo registro en SQLite
                conn.commit()
                # Cierra la conexión con SQLite
                conn.close()
                # Muestra un aviso de éxito y redirige al formulario de inicio de sesión
                flash('Cuenta de cliente creada, ahora inicia sesión')
                return redirect(url_for('login'))
            except sqlite3.IntegrityError:
                # Si el correo ya existe (viola restricción UNIQUE), avisa y recarga el registro
                flash('Ese correo ya está registrado')
                return redirect(url_for('registro'))
        # Si la petición es GET, muestra la plantilla 'registro.html'
        return render_template('registro.html')


    # Define la ruta para cerrar la sesión del usuario
    @app.route('/logout')
    def logout():
        # Elimina todas las variables guardadas en la sesión actual
        session.clear()
        # Redirige al inicio (que a su vez mandará al login)
        return redirect(url_for('index'))


    # ===== RUTAS DEL ADMINISTRADOR (PANEL CRUD EN MONGODB) =====

    # Define la ruta del panel administrativo
    @app.route('/dashboard')
    def dashboard():
        # Si no hay sesión iniciada, envía al login
        if 'usuario' not in session:
            return redirect(url_for('login'))
        # Si el usuario logueado no es administrador, lo devuelve a la tienda
        if session.get('rol') != 'admin':
            return redirect(url_for('index'))

        # Obtiene el texto del buscador desde la URL (?buscar=...) eliminando espacios extra
        busqueda = request.args.get('buscar', '').strip()
        # Si se escribió algo en el buscador, filtra productos por nombre, descripción o categoría
        if busqueda:
            filtro = {
                "$or": [
                    {"nombre": {"$regex": busqueda, "$options": "i"}},
                    {"descripcion": {"$regex": busqueda, "$options": "i"}},
                    {"categoria": {"$regex": busqueda, "$options": "i"}}
                ]
            }
            # Ejecuta la consulta filtrada en MongoDB
            lista = list(productos.find(filtro))
        else:
            # Si no hay búsqueda, obtiene todos los productos registrados
            lista = list(productos.find())

        # Obtiene todos los pedidos de los clientes ordenados del más reciente al más antiguo
        lista_pedidos = list(pedidos.find().sort("_id", -1))

        # Renderiza 'dashboard.html' enviando productos, pedidos, nombre del admin y texto buscado
        return render_template(
            'dashboard.html',
            productos=lista,
            pedidos=lista_pedidos,
            usuario=session['usuario'],
            busqueda=busqueda
        )


    # Define la ruta para marcar un pedido como 'Entregado'
    @app.route('/pedido_entregado/<id>')
    def pedido_entregado(id):
        # Verifica que solo un administrador pueda cambiar el estado del pedido
        if 'usuario' not in session or session.get('rol') != 'admin':
            return redirect(url_for('login'))

        # Actualiza el campo 'estado' a 'Entregado' en MongoDB según el ObjectId del pedido
        pedidos.update_one(
            {"_id": ObjectId(id)},
            {"$set": {"estado": "Entregado"}}
        )
        # Vuelve al panel administrativo
        return redirect(url_for('dashboard'))


    # Define la ruta CREATE del CRUD para agregar un nuevo producto al menú
    @app.route('/agregar', methods=['POST'])
    def agregar():
        # Verifica que el usuario sea administrador antes de insertar datos
        if 'usuario' not in session or session.get('rol') != 'admin':
            return redirect(url_for('login'))

        # Crea el diccionario del nuevo producto a partir de los campos del formulario
        nuevo = {
            "nombre": request.form['nombre'],
            "descripcion": request.form['descripcion'],
            "precio": float(request.form['precio']),
            "categoria": request.form['categoria']
        }
        # Inserta el nuevo producto en la colección 'productos' de MongoDB
        productos.insert_one(nuevo)
        # Redirige al panel administrativo para ver el producto agregado
        return redirect(url_for('dashboard'))


    # Define la ruta DELETE del CRUD para eliminar un producto por su id
    @app.route('/eliminar/<id>')
    def eliminar(id):
        # Verifica que el usuario sea administrador antes de eliminar registros
        if 'usuario' not in session or session.get('rol') != 'admin':
            return redirect(url_for('login'))

        # Borra de MongoDB el documento cuyo '_id' coincida con el parámetro recibido
        productos.delete_one({"_id": ObjectId(id)})
        # Redirige de vuelta al panel administrativo
        return redirect(url_for('dashboard'))


    # Define la ruta UPDATE del CRUD para cargar datos (GET) y guardar cambios (POST) de un producto
    @app.route('/editar/<id>', methods=['GET', 'POST'])
    def editar(id):
        # Verifica que el usuario sea administrador antes de editar productos
        if 'usuario' not in session or session.get('rol') != 'admin':
            return redirect(url_for('login'))

        # Si se envió el formulario con los datos modificados (POST)
        if request.method == 'POST':
            # Actualiza los campos del producto en MongoDB usando el operador $set
            productos.update_one(
                {"_id": ObjectId(id)},
                {"$set": {
                    "nombre": request.form['nombre'],
                    "descripcion": request.form['descripcion'],
                    "precio": float(request.form['precio']),
                    "categoria": request.form['categoria']
                }}
            )
            # Regresa al panel administrativo tras guardar cambios
            return redirect(url_for('dashboard'))

        # Si es petición GET, busca el producto seleccionado para precargarlo en el formulario
        producto = productos.find_one({"_id": ObjectId(id)})
        # Obtiene la lista completa de productos para seguir mostrando la tabla
        lista = list(productos.find())
        # Obtiene la lista de pedidos para que no desaparezca mientras se edita
        lista_pedidos = list(pedidos.find().sort("_id", -1))
        # Renderiza el dashboard pasando 'producto_editar' para activar el modo edición
        return render_template(
            'dashboard.html',
            productos=lista,
            pedidos=lista_pedidos,
            producto_editar=producto,
            usuario=session.get('usuario')
        )
    return app


    # Comprueba si este archivo se está ejecutando directamente y arranca el servidor de desarrollo
if __name__ == '__main__':
    app = crear_app()
    app.run(debug=True)