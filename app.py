# app.py - VERSIÓN COMPLETA PARA PRODUCCIÓN (Render)
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import os
import random
import urllib.parse

# ---------- CONFIGURACIÓN ----------
app = Flask(__name__)

# Configurar clave secreta desde variable de entorno o usar valor por defecto
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'clave-secreta-desarrollo-local')

# Configurar base de datos para Render (PostgreSQL) o desarrollo local (SQLite)
database_url = os.environ.get('DATABASE_URL')

if database_url:
    # Para Render (PostgreSQL)
    if database_url.startswith('postgres://'):
        database_url = database_url.replace('postgres://', 'postgresql://', 1)
    app.config['SQLALCHEMY_DATABASE_URI'] = database_url
    print(f"✅ Usando PostgreSQL en producción: {database_url[:50]}...")
else:
    # Para desarrollo local (SQLite)
    basedir = os.path.abspath(os.path.dirname(__file__))
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(basedir, "aeropuerto.db")}'
    print("✅ Usando SQLite en desarrollo local")

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'pool_recycle': 300,  # Reciclar conexiones después de 5 minutos
    'pool_pre_ping': True,  # Verificar conexión antes de usar
}

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# ---------- MODELOS ----------
class Usuario(UserMixin, db.Model):
    __tablename__ = 'usuarios'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    nombre_completo = db.Column(db.String(100))
    rol = db.Column(db.String(20), nullable=False)

class Aerolinea(db.Model):
    __tablename__ = 'aerolineas'
    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(10), unique=True, nullable=False)
    nombre = db.Column(db.String(100), nullable=False)
    pais = db.Column(db.String(100))
    fecha_fundacion = db.Column(db.Date)
    sitio_web = db.Column(db.String(200))
    vuelos = db.relationship('Vuelo', backref='aerolinea_info', lazy=True)

class Vuelo(db.Model):
    __tablename__ = 'vuelos'
    id = db.Column(db.Integer, primary_key=True)
    numero_vuelo = db.Column(db.String(20), unique=True, nullable=False)
    aerolinea_id = db.Column(db.Integer, db.ForeignKey('aerolineas.id'))
    origen = db.Column(db.String(100), nullable=False)
    destino = db.Column(db.String(100), nullable=False)
    fecha_hora_salida = db.Column(db.DateTime, nullable=False)
    fecha_hora_llegada = db.Column(db.DateTime, nullable=False)
    estado = db.Column(db.String(20), default='Programado')
    capacidad = db.Column(db.Integer, default=180)
    asientos_disponibles = db.Column(db.Integer, default=180)
    reservas = db.relationship('Reserva', backref='vuelo_info', lazy=True)

class Pasajero(db.Model):
    __tablename__ = 'pasajeros'
    id = db.Column(db.Integer, primary_key=True)
    pasaporte = db.Column(db.String(20), unique=True, nullable=False)
    nombres = db.Column(db.String(100), nullable=False)
    apellidos = db.Column(db.String(100), nullable=False)
    fecha_nacimiento = db.Column(db.Date)
    nacionalidad = db.Column(db.String(100))
    email = db.Column(db.String(100))
    telefono = db.Column(db.String(20))
    reservas = db.relationship('Reserva', backref='pasajero_info', lazy=True)

class Reserva(db.Model):
    __tablename__ = 'reservas'
    id = db.Column(db.Integer, primary_key=True)
    codigo_reserva = db.Column(db.String(10), unique=True, nullable=False)
    pasajero_id = db.Column(db.Integer, db.ForeignKey('pasajeros.id'))
    vuelo_id = db.Column(db.Integer, db.ForeignKey('vuelos.id'))
    clase = db.Column(db.String(20), default='Económica')
    asiento = db.Column(db.String(5))
    estado = db.Column(db.String(20), default='Confirmada')
    fecha_reserva = db.Column(db.DateTime, default=datetime.utcnow)
    precio = db.Column(db.Float, default=0.0)

