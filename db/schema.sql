-- Crear tablas básicas
CREATE TABLE usuarios (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    nombre_completo VARCHAR(100),
    rol VARCHAR(20) NOT NULL CHECK (rol IN ('admin', 'responsable', 'consulta'))
);

CREATE TABLE aerolineas (
    id SERIAL PRIMARY KEY,
    codigo VARCHAR(10) UNIQUE NOT NULL,
    nombre VARCHAR(100) NOT NULL
);

CREATE TABLE vuelos (
    id SERIAL PRIMARY KEY,
    numero_vuelo VARCHAR(20) UNIQUE NOT NULL,
    aerolinea_id INTEGER REFERENCES aerolineas(id),
    origen VARCHAR(100) NOT NULL,
    destino VARCHAR(100) NOT NULL,
    fecha_hora TIMESTAMP NOT NULL
);

CREATE TABLE pasajeros (
    id SERIAL PRIMARY KEY,
    pasaporte VARCHAR(20) UNIQUE NOT NULL,
    nombre VARCHAR(100) NOT NULL,
    apellido VARCHAR(100) NOT NULL
);

CREATE TABLE reservas (
    id SERIAL PRIMARY KEY,
    pasajero_id INTEGER REFERENCES pasajeros(id),
    vuelo_id INTEGER REFERENCES vuelos(id),
    fecha_reserva TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    estado VARCHAR(20) DEFAULT 'activa'
);

-- Insertar datos de ejemplo
INSERT INTO aerolineas (codigo, nombre) VALUES 
('AA', 'American Airlines'),
('UA', 'United Airlines'),
('DL', 'Delta Air Lines');

-- Insertar usuarios iniciales
INSERT INTO usuarios (username, password_hash, nombre_completo, rol) VALUES
('admin', '\\\', 'Administrador Principal', 'admin'),
('responsable1', '\\\', 'Responsable de Vuelos', 'responsable'),
('consulta1', '\\\', 'Usuario Consulta', 'consulta');

-- Nota: La contraseña para todos es 'password123'
