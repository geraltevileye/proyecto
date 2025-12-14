# datos_ejemplo.py - Insertar datos de ejemplo completos
from app import app, db, Usuario, Aerolinea, Vuelo, Pasajero, Reserva, LogSistema
from werkzeug.security import generate_password_hash
from datetime import datetime, timedelta
import random

def crear_datos_ejemplo():
    with app.app_context():
        print("=== CREANDO DATOS DE EJEMPLO ===")
        
        # 1. Crear usuarios si no existen
        if Usuario.query.count() == 0:
            usuarios = [
                ('admin', 'password123', 'Administrador Principal', 'admin'),
                ('responsable1', 'password123', 'María González', 'responsable'),
                ('responsable2', 'password123', 'Carlos Rodríguez', 'responsable'),
                ('consulta1', 'password123', 'Ana López', 'consulta'),
                ('consulta2', 'password123', 'Pedro Martínez', 'consulta')
            ]
            
            for username, password, nombre, rol in usuarios:
                usuario = Usuario(
                    username=username,
                    password_hash=generate_password_hash(password),
                    nombre_completo=nombre,
                    rol=rol
                )
                db.session.add(usuario)
                print(f"✓ Usuario {username} creado")
        
        # 2. Crear aerolíneas si no existen
        if Aerolinea.query.count() == 0:
            aerolineas = [
                ('AA', 'American Airlines', 'Estados Unidos', '1930-05-15', 'https://www.aa.com'),
                ('UA', 'United Airlines', 'Estados Unidos', '1926-03-28', 'https://www.united.com'),
                ('DL', 'Delta Air Lines', 'Estados Unidos', '1925-03-02', 'https://www.delta.com'),
                ('AM', 'Aeroméxico', 'México', '1934-09-14', 'https://www.aeromexico.com'),
                ('IB', 'Iberia', 'España', '1927-06-28', 'https://www.iberia.com'),
                ('LA', 'LATAM Airlines', 'Chile', '1929-03-05', 'https://www.latam.com'),
                ('AF', 'Air France', 'Francia', '1933-10-07', 'https://www.airfrance.com'),
                ('BA', 'British Airways', 'Reino Unido', '1974-03-31', 'https://www.britishairways.com'),
                ('JL', 'Japan Airlines', 'Japón', '1951-08-01', 'https://www.jal.com'),
                ('EK', 'Emirates', 'Emiratos Árabes', '1985-03-25', 'https://www.emirates.com')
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
                print(f"✓ Aerolínea {codigo} creada")
        
        # 3. Crear vuelos de ejemplo
        if Vuelo.query.count() == 0:
            ciudades_origen = ['Miami', 'Nueva York', 'Los Angeles', 'México DF', 'Madrid', 'París', 'Londres', 'Tokio', 'Dubai', 'Santiago']
            ciudades_destino = ['Chicago', 'Atlanta', 'Dallas', 'Bogotá', 'Barcelona', 'Roma', 'Berlín', 'Seúl', 'Singapur', 'Buenos Aires']
            
            for i in range(1, 21):  # 20 vuelos de ejemplo
                fecha_base = datetime.now() + timedelta(days=random.randint(1, 30))
                fecha_salida = fecha_base.replace(hour=random.randint(6, 22), minute=random.choice([0, 15, 30, 45]))
                fecha_llegada = fecha_salida + timedelta(hours=random.randint(2, 12))
                
                vuelo = Vuelo(
                    numero_vuelo=f'AA{100+i}',
                    aerolinea_id=random.randint(1, 10),
                    origen=random.choice(ciudades_origen),
                    destino=random.choice(ciudades_destino),
                    fecha_hora_salida=fecha_salida,
                    fecha_hora_llegada=fecha_llegada,
                    capacidad=random.choice([150, 180, 200, 250, 300]),
                    asientos_disponibles=random.randint(10, 100),
                    estado=random.choice(['Programado', 'Programado', 'Programado', 'En Vuelo', 'Aterrizado'])
                )
                db.session.add(vuelo)
                if i <= 10:
                    print(f"✓ Vuelo AA{100+i} creado")
        
        # 4. Crear pasajeros de ejemplo
        if Pasajero.query.count() == 0:
            nombres = ['Juan', 'María', 'Carlos', 'Ana', 'Luis', 'Laura', 'Pedro', 'Sofía', 'Miguel', 'Elena',
                      'José', 'Carmen', 'Francisco', 'Isabel', 'Javier', 'Patricia', 'Antonio', 'Rosa', 'David', 'Marta']
            apellidos = ['García', 'Rodríguez', 'González', 'Fernández', 'López', 'Martínez', 'Sánchez', 'Pérez', 'Gómez', 'Martín',
                        'Jiménez', 'Ruiz', 'Hernández', 'Díaz', 'Moreno', 'Álvarez', 'Romero', 'Alonso', 'Navarro', 'Torres']
            nacionalidades = ['México', 'España', 'Estados Unidos', 'Colombia', 'Argentina', 'Chile', 'Perú', 'Venezuela', 'Brasil', 'Francia']
            
            for i in range(1, 31):  # 30 pasajeros
                pasajero = Pasajero(
                    pasaporte=f'P{str(i).zfill(8)}',
                    nombres=random.choice(nombres),
                    apellidos=random.choice(apellidos) + ' ' + random.choice(apellidos),
                    fecha_nacimiento=datetime(1980 + random.randint(0, 30), random.randint(1, 12), random.randint(1, 28)).date(),
                    nacionalidad=random.choice(nacionalidades),
                    email=f'pasajero{i}@email.com',
                    telefono=f'+1-555-{str(random.randint(100, 999))}-{str(random.randint(1000, 9999))}'
                )
                db.session.add(pasajero)
                if i <= 10:
                    print(f"✓ Pasajero {i} creado")
        
        # 5. Crear reservas de ejemplo
        if Reserva.query.count() == 0:
            clases = ['Económica', 'Económica', 'Económica', 'Ejecutiva', 'Primera']
            asientos = ['12A', '15B', '22C', '1A', '2B', '3C', '10D', '18F', '25E', '30G']
            
            for i in range(1, 51):  # 50 reservas
                # Crear código de reserva único
                codigo = f'RES{str(i).zfill(3)}{random.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ")}'
                
                reserva = Reserva(
                    codigo_reserva=codigo,
                    pasajero_id=random.randint(1, 30),
                    vuelo_id=random.randint(1, 20),
                    clase=random.choice(clases),
                    asiento=random.choice(asientos) if random.random() > 0.3 else None,
                    estado=random.choice(['Confirmada', 'Confirmada', 'Confirmada', 'En Espera', 'Cancelada']),
                    fecha_reserva=datetime.now() - timedelta(days=random.randint(1, 60)),
                    precio=random.choice([299.99, 349.99, 499.99, 799.99, 1299.99])
                )
                db.session.add(reserva)
                if i <= 10:
                    print(f"✓ Reserva {codigo} creada")
        
        try:
            db.session.commit()
            print("\n✅ DATOS DE EJEMPLO CREADOS EXITOSAMENTE!")
            print(f"📊 Totales creados:")
            print(f"   👤 {Usuario.query.count()} usuarios")
            print(f"   ✈️ {Aerolinea.query.count()} aerolíneas")
            print(f"   🛫 {Vuelo.query.count()} vuelos")
            print(f"   👥 {Pasajero.query.count()} pasajeros")
            print(f"   🎫 {Reserva.query.count()} reservas")
            print("\n🌐 Accede en: http://localhost:5000")
            print("🔑 Usa: admin / password123")
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error: {e}")

if __name__ == '__main__':
    crear_datos_ejemplo()
