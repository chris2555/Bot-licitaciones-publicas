import os
import csv
import glob
import smtplib
from datetime import datetime, timedelta  
from dotenv import load_dotenv  
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from email.message import EmailMessage

# Cargar variables desde el archivo .env (solo funciona localmente)
load_dotenv()

# === VARIABLE CENTRAL DE TIEMPO ===
DIAS_A_ESCANEAR = 7  # Cambia este valor para ajustar el periodo de búsqueda (ej: 1, 3, 7, 14, etc.)  


# === CONFIGURACIÓN DE CORREO ===
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 465

# os.getenv buscará en el archivo .env (local) o en los Secrets (GitHub)
CORREO_EMISOR = os.getenv("CORREO_EMISOR")
CORREO_RECEPTOR = os.getenv("CORREO_RECEPTOR")
CORREO_PASSWORD = os.getenv("CORREO_PASSWORD")
CORREO_CC = os.getenv("CORREO_CC")  # <-- Variable para copias

# === 2. CONFIGURACIÓN DE FECHA DINÁMICA ===
def obtener_ultima_fecha():
    """
    Calcula la fecha hacia atrás usando la variable DIAS_A_ESCANEAR.
    Esto permite que GitHub Actions funcione de forma autónoma sin escribir en el repo.
    """
    return datetime.now() - timedelta(days=DIAS_A_ESCANEAR)

def limpiar_acentos(texto):
    """Normaliza el texto para mejorar el filtrado."""
    reemplazos = {'á': 'a', 'é': 'e', 'í': 'i', 'ó': 'o', 'ú': 'u'}
    for tilde, limpia in reemplazos.items():
        texto = texto.replace(tilde, limpia)
    return texto

def enviar_correo(archivo_csv, hallazgos, ultima_fecha):
    """Envía el reporte por correo electrónico con el CSV adjunto y soporte para CC."""
    fecha_hoy = datetime.now().strftime("%d/%m/%Y")
    desde_str = ultima_fecha.strftime("%d/%m/%Y")
    
    msg = EmailMessage()
    msg['Subject'] = f"🚀 Reporte Licitaciones IT - {fecha_hoy}"
    nombre_remitente = "IT - Grupo Asica"
    msg['From'] = f"{nombre_remitente} <{CORREO_EMISOR}>"
    msg['To'] = CORREO_RECEPTOR
    
    # --- LÓGICA DE COPIA (CC) ---
    lista_total = [CORREO_RECEPTOR]
    if CORREO_CC:
        msg['Cc'] = CORREO_CC
        lista_total.extend([c.strip() for c in CORREO_CC.split(',')])

    # Construcción del cuerpo del mensaje usando la variable
    cuerpo = f"Hola,\n\nSe ha completado el escaneo automático de instituciones.\n"
    cuerpo += f"Periodo revisado: Últimos {DIAS_A_ESCANEAR} días (Desde el {desde_str} hasta hoy).\n"
    cuerpo += f"Filtros aplicados: Licitaciones de Informática, Ciberseguridad y Software.\n\n"

    if hallazgos:
        cuerpo += f"✨ ¡Éxito! Se encontraron {len(hallazgos)} nuevas licitaciones de interés.\n"
        cuerpo += "El detalle completo se encuentra en el archivo adjunto (CSV) para su revisión."
    else:
        cuerpo += f"ℹ️ No se detectaron nuevas licitaciones de IT en este periodo de {DIAS_A_ESCANEAR} días."

    # ESTA ES LA LÍNEA CLAVE: Asegúrate de que diga (cuerpo)
    msg.set_content(cuerpo)

    # Adjuntar archivo si hay hallazgos
    if hallazgos and os.path.exists(archivo_csv):
        with open(archivo_csv, "rb") as f:
            file_data = f.read()
            msg.add_attachment(
                file_data,
                maintype='application',
                subtype='octet-stream',
                filename=archivo_csv
            )

    # Conexión y envío
    try:
        with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT) as smtp:
            smtp.login(CORREO_EMISOR, CORREO_PASSWORD)
            smtp.send_message(msg, to_addrs=lista_total)
        print(f"\n📧 Correo enviado correctamente a {CORREO_RECEPTOR} y copias.")
    except Exception as e:
        print(f"\n❌ Error al enviar el correo: {e}")

