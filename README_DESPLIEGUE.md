# 🚀 Calculadora TRM - Despliegue en Hostinger

## 📋 Archivos Incluidos (Solo Esenciales)

### Archivos Principales
- `app.py` - Aplicación Flask principal (optimizada para Hostinger)
- `passenger_wsgi.py` - Archivo requerido por Hostinger para Python
- `.htaccess` - Configuración del servidor web
- `requirements.txt` - Dependencias Python necesarias

### Templates HTML
- `templates/login.html` - Página de inicio de sesión
- `templates/dashboard.html` - Panel principal del usuario
- `templates/calculadora_original.html` - Calculadora TRM con gráficas
- `templates/perfil.html` - Página de perfil del usuario
- `templates/editar_perfil.html` - Formulario de edición de perfil

## 🔧 Instrucciones de Despliegue

### 1. Subir Archivos a Hostinger
1. Accede a tu panel de Hostinger
2. Ve a "File Manager"
3. Navega a la carpeta `public_html` de tu dominio
4. Sube TODOS los archivos de esta carpeta manteniendo la estructura

### 2. Configurar Python en Hostinger
1. En el panel de Hostinger, busca "Python"
2. Selecciona tu dominio
3. Elige Python 3.9 o superior
4. Haz clic en "Crear"

### 3. Instalar Dependencias
Hostinger instalará automáticamente las dependencias del archivo `requirements.txt`

### 4. Configurar Base de Datos
La aplicación creará automáticamente la base de datos SQLite (`usuarios.db`) en el primer acceso.

## 🔑 Acceso Inicial

**Usuario:** admin
**Contraseña:** admin123

## ✨ Funcionalidades Incluidas

- ✅ Sistema de autenticación
- ✅ Calculadora TRM con datos en tiempo real
- ✅ Análisis RSI y medias móviles
- ✅ Gráficas interactivas con Chart.js
- ✅ Gestión de perfil de usuario
- ✅ Base de datos SQLite integrada

## 🎯 URLs de la Aplicación

- `/` - Página de login
- `/dashboard` - Panel principal
- `/calculadora` - Calculadora TRM
- `/perfil` - Perfil del usuario

## 📊 APIs Utilizadas

- **datos.gov.co** - Datos oficiales TRM de Colombia (acceso público)

## 🛠️ Archivos NO Incluidos (Eliminados)

- Archivos de prueba (`test_*.py`)
- Archivos de debug (`debug_*.py`)
- Scripts de demostración (`demo_*.html`)
- Archivos de configuración de desarrollo
- Logs y archivos temporales
- Documentación extensa

## 📱 Compatibilidad

- ✅ Responsive design
- ✅ Compatible con todos los navegadores modernos
- ✅ Optimizado para móviles y tablets

## 🔒 Seguridad

- Contraseñas hasheadas con Werkzeug
- Sesiones seguras con Flask
- Validación de formularios
- Protección CSRF integrada
