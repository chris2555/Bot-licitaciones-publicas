<div align="center">
  <h1>🚀 Bot Autómata de Licitaciones IT</h1>
  <p><i>Automatización de Web Scraping para Portales de Transparencia y Compras Públicas</i></p>
</div>

---

## 📖 Descripción General

Este repositorio contiene un bot automatizado diseñado para extraer, filtrar y notificar sobre nuevas licitaciones públicas y privadas relacionadas con el sector de Tecnologías de la Información (IT) y Ciberseguridad.

El sistema evalúa las publicaciones de los últimos días institucionales y envía un reporte detallado con un archivo `.csv` adjunto vía correo electrónico. Todo operando bajo una arquitectura _serverless_ mediante GitHub Actions.

## ✨ Características Principales

- **Scraping Dinámico:** Utiliza `Playwright` para extraer datos de tablas HTML.
- **Filtrado Inteligente:** Discrimina resultados mediante diccionarios de palabras clave.
- **Automatización Zero-Cost:** Ejecución programada mediante Cron Jobs, sin requerir servidores físicos.
- **Notificaciones por Correo:** Envío automatizado de reportes con adjuntos usando SMTP.

## ⚙️ Configuración y Despliegue en GitHub

Para que el bot funcione de forma automática, es necesario configurar los **Secrets** del repositorio en `Settings > Secrets and variables > Actions`:

| Variable          | Descripción                                                   |
| :---------------- | :------------------------------------------------------------ |
| `CORREO_EMISOR`   | Correo de Gmail que enviará las alertas.                      |
| `CORREO_PASSWORD` | Contraseña de Aplicación de 16 caracteres (**sin espacios**). |
| `CORREO_RECEPTOR` | Correo principal que recibirá el CSV.                         |
| `CORREO_CC`       | _(Opcional)_ Correos secundarios separados por coma.          |

## 🔧 Personalización Principal

- **Rango de Búsqueda:** Modifica la variable `DIAS_A_ESCANEAR = 7` dentro del archivo `bot_licitaciones.py` para ampliar o reducir los días de historial a revisar.

---

<details>
  <summary><b>💻 Instrucciones para Ejecución Local (Solo para mantenimiento)</b></summary>
  <br>
  Si necesitas hacer pruebas en tu computadora, clona el repositorio, instala las dependencias (<code>pip install playwright beautifulsoup4 python-dotenv</code>) e instala el navegador base (<code>playwright install chromium</code>). <br><br>
  Crea un archivo <code>.env</code> en la raíz con tus secretos reales y ejecuta el bot manualmente con <code>python bot_licitaciones.py</code>.
</details>
