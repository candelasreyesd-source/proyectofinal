# ÉBANO - Casa de Café

Proyecto integrado de **Construye (HTML5 + CSS3)** e **Implementa 5.5 (Flask + Bases de Datos)**.

Cafetería de especialidad en Romita, Guanajuato. Permite consultar el menú, registrar usuarios, iniciar sesión, realizar pedidos persistentes y administrar el catálogo mediante un CRUD completo.

## Tecnologías usadas

- **Frontend:** HTML5 semántico, CSS3, ARIA, SVG, Image Maps, Schema.org y Geolocation API
- **Backend:** Python + Flask
- **Base de datos SQLite:** Registro e inicio de sesión de usuarios con roles (`cliente` y `admin`)
- **Base de datos MongoDB:** Catálogo de productos (CRUD con buscador) e historial de pedidos
- **Control de versiones:** Git + GitHub

## Estructura del proyecto

```text
ProyectoFinal_Ebano/
├── app.py                  # Backend Flask, rutas, SQLite y MongoDB
├── database.db             # Base de datos SQLite de usuarios (se crea automáticamente)
├── requirements.txt        # Librerías necesarias de Python
├── README.md               # Documentación del proyecto
├── templates/              # Plantillas HTML5 semánticas
│   ├── index.html          # Página principal, menú, pedidos, mapa y Geolocation API
│   ├── login.html          # Inicio de sesión con SQLite
│   ├── registro.html       # Formulario de registro de 5 campos con SQLite
│   └── dashboard.html      # Panel administrativo CRUD y gestión de pedidos con MongoDB
└── static/
    ├── css/
    │   └── style.css       # Hoja de estilos principal
    └── img/
        ├── favicon.png     # Ícono de pestaña (32x32)
        ├── cafe.jpg        # Imagen principal con Image Map interactivo
        ├── ebano.mp4       # Video promocional de la cafetería
        └── ambiente1.mp4   # Audio ambiente de la cafetería