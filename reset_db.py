# reset_db.py - RESETEAR BASE DE DATOS COMPLETA
from app import app, db

with app.app_context():
    print("=== RESETEANDO BASE DE DATOS COMPLETA ===")
    
    # Eliminar todas las tablas
    print("1. Eliminando todas las tablas...")
    db.drop_all()
    
    # Crear todas las tablas de nuevo
    print("2. Creando tablas con estructura nueva...")
    db.create_all()
    
    print("3. Base de datos reseteada exitosamente!")
    print("\nAhora ejecuta: python app.py")
