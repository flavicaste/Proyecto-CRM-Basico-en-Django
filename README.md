# CRM Básico — Sistema de Gestión de Clientes en Django

Aplicación web desarrollada en **Django** para la gestión comercial de clientes, empresas, comerciales e interacciones, con panel de estadísticas interactivas y exportación a **Excel (`.xlsx`)** y **CSV**.

## Características principales

### Modelos implementados (`crm/models.py`)
- **`User` (Comerciales / Usuarios)**: modelo de usuario personalizado (`AbstractUser`) con rol (`Comercial`, `Gerente comercial`, `Administrador`), departamento, cargo y teléfono.
- **`Company` (Empresas)**: gestión de empresas argentinas con sector, CUIT, dirección, ciudad, país (Argentina por defecto), web, datos de contacto y notas.
- **`Client` (Clientes)**: ficha completa de cliente relacionada con su `Company` y su comercial responsable (`sales_rep`), estado del embudo (`Lead`, `Prospecto`, `En negociación`, `Cliente activo`, `Inactivo`) y valor estimado en pesos argentinos (`$ ARS`).
- **`Interaction` (Interacciones)**: historial cronológico de llamadas, correos, reuniones, demostraciones, propuestas y notas internas vinculadas a cada cliente y comercial, con resultado y fecha de próximo seguimiento.

### Funcionalidades clave
- **CRUD completo** de Clientes, Interacciones y Empresas.
- **Relación Comerciales ↔ Clientes**: asignación y reasignación de comerciales, filtro rápido **"Mis clientes"** y directorio de equipo comercial (`/comerciales/`) con la cartera y métricas de cada comercial.
- **Buscador avanzado**: búsqueda en tiempo real por **nombre, apellidos, email o empresa**, combinable con filtros por estado, empresa, comercial y ordenación.
- **Autenticación**: inicio de sesión, registro de nuevos comerciales, cierre de sesión y edición de perfil.

### Extras incluidos
- **Visualización de estadísticas** (`/` y `/estadisticas/`): KPIs en vivo y gráficos interactivos con **Chart.js** (clientes por estado, cartera por comercial, evolución mensual de interacciones, top empresas por valor y resultados de interacciones).
- **Exportación a Excel y CSV**: descarga de clientes e interacciones en formato `.xlsx` (con formato profesional, cabeceras, moneda y fila de totales usando `openpyxl`) y `.csv` (UTF-8 con BOM), respetando los filtros activos del buscador.

---

## Instalación y ejecución local

1. **Clonar el repositorio** y entrar en la carpeta del proyecto:
   ```bash
   git clone https://github.com/flavicaste/Proyecto-CRM-Basico-en-Django.git
   cd Proyecto-CRM-Basico-en-Django
   ```

2. **Crear y activar un entorno virtual**:
   - En Windows (PowerShell):
     ```powershell
     python -m venv venv
     .\venv\Scripts\Activate.ps1
     ```
   - En Linux / macOS:
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```

3. **Instalar dependencias**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Aplicar migraciones y cargar datos de demostración**:
   ```bash
   python manage.py migrate
   python manage.py seed_crm
   ```

5. **Iniciar el servidor de desarrollo**:
   ```bash
   python manage.py runserver
   ```
   Abre `http://127.0.0.1:8000/` en tu navegador.

### Credenciales de demostración (`seed_crm`)
| Rol | Nombre | Usuario | Contraseña |
| --- | --- | --- | --- |
| Administradora | Karina Perez | `admin` | `Admin1234!` |
| Gerente comercial | Carlos Ruiz | `carlos.ruiz` | `Demo1234!` |
| Comercial | Sofía Navarro | `sofia.navarro` | `Demo1234!` |
| Comercial | Diego Castro | `diego.castro` | `Demo1234!` |

---

## Ejecutar pruebas automatizadas

```bash
python manage.py test
```

---

## Despliegue en producción (Enlace público)

El proyecto ya viene preparado para producción con **Gunicorn**, **WhiteNoise**, **`Procfile`**, **`build.sh`** y soporte para variables de entorno (`.env.example`).

### Opción A: Despliegue rápido y gratuito en Render
1. El repositorio ya incluye [`render.yaml`](render.yaml) (Blueprint de Render).
2. Entra directamente en el enlace de despliegue rápido o desde tu panel de [Render](https://dashboard.render.com/):
   - **Despliegue automático (Blueprint)**: https://render.com/deploy?repo=https://github.com/flavicaste/Proyecto-CRM-Basico-en-Django
   - O bien **New +** → **Web Service**, conecta `flavicaste/Proyecto-CRM-Basico-en-Django` y usa:
     - **Build Command**: `bash build.sh`
     - **Start Command**: `python manage.py migrate --no-input && python manage.py seed_crm --if-empty && gunicorn config.wsgi:application`
     - Variables de entorno: `DEBUG=False`, `SECRET_KEY` (valor aleatorio) y `PYTHON_VERSION=3.12.8`.
3. Render publicará la app automáticamente con HTTPS y cargará los datos iniciales con `seed_crm --if-empty`.

### Opción B: Despliegue en DigitalOcean Droplet (Ubuntu + Gunicorn + Nginx)
1. Conéctate por SSH al Droplet e instala dependencias del sistema:
   ```bash
   sudo apt update && sudo apt install -y python3-venv python3-pip nginx git
   ```
2. Clona el repositorio en `/var/www/crm-basico`, crea el entorno virtual e instala paquetes:
   ```bash
   cd /var/www/crm-basico
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
3. Crea el archivo `.env` a partir de `.env.example` configurando `DEBUG=False`, `SECRET_KEY`, `ALLOWED_HOSTS=<TU_IP_O_DOMINIO>` y `CSRF_TRUSTED_ORIGINS=http://<TU_IP_O_DOMINIO>`.
4. Prepara la base de datos y estáticos:
   ```bash
   python manage.py migrate
   python manage.py seed_crm --if-empty
   python manage.py collectstatic --no-input
   ```
5. Ejecuta Gunicorn como servicio `systemd` apuntando a `config.wsgi:application` y configura Nginx como proxy inverso al puerto `8000` (o socket UNIX).
