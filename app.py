from flask import Flask, render_template, request, redirect, session, flash, url_for
from flask_mail import Mail, Message
from dotenv import load_dotenv   # importa load_dotenv
import os
import re

# Cargar las variables desde el archivo .env
load_dotenv()

app = Flask(__name__)
app.secret_key = os.urandom(24)

# Configuración de Flask-Mail con variables seguras
app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER')
app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', 587))
app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS') == 'True'
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = os.getenv('MAIL_DEFAULT_SENDER')

mail = Mail(app)


def juegos_disponibles():
    return [
        {
            'nombre': 'Dragon Ball Sparking! ZERO',
            'precio': '262.50',
            'descripcion': '¡Revive los combates más épicos del universo Dragon Ball! Con gráficos de nueva generación...',
            'plataformas': 'PS5, Xbox Series X|S, PC',
            'genero': 'Lucha / Acción',
            'imagen': 'dragonball.png',
            'icono': '⚡'
        },
        {
            'nombre': 'FIFA 25 (Standard Edition)',
            'precio': '262.50',
            'descripcion': 'El simulador de fútbol más popular del mundo regresa con más realismo, nuevas licencias...',
            'plataformas': 'PS5, Xbox Series X|S, PC',
            'genero': 'Deportes / Simulación',
            'imagen': 'fifa25.png',
            'icono': '⚽'
        },
        {
            'nombre': 'Crash Team Racing: Nitro-Fueled',
            'precio': '150.00',
            'descripcion': '¡Prepárate para acelerar al fondo! CTR Nitro-Fueled es la experiencia definitiva de karts...',
            'plataformas': 'PS4, Xbox One, Nintendo Switch',
            'genero': 'Carreras / Arcade',
            'imagen': 'crash.png',
            'icono': '🏁'
        },
        {
            'nombre': 'Super Smash Bros Ultimate',
            'precio': '225.00',
            'descripcion': '¡Juego de lucha de ensueño! Con más de 80 personajes de franquicias icónicas...',
            'plataformas': 'Nintendo Switch',
            'genero': 'Lucha / Party Game',
            'imagen': 'smash.png',
            'icono': '🔥'
        }
    ]

@app.route('/')
def inicio():
    return render_template('index.html')

@app.route('/catalogo')
def catalogo():
    juegos = juegos_disponibles()
    return render_template('catalogo.html', juegos=juegos)

@app.route('/agregar_carrito/<nombre_juego>', methods=['POST'])
def agregar_carrito(nombre_juego):
    if 'carrito' not in session:
        session['carrito'] = []

    carrito = session['carrito']

    for item in carrito:
        if item['nombre'] == nombre_juego:
            item['cantidad'] += 1
            break
    else:
        for juego in juegos_disponibles():
            if juego['nombre'] == nombre_juego:
                nuevo = juego.copy()
                nuevo['cantidad'] = 1
                carrito.append(nuevo)
                break

    session['carrito'] = carrito
    session.modified = True
    flash(f"{nombre_juego} añadido al carrito.")
    return redirect(url_for('catalogo'))

@app.route('/carrito')
def carrito():
    carrito = session.get('carrito', [])
    total = sum(float(j['precio']) * j['cantidad'] for j in carrito)
    return render_template('carrito.html', carrito=carrito, total=total)

@app.route('/pago', methods=['GET', 'POST'])
def pago():
    carrito = session.get('carrito', [])
    if not carrito:
        return redirect(url_for('catalogo'))

    if request.method == 'POST':
        nombre = request.form.get('nombre', '').strip()
        correo = request.form.get('email', '').strip()
        metodo = request.form.get('metodo_pago')
        errores = []

        if not nombre:
            errores.append("El nombre es obligatorio.")
        if not re.fullmatch(r"[^@]+@[^@]+\.[^@]+", correo):
            errores.append("Correo electrónico inválido.")

        if metodo == 'tarjeta':
            tarjeta = request.form.get('tarjeta', '').strip()
            cvv = request.form.get('cvv', '').strip()
            vencimiento = request.form.get('expiracion', '').strip()

            if not re.fullmatch(r'\d{16}', tarjeta):
                errores.append("El número de tarjeta debe tener 16 dígitos.")
            if not re.fullmatch(r'\d{2}/\d{2}', vencimiento):
                errores.append("La fecha de expiración debe tener formato MM/AA.")
            if not re.fullmatch(r'\d{3,4}', cvv):
                errores.append("El CVV debe tener 3 o 4 dígitos.")

        if errores:
            for error in errores:
                flash(error)
            total = sum(float(j['precio']) * j['cantidad'] for j in carrito)
            return render_template('pago.html', carrito=carrito, total=total)

        # Enviar correo de confirmación
        try:
            total = sum(float(j['precio']) * j['cantidad'] for j in carrito)
            lista_juegos = '\n'.join(f"- {j['nombre']} x{j['cantidad']} (S/ {j['precio']})" for j in carrito)
            tipo_pago = "Tarjeta" if metodo == 'tarjeta' else "QR (Yape/Plin)"

            mensaje = Message(
                subject="🎮 Confirmación de compra - GameZone",
                recipients=[correo],
                body=f"¡Hola {nombre}!\n\nGracias por tu compra en GameZone usando {tipo_pago}.\n\nResumen del pedido:\n{lista_juegos}\n\nTotal: S/ {total:.2f}\n\n¡Que disfrutes tus juegos!"
            )
            mail.send(mensaje)
        except Exception as e:
            flash(f"⚠️ No se pudo enviar el correo: {str(e)}")

        session.pop('carrito', None)
        return render_template('confirmacion.html', nombre=nombre, metodo=metodo)

    total = sum(float(j['precio']) * j['cantidad'] for j in carrito)
    return render_template('pago.html', carrito=carrito, total=total)

@app.route('/confirmacion')
def confirmacion():
    return render_template('confirmacion.html')

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8000))
    app.run(host='0.0.0.0', port=port, debug=True)