class LogSistema(db.Model):
    __tablename__ = 'logs_sistema'
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'))
    accion = db.Column(db.String(100), nullable=False)
    tabla_afectada = db.Column(db.String(50))
    registro_id = db.Column(db.Integer)
    detalles = db.Column(db.Text)
    ip_address = db.Column(db.String(45))
    fecha_hora = db.Column(db.DateTime, default=datetime.utcnow)
    usuario = db.relationship('Usuario', backref='logs')

# ---------- FUNCIONES AUXILIARES ----------
@login_manager.user_loader
def load_user(user_id):
    return Usuario.query.get(int(user_id))

def registrar_log(accion, tabla=None, registro_id=None, detalles=""):
    try:
        log = LogSistema(
            usuario_id=current_user.id if current_user.is_authenticated else None,
            accion=accion,
            tabla_afectada=tabla,
            registro_id=registro_id,
            detalles=detalles,
            ip_address=request.remote_addr if request else None
        )
        db.session.add(log)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error registrando log: {e}")

def generar_codigo_reserva():
    while True:
        codigo = 'RES' + ''.join(random.choices('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', k=7))
        if not Reserva.query.filter_by(codigo_reserva=codigo).first():
            return codigo

# ---------- RUTAS PRINCIPALES ----------
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        
        usuario = Usuario.query.filter_by(username=username).first()
        
        if usuario and check_password_hash(usuario.password_hash, password):
            login_user(usuario)
            registrar_log('LOGIN', detalles=f'Inicio de sesión exitoso')
            flash(f'¡Bienvenido {usuario.nombre_completo}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Usuario o contraseña incorrectos', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    registrar_log('LOGOUT', detalles=f'Cierre de sesión')
    logout_user()
    flash('Sesión cerrada exitosamente', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    total_vuelos = Vuelo.query.count()
    total_pasajeros = Pasajero.query.count()
    total_reservas = Reserva.query.count()
    total_aerolineas = Aerolinea.query.count()
    
    return render_template('dashboard.html',
                         usuario=current_user,
                         total_vuelos=total_vuelos,
                         total_pasajeros=total_pasajeros,
                         total_reservas=total_reservas,
                         total_aerolineas=total_aerolineas)

# ---------- AEROLÍNEAS ----------
@app.route('/aerolineas')
@login_required
def listar_aerolineas():
    aerolineas = Aerolinea.query.all()
    registrar_log('CONSULTA', 'aerolineas', detalles='Consultó lista de aerolíneas')
    return render_template('aerolineas.html', aerolineas=aerolineas)

@app.route('/aerolineas/agregar', methods=['GET', 'POST'])
@login_required
def agregar_aerolinea():
    if current_user.rol not in ['admin', 'responsable']:
        flash('No tienes permiso para realizar esta acción', 'danger')
        return redirect(url_for('listar_aerolineas'))
    
    if request.method == 'POST':
        try:
            aerolinea = Aerolinea(
                codigo=request.form['codigo'].upper(),
                nombre=request.form['nombre'],
                pais=request.form.get('pais', ''),
                sitio_web=request.form.get('sitio_web', '')
            )
            
            if request.form.get('fecha_fundacion'):
                aerolinea.fecha_fundacion = datetime.strptime(
                    request.form['fecha_fundacion'], '%Y-%m-%d'
                ).date()
            
            db.session.add(aerolinea)
            db.session.commit()
            
            registrar_log('ALTA', 'aerolineas', aerolinea.id, f'Aerolínea {aerolinea.codigo} creada')
            flash('Aerolínea agregada exitosamente', 'success')
            return redirect(url_for('listar_aerolineas'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error al agregar aerolínea: {str(e)}', 'danger')
    
    return render_template('aerolinea_form.html', accion='Agregar')

@app.route('/aerolineas/editar/<int:id>', methods=['GET', 'POST'])
@login_required
def editar_aerolinea(id):
    if current_user.rol not in ['admin', 'responsable']:
        flash('No tienes permiso para realizar esta acción', 'danger')
        return redirect(url_for('listar_aerolineas'))
    
    aerolinea = Aerolinea.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            aerolinea.codigo = request.form['codigo'].upper()
            aerolinea.nombre = request.form['nombre']
            aerolinea.pais = request.form.get('pais', '')
            aerolinea.sitio_web = request.form.get('sitio_web', '')
            
            if request.form.get('fecha_fundacion'):
                aerolinea.fecha_fundacion = datetime.strptime(
                    request.form['fecha_fundacion'], '%Y-%m-%d'
                ).date()
            
            db.session.commit()
            
            registrar_log('ACTUALIZACIÓN', 'aerolineas', aerolinea.id, f'Aerolínea {aerolinea.codigo} actualizada')
            flash('Aerolínea actualizada exitosamente', 'success')
            return redirect(url_for('listar_aerolineas'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error al actualizar aerolínea: {str(e)}', 'danger')
    
    return render_template('aerolinea_form.html', aerolinea=aerolinea, accion='Editar')

@app.route('/aerolineas/eliminar/<int:id>')
@login_required
def eliminar_aerolinea(id):
    if current_user.rol != 'admin':
        flash('Solo el administrador puede eliminar aerolíneas', 'danger')
        return redirect(url_for('listar_aerolineas'))
    
    aerolinea = Aerolinea.query.get_or_404(id)
    
    try:
        if aerolinea.vuelos:
            flash('No se puede eliminar la aerolínea porque tiene vuelos asociados', 'danger')
            return redirect(url_for('listar_aerolineas'))
        
        db.session.delete(aerolinea)
        db.session.commit()
        
        registrar_log('BAJA', 'aerolineas', id, f'Aerolínea {aerolinea.codigo} eliminada')
        flash('Aerolínea eliminada exitosamente', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error al eliminar aerolínea: {str(e)}', 'danger')
    
    return redirect(url_for('listar_aerolineas'))

@app.route('/aerolineas/detalle/<int:id>')
@login_required
def detalle_aerolinea(id):
    aerolinea = Aerolinea.query.get_or_404(id)
    vuelos = Vuelo.query.filter_by(aerolinea_id=id).all()
    
    registrar_log('CONSULTA_DETALLE', 'aerolineas', id, f'Consultó detalles de la aerolínea {aerolinea.codigo}')
    return render_template('detalle_aerolinea.html', aerolinea=aerolinea, vuelos=vuelos)

# ---------- VUELOS ----------
@app.route('/vuelos')
@login_required
def listar_vuelos():
    vuelos = Vuelo.query.all()
    registrar_log('CONSULTA', 'vuelos', detalles='Consultó lista de vuelos')
    return render_template('vuelos.html', vuelos=vuelos)

@app.route('/vuelos/agregar', methods=['GET', 'POST'])
@login_required
def agregar_vuelo():
    if current_user.rol not in ['admin', 'responsable']:
        flash('No tienes permiso para realizar esta acción', 'danger')
        return redirect(url_for('listar_vuelos'))
    
    aerolineas = Aerolinea.query.all()
    
    if request.method == 'POST':
        try:
            vuelo = Vuelo(
                numero_vuelo=request.form['numero_vuelo'].upper(),
                aerolinea_id=int(request.form['aerolinea_id']),
                origen=request.form['origen'],
                destino=request.form['destino'],
                fecha_hora_salida=datetime.strptime(
                    request.form['fecha_hora_salida'], '%Y-%m-%dT%H:%M'
                ),
                fecha_hora_llegada=datetime.strptime(
                    request.form['fecha_hora_llegada'], '%Y-%m-%dT%H:%M'
                ),
                capacidad=int(request.form['capacidad']),
                asientos_disponibles=int(request.form['capacidad']),
                estado=request.form.get('estado', 'Programado')
            )
            
            db.session.add(vuelo)
            db.session.commit()
            
            registrar_log('ALTA', 'vuelos', vuelo.id, f'Vuelo {vuelo.numero_vuelo} creado')
            flash('Vuelo agregado exitosamente', 'success')
            return redirect(url_for('listar_vuelos'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error al agregar vuelo: {str(e)}', 'danger')
    
    return render_template('vuelo_form.html', aerolineas=aerolineas, accion='Agregar')

@app.route('/vuelos/editar/<int:id>', methods=['GET', 'POST'])
@login_required
def editar_vuelo(id):
    if current_user.rol not in ['admin', 'responsable']:
        flash('No tienes permiso para realizar esta acción', 'danger')
        return redirect(url_for('listar_vuelos'))
    
    vuelo = Vuelo.query.get_or_404(id)
    aerolineas = Aerolinea.query.all()
    
    if request.method == 'POST':
        try:
            vuelo.numero_vuelo = request.form['numero_vuelo'].upper()
            vuelo.aerolinea_id = int(request.form['aerolinea_id'])
            vuelo.origen = request.form['origen']
            vuelo.destino = request.form['destino']
            vuelo.fecha_hora_salida = datetime.strptime(
                request.form['fecha_hora_salida'], '%Y-%m-%dT%H:%M'
            )
            vuelo.fecha_hora_llegada = datetime.strptime(
                request.form['fecha_hora_llegada'], '%Y-%m-%dT%H:%M'
            )
            vuelo.capacidad = int(request.form['capacidad'])
            vuelo.estado = request.form.get('estado', 'Programado')
            
            db.session.commit()
            
            registrar_log('ACTUALIZACIÓN', 'vuelos', vuelo.id, f'Vuelo {vuelo.numero_vuelo} actualizado')
            flash('Vuelo actualizado exitosamente', 'success')
            return redirect(url_for('listar_vuelos'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error al actualizar vuelo: {str(e)}', 'danger')
    
    return render_template('vuelo_form.html', vuelo=vuelo, aerolineas=aerolineas, accion='Editar')

@app.route('/vuelos/eliminar/<int:id>')
@login_required
def eliminar_vuelo(id):
    if current_user.rol != 'admin':
        flash('Solo el administrador puede eliminar vuelos', 'danger')
        return redirect(url_for('listar_vuelos'))
    
    vuelo = Vuelo.query.get_or_404(id)
    
    try:
        if vuelo.reservas:
            flash('No se puede eliminar el vuelo porque tiene reservas asociadas', 'danger')
            return redirect(url_for('listar_vuelos'))
        
        db.session.delete(vuelo)
        db.session.commit()
        
        registrar_log('BAJA', 'vuelos', id, f'Vuelo {vuelo.numero_vuelo} eliminado')
        flash('Vuelo eliminado exitosamente', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error al eliminar vuelo: {str(e)}', 'danger')
    
    return redirect(url_for('listar_vuelos'))

@app.route('/vuelos/detalle/<int:id>')
@login_required
def detalle_vuelo(id):
    vuelo = Vuelo.query.get_or_404(id)
    reservas = Reserva.query.filter_by(vuelo_id=id).all()
    
    registrar_log('CONSULTA_DETALLE', 'vuelos', id, f'Consultó detalles del vuelo {vuelo.numero_vuelo}')
    return render_template('detalle_vuelo.html', vuelo=vuelo, reservas=reservas)

# ---------- PASAJEROS ----------
@app.route('/pasajeros')
@login_required
def listar_pasajeros():
    pasajeros = Pasajero.query.all()
    registrar_log('CONSULTA', 'pasajeros', detalles='Consultó lista de pasajeros')
    return render_template('pasajeros.html', pasajeros=pasajeros)

@app.route('/pasajeros/agregar', methods=['GET', 'POST'])
@login_required
def agregar_pasajero():
    if current_user.rol not in ['admin', 'responsable']:
        flash('No tienes permiso para realizar esta acción', 'danger')
        return redirect(url_for('listar_pasajeros'))
    
    if request.method == 'POST':
        try:
            pasajero = Pasajero(
                pasaporte=request.form['pasaporte'],
                nombres=request.form['nombres'],
                apellidos=request.form['apellidos'],
                nacionalidad=request.form.get('nacionalidad', ''),
                email=request.form.get('email', ''),
                telefono=request.form.get('telefono', '')
            )
            
            if request.form.get('fecha_nacimiento'):
                pasajero.fecha_nacimiento = datetime.strptime(
                    request.form['fecha_nacimiento'], '%Y-%m-%d'
                ).date()
            
            db.session.add(pasajero)
            db.session.commit()
            
            registrar_log('ALTA', 'pasajeros', pasajero.id, f'Pasajero {pasajero.nombres} {pasajero.apellidos} creado')
            flash('Pasajero agregado exitosamente', 'success')
            return redirect(url_for('listar_pasajeros'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error al agregar pasajero: {str(e)}', 'danger')
    
    return render_template('pasajero_form.html', accion='Agregar')

@app.route('/pasajeros/editar/<int:id>', methods=['GET', 'POST'])
@login_required
def editar_pasajero(id):
    if current_user.rol not in ['admin', 'responsable']:
        flash('No tienes permiso para realizar esta acción', 'danger')
        return redirect(url_for('listar_pasajeros'))
    
    pasajero = Pasajero.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            pasajero.pasaporte = request.form['pasaporte']
            pasajero.nombres = request.form['nombres']
            pasajero.apellidos = request.form['apellidos']
            pasajero.nacionalidad = request.form.get('nacionalidad', '')
            pasajero.email = request.form.get('email', '')
            pasajero.telefono = request.form.get('telefono', '')
            
            if request.form.get('fecha_nacimiento'):
                pasajero.fecha_nacimiento = datetime.strptime(
                    request.form['fecha_nacimiento'], '%Y-%m-%d'
                ).date()
            
            db.session.commit()
            
            registrar_log('ACTUALIZACIÓN', 'pasajeros', pasajero.id, f'Pasajero {pasajero.nombres} {pasajero.apellidos} actualizado')
            flash('Pasajero actualizado exitosamente', 'success')
            return redirect(url_for('listar_pasajeros'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error al actualizar pasajero: {str(e)}', 'danger')
    
    return render_template('pasajero_form.html', pasajero=pasajero, accion='Editar')

@app.route('/pasajeros/eliminar/<int:id>')
@login_required
def eliminar_pasajero(id):
    if current_user.rol != 'admin':
        flash('Solo el administrador puede eliminar pasajeros', 'danger')
        return redirect(url_for('listar_pasajeros'))
    
    pasajero = Pasajero.query.get_or_404(id)
    
    try:
        if pasajero.reservas:
            flash('No se puede eliminar el pasajero porque tiene reservas asociadas', 'danger')
            return redirect(url_for('listar_pasajeros'))
        
        db.session.delete(pasajero)
        db.session.commit()
        
        registrar_log('BAJA', 'pasajeros', id, f'Pasajero {pasajero.nombres} {pasajero.apellidos} eliminado')
        flash('Pasajero eliminado exitosamente', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error al eliminar pasajero: {str(e)}', 'danger')
    
    return redirect(url_for('listar_pasajeros'))

@app.route('/pasajeros/detalle/<int:id>')
@login_required
def detalle_pasajero(id):
    pasajero = Pasajero.query.get_or_404(id)
    reservas = Reserva.query.filter_by(pasajero_id=id).all()
    
    registrar_log('CONSULTA_DETALLE', 'pasajeros', id, f'Consultó detalles del pasajero {pasajero.nombres}')
    return render_template('detalle_pasajero.html', pasajero=pasajero, reservas=reservas)

# ---------- RESERVAS ----------
@app.route('/reservas')
@login_required
def listar_reservas():
    reservas = Reserva.query.all()
    registrar_log('CONSULTA', 'reservas', detalles='Consultó lista de reservas')
    return render_template('reservas.html', reservas=reservas)

@app.route('/reservas/agregar', methods=['GET', 'POST'])
@login_required
def agregar_reserva():
    if current_user.rol not in ['admin', 'responsable']:
        flash('No tienes permiso para realizar esta acción', 'danger')
        return redirect(url_for('listar_reservas'))
    
    pasajeros = Pasajero.query.all()
    vuelos = Vuelo.query.filter(Vuelo.asientos_disponibles > 0).all()
    
    if request.method == 'POST':
        try:
            vuelo_id = int(request.form['vuelo_id'])
            vuelo = Vuelo.query.get(vuelo_id)
            
            if vuelo.asientos_disponibles <= 0:
                flash('No hay asientos disponibles en este vuelo', 'danger')
                return redirect(url_for('agregar_reserva'))
            
            reserva = Reserva(
                codigo_reserva=generar_codigo_reserva(),
                pasajero_id=int(request.form['pasajero_id']),
                vuelo_id=vuelo_id,
                clase=request.form['clase'],
                asiento=request.form.get('asiento', ''),
                estado=request.form.get('estado', 'Confirmada'),
                precio=float(request.form.get('precio', 0))
            )
            
            vuelo.asientos_disponibles -= 1
            
            db.session.add(reserva)
            db.session.commit()
            
            registrar_log('ALTA', 'reservas', reserva.id, f'Reserva {reserva.codigo_reserva} creada')
            flash('Reserva agregada exitosamente', 'success')
            return redirect(url_for('listar_reservas'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error al agregar reserva: {str(e)}', 'danger')
    
    return render_template('reserva_form.html', pasajeros=pasajeros, vuelos=vuelos, accion='Agregar')

@app.route('/reservas/editar/<int:id>', methods=['GET', 'POST'])
@login_required
def editar_reserva(id):
    if current_user.rol not in ['admin', 'responsable']:
        flash('No tienes permiso para realizar esta acción', 'danger')
        return redirect(url_for('listar_reservas'))
    
    reserva = Reserva.query.get_or_404(id)
    pasajeros = Pasajero.query.all()
    vuelos = Vuelo.query.all()
    
    if request.method == 'POST':
        try:
            vuelo_anterior_id = reserva.vuelo_id
            vuelo_nuevo_id = int(request.form['vuelo_id'])
            
            if vuelo_anterior_id != vuelo_nuevo_id:
                vuelo_anterior = Vuelo.query.get(vuelo_anterior_id)
                if vuelo_anterior:
                    vuelo_anterior.asientos_disponibles += 1
                
                vuelo_nuevo = Vuelo.query.get(vuelo_nuevo_id)
                if vuelo_nuevo.asientos_disponibles <= 0:
                    flash('No hay asientos disponibles en este vuelo', 'danger')
                    return redirect(url_for('editar_reserva', id=id))
                
                vuelo_nuevo.asientos_disponibles -= 1
            
            reserva.pasajero_id = int(request.form['pasajero_id'])
            reserva.vuelo_id = vuelo_nuevo_id
            reserva.clase = request.form['clase']
            reserva.asiento = request.form.get('asiento', '')
            reserva.estado = request.form.get('estado', 'Confirmada')
            reserva.precio = float(request.form.get('precio', 0))
            
            db.session.commit()
            
            registrar_log('ACTUALIZACIÓN', 'reservas', reserva.id, f'Reserva {reserva.codigo_reserva} actualizada')
            flash('Reserva actualizada exitosamente', 'success')
            return redirect(url_for('listar_reservas'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error al actualizar reserva: {str(e)}', 'danger')
    
    return render_template('reserva_form.html', reserva=reserva, pasajeros=pasajeros, vuelos=vuelos, accion='Editar')

@app.route('/reservas/eliminar/<int:id>')
@login_required
def eliminar_reserva(id):
    if current_user.rol != 'admin':
        flash('Solo el administrador puede eliminar reservas', 'danger')
        return redirect(url_for('listar_reservas'))
    
    reserva = Reserva.query.get_or_404(id)
    
    try:
        vuelo = Vuelo.query.get(reserva.vuelo_id)
        if vuelo:
            vuelo.asientos_disponibles += 1
        
        db.session.delete(reserva)
        db.session.commit()
        
        registrar_log('BAJA', 'reservas', id, f'Reserva {reserva.codigo_reserva} eliminada')
        flash('Reserva eliminada exitosamente', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error al eliminar reserva: {str(e)}', 'danger')
    
    return redirect(url_for('listar_reservas'))

@app.route('/reservas/detalle/<int:id>')
@login_required
def detalle_reserva(id):
    reserva = Reserva.query.get_or_404(id)
    
    registrar_log('CONSULTA_DETALLE', 'reservas', id, f'Consultó detalles de la reserva {reserva.codigo_reserva}')
    return render_template('detalle_reserva.html', reserva=reserva)

# ---------- CONSULTAS ESPECIALES ----------
@app.route('/consultas/vuelos-pasajero')
@login_required
def vuelos_pasajero():
    if current_user.rol == 'consulta':
        flash('No tienes permiso para acceder a esta consulta', 'danger')
        return redirect(url_for('dashboard'))
    
    resultados = db.session.query(
        Pasajero.id,
        Pasajero.nombres,
        Pasajero.apellidos,
        Pasajero.pasaporte,
        Reserva.codigo_reserva,
        Vuelo.numero_vuelo,
        Vuelo.origen,
        Vuelo.destino,
        Vuelo.fecha_hora_salida,
        Reserva.clase,
        Reserva.asiento
    ).join(Reserva, Pasajero.id == Reserva.pasajero_id)\
     .join(Vuelo, Reserva.vuelo_id == Vuelo.id)\
     .order_by(Pasajero.apellidos, Vuelo.fecha_hora_salida)\
     .all()
    
    registrar_log('CONSULTA_ESPECIAL', detalles='Consultó vuelos por pasajero')
    return render_template('vuelos_pasajero.html', resultados=resultados)

@app.route('/consultas/disponibilidad')
@login_required
def disponibilidad_vuelos():
    vuelos = Vuelo.query.filter(
        Vuelo.fecha_hora_salida > datetime.utcnow(),
        Vuelo.asientos_disponibles > 0
    ).order_by(Vuelo.fecha_hora_salida).all()
    
    registrar_log('CONSULTA_ESPECIAL', detalles='Consultó disponibilidad de vuelos')
    return render_template('disponibilidad.html', vuelos=vuelos)

@app.route('/consultas/buscar')
@login_required
def buscar():
    query = request.args.get('q', '').strip()
    resultados = {}
    
    if query:
        resultados['pasajeros'] = Pasajero.query.filter(
            (Pasajero.nombres.ilike(f'%{query}%')) |
            (Pasajero.apellidos.ilike(f'%{query}%')) |
            (Pasajero.pasaporte.ilike(f'%{query}%'))
        ).limit(10).all()
        
        resultados['vuelos'] = Vuelo.query.filter(
            (Vuelo.numero_vuelo.ilike(f'%{query}%')) |
            (Vuelo.origen.ilike(f'%{query}%')) |
            (Vuelo.destino.ilike(f'%{query}%'))
        ).limit(10).all()
        
        resultados['reservas'] = Reserva.query.filter(
            Reserva.codigo_reserva.ilike(f'%{query}%')
        ).limit(10).all()
        
        resultados['aerolineas'] = Aerolinea.query.filter(
            (Aerolinea.nombre.ilike(f'%{query}%')) |
            (Aerolinea.codigo.ilike(f'%{query}%'))
        ).limit(10).all()
        
        registrar_log('BUSQUEDA', detalles=f'Buscó: {query}')
    
    return render_template('buscar.html', query=query, resultados=resultados)

# ---------- LOGS ----------
@app.route('/logs')
@login_required
def ver_logs():
    if current_user.rol != 'admin':
        flash('Solo el administrador puede ver los logs', 'danger')
        return redirect(url_for('dashboard'))
    
    logs = LogSistema.query.order_by(LogSistema.fecha_hora.desc()).limit(100).all()
    return render_template('logs.html', logs=logs)

# ---------- FUNCIÓN DE INICIALIZACIÓN DE BASE DE DATOS ----------
def inicializar_base_datos():
    """Crear tablas y datos iniciales si no existen"""
    with app.app_context():
        try:
            print("🔧 Creando tablas en la base de datos...")
            db.create_all()
            print("✅ Tablas creadas correctamente")
            
            # Crear usuario administrador por defecto si no existe
            if not Usuario.query.filter_by(username='admin').first():
                admin = Usuario(
                    username='admin',
                    password_hash=generate_password_hash('Admin123'),
                    nombre_completo='Administrador del Sistema',
                    rol='admin'
                )
                db.session.add(admin)
                print("✅ Usuario administrador creado")
            
            # Verificar si ya hay datos para no duplicar
            if Aerolinea.query.count() == 0:
                # Crear datos de ejemplo
                print("📊 Creando datos de ejemplo...")
                
                # Aerolíneas
                aerolineas = [
                    ('AA', 'American Airlines', 'Estados Unidos', '1930-05-15', 'https://www.aa.com'),
                    ('UA', 'United Airlines', 'Estados Unidos', '1926-03-28', 'https://www.united.com'),
                    ('DL', 'Delta Air Lines', 'Estados Unidos', '1925-03-02', 'https://www.delta.com'),
                    ('AM', 'Aeroméxico', 'México', '1934-09-14', 'https://www.aeromexico.com'),
                    ('IB', 'Iberia', 'España', '1927-06-28', 'https://www.iberia.com'),
                ]
                
                for codigo, nombre, pais, fecha, web in aerolineas:
                    aerolinea = Aerolinea(
                        codigo=codigo,
                        nombre=nombre,
                        pais=pais,
                        fecha_fundacion=datetime.strptime(fecha, '%Y-%m-%d').date(),
                        sitio_web=web
                    )
                    db.session.add(aerolinea)
                
                # Usuarios adicionales
                usuarios = [
                    ('responsable1', 'password123', 'María González', 'responsable'),
                    ('consulta1', 'password123', 'Ana López', 'consulta')
                ]
                
                for username, password, nombre, rol in usuarios:
                    usuario = Usuario(
                        username=username,
                        password_hash=generate_password_hash(password),
                        nombre_completo=nombre,
                        rol=rol
                    )
                    db.session.add(usuario)
                
                db.session.commit()
                print("✅ Datos de ejemplo creados exitosamente!")
            
            print("\n" + "="*50)
            print("✅ SISTEMA LISTO PARA PRODUCCIÓN!")
            print("="*50)
            
            return True
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"❌ Error inicializando base de datos: {e}")
            print(f"❌ Error: {e}")
            return False

# ---------- EJECUTAR INICIALIZACIÓN ----------
# Esto se ejecutará cuando la aplicación se inicie en Render
inicializar_base_datos()

# ---------- PARA EJECUCIÓN LOCAL ----------
if __name__ == '__main__':
    print("="*50)
    print("🚀 SISTEMA DE GESTIÓN DE AEROPUERTO")
    print("   Versión para producción en Render")
    print("="*50)
    print("\n🔑 CREDENCIALES DE ACCESO:")
    print("   • admin / password123       (Administrador)")
    print("   • responsable1 / password123 (Responsable)")
    print("   • consulta1 / password123   (Consulta)")
    print("\n🌐 Abre tu navegador en: http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)