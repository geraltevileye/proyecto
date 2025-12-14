# reiniciar_todo.py - Reiniciar completamente el sistema
import os

print("=== REINICIANDO SISTEMA COMPLETO ===")

# 1. Eliminar base de datos vieja
if os.path.exists('aeropuerto.db'):
    os.remove('aeropuerto.db')
    print("✓ Base de datos eliminada")

# 2. Crear carpetas necesarias
carpetas = ['templates', 'static', 'db']
for carpeta in carpetas:
    if not os.path.exists(carpeta):
        os.makedirs(carpeta)
        print(f"✓ Carpeta {carpeta} creada")

print("\n✅ Sistema reiniciado exitosamente!")
print("\nAhora ejecuta: python app.py")
print("Se crearán automáticamente:")
print("  1. 📁 Estructura de carpetas")
print("  2. 🗄️ Base de datos SQLite")
print("  3. 👤 3 usuarios (admin, responsable, consulta)")
print("  4. 🏢 15 aerolíneas internacionales")
print("  5. ✈️ 10 vuelos de ejemplo")
print("  6. 👥 15 pasajeros")
print("  7. 🎫 20 reservas")
