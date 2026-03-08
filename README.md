# 🧾 FacturaSys - Sistema de Facturación Completo

## ¿Qué incluye?

| Módulo | Descripción |
|--------|-------------|
| 👥 Clientes y Proveedores | Administración completa con CRUD |
| 📦 Productos | Catálogo con precios y stock |
| 🛒 Ventas / Facturación | Facturas con múltiples items, IVA automático |
| 🏪 Compra de Productos | Órdenes de compra con actualización de stock |
| 💰 Gastos | Registro de gastos por categoría |
| 🏭 Inventario | Control de stock con alertas de stock bajo |
| 📋 Cuentas a Cobrar | Seguimiento de pagos pendientes de clientes |
| 💳 Cuentas a Pagar | Seguimiento de deudas a proveedores |
| 📊 Reportes | Ventas por mes, top productos, top clientes |
| 👤 Usuarios | Administración de usuarios y roles |

## Inicio rápido

### Windows
```
Doble click en: iniciar.bat
```

### Linux / Mac
```bash
chmod +x iniciar.sh
./iniciar.sh
```

### Manual
```bash
pip install flask werkzeug
python app.py
```

## Acceso

- **URL Local:** http://localhost:5000
- **URL Red (compartir):** http://TU-IP:5000
- **Usuario:** admin@sistema.com
- **Contraseña:** admin123

## Compartir con otros usuarios

1. Ejecutar el servidor en tu computadora
2. Conoce tu IP local: `ipconfig` (Windows) o `ip addr` (Linux)
3. Comparte el link: `http://192.168.X.X:5000`
4. Crear nuevos usuarios desde el menú **Administración → Usuarios**

## Requisitos

- Python 3.8+
- Flask (se instala automáticamente)
- No requiere base de datos externa (usa SQLite)

## Base de datos

El archivo `facturacion.db` se crea automáticamente en la primera ejecución.
Para hacer backup, simplemente copia ese archivo.
