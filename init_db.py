# init_db.py - Inicializar base de datos limpia
from app import app, db
from werkzeug.security import generate_password_hash
from datetime import datetime

with app.app_context():
    print("=== INICIALIZANDO SISTEMA DE AEROPUERTO ===")
    
    # Eliminar tablas existentes
    print("Eliminando tablas existentes...")
    db.drop_all()
    
    # Crear nuevas tablas
    print("Creando tablas...")
    db.create_all()
    
    # Crear usuarios
    usuarios = [
        ('admin', 'password123', 'Administrador Principal', 'admin'),
        ('responsable1', 'password123', 'Responsable de Vuelos', 'responsable'),
        ('consulta1', 'password123', 'Usuario Consulta', 'consulta')
    ]
    
    for username, password, nombre, rol in usuarios:
        from app import Usuario
        usuario = Usuario(
            username=username,
            password_hash=generate_password_hash(password),
            nombre_completo=nombre,
            rol=rol
        )
        db.session.add(usuario)
        print(f"✓ Usuario {username} creado")
    
    # Crear aerolíneas
    aerolineas = [
        ('AA', 'American Airlines', 'Estados Unidos'),
        ('UA', 'United Airlines', 'Estados Unidos'),
        ('DL', 'Delta Air Lines', 'Estados Unidos'),
        ('AM', 'Aeroméxico', 'México'),
        ('IB', 'Iberia', 'España')
    ]
    
    for codigo, nombre, pais in aerolineas:
        from app import Aerolinea
        aerolinea = Aerolinea(
            codigo=codigo,
            nombre=nombre,
            pais=pais
        )
        db.session.add(aerolinea)
        print(f"✓ Aerolínea {codigo} creada")
    
    db.session.commit()
    
    print("")
    print("=== SISTEMA INICIALIZADO ===")
    print("URL: http://localhost:5000")
    print("")
    print("USUARIOS DE PRUEBA:")
    print("1. admin / password123 (Administrador)")
    print("2. responsable1 / password123 (Responsable)")
    print("3. consulta1 / password123 (Consulta)")
    print("")
    print("Ejecuta: python app.py para iniciar el servidor")