# === 3. INICIO DEL ESCANEO ===
archivos_entrada = [f for f in glob.glob("*.csv") if "Resultados" not in f]

if not archivos_entrada:
    print("❌ Error: No se encontró el archivo de lista de instituciones (.csv)")
else:
    # Se define el piso de fecha como hace X días según la variable
    piso_fecha = obtener_ultima_fecha()
    hallazgos_nuevos = []

    sitios = []
    with open(archivos_entrada[0], mode='r', encoding='utf-8') as f:
        for linea in f:
            if "http" in linea:
                parts = linea.split('http')
                sitios.append({"entidad": parts[0].strip(), "url": "http" + parts[1].strip()})

    total_inst = len(sitios)
    print(f"🚀 INICIANDO ESCANEO ({DIAS_A_ESCANEAR} DÍAS) - {total_inst} INSTITUCIONES...")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        for i, sitio in enumerate(sitios, 1):
            print(f"\r⏳ Progreso: {i}/{total_inst}", end="", flush=True)
            
            try:
                page.goto(sitio['url'], timeout=35000)
                page.wait_for_selector("table", timeout=8000)
                
                soup = BeautifulSoup(page.content(), 'html.parser')
                filas = soup.find_all('tr') 

                for fila in filas:
                    celdas = fila.find_all('td')
                    if len(celdas) >= 3:
                        nombre = celdas[0].text.strip()
                        descripcion = celdas[1].text.strip()
                        fecha_str = celdas[2].text.strip()
                        
                        texto_busqueda = limpiar_acentos((nombre + " " + descripcion).lower())
                        
                        # --- DICCIONARIOS DE FILTRADO ---
                        palabras_licitacion = ["licitaci", "lpn", "concurso", "adquisici"]
                        
                        palabras_it = [
                            "informatica", "ciberseguridad", "fortinet", "computo", 
                            "servidor", "licencia", "software", "hardware", "redes","tecnologia",
                            "firewall", "antivirus","mcafee", "siem", 
                            "dhci", "red hat", "linux", "virtual", "windows",
                            "pruebas de penetracion", "vulnerabilidades",
                            "infraestructura tecnologica", "data center", "soporte tecnico", "observabilidad",
                            "pentesting", "itsm", "gestion documental", "xdr", "edr", "rmm",
                            "active directory", "crm", "sase", "vpn", "ztna",
                            "base de datos", "programacion", "desarrollo", "app",
                            "aplicativo", "internet","bases de datos"
                        ]

                        palabras_excluir = [
                            "limpieza", "fumigacion", "desinfeccion", 
                            "aire acondicionado", "vehiculo", "aseguramiento", "seguros",
                            "cerco perimetral", "estados financieros", "viaticos", "combustible","tintas","desierto"
                        ]
                        
                        es_licitacion = any(p in texto_busqueda for p in palabras_licitacion)
                        es_it = any(p in texto_busqueda for p in palabras_it)
                        es_excluido = any(p in texto_busqueda for p in palabras_excluir)
                        
                        if es_licitacion and es_it and not es_excluido:
                            try:
                                fecha_doc = datetime.strptime(fecha_str, "%Y-%m-%d")
                                if fecha_doc > piso_fecha:
                                    hallazgos_nuevos.append([
                                        sitio['entidad'], 
                                        nombre, 
                                        descripcion, 
                                        fecha_str, 
                                        sitio['url']
                                    ])
                            except ValueError: continue 
            except:
                continue

        browser.close()

    print(f"\n✅ Escaneo finalizado.")

    reporte = "Resultados_Licitaciones.csv"
    if hallazgos_nuevos:
        with open(reporte, "w", newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f, delimiter=';')
            writer.writerow(['Institución', 'Proyecto', 'Descripción', 'Fecha Publicación', 'Enlace'])
            writer.writerows(hallazgos_nuevos)
        
        enviar_correo(reporte, hallazgos_nuevos, piso_fecha)
    else:
        enviar_correo("", [], piso_fecha)

print(f"🏁 Proceso completado. Periodo de búsqueda: {piso_fecha.strftime('%Y-%m-%d')} a la fecha.")