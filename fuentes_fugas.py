"""Vigilancia de publicaciones sobre fugas de información en fuentes abiertas.

Lee fuentes públicas (RSS, resúmenes diarios publicados en un sitio y canales públicos de Telegram), detecta las
publicaciones que hablan de fugas y preserva la página donde se publicaron, al estilo de un archivo web:

* HTML de la página con SHA-256, archivo WARC (petición y respuesta) y snapshot PNG renderizado sin conexión.
* Consulta o registro opcional en la Wayback Machine de Internet Archive, como sello de tiempo de un tercero.

Nunca se visitan ni descargan los enlaces que la publicación menciona (archivos, bases de datos, onion,
servicios de descarga): solo se registran como texto, marcados como «no visitado».
"""

import base64
import gzip
import hashlib
import json
import os
import re
import threading
import time
import uuid
from datetime import datetime, timezone
from urllib.parse import quote, urlparse

import requests
from bs4 import BeautifulSoup


# ── Entorno: funciones de app.py que se inyectan al arrancar (descarga, evidencia, snapshot, proxy) ─────────────────

class _Entorno:
    download = save_evidence = origen_consulta = capturar_snapshot = outbound_proxies = public_http_url = None
    data_dir = None
    user_agent = "ScrapingMLOpsEc/1.0 (local OSINT research tool)"


ENTORNO = _Entorno()
_lock = threading.RLock()
_wake = threading.Event()
_consultando = set()


def configurar(**kwargs):
    for clave, valor in kwargs.items():
        setattr(ENTORNO, clave, valor)


def _now():
    return datetime.now(timezone.utc)


def _dir():
    ruta = ENTORNO.data_dir
    ruta.mkdir(parents=True, exist_ok=True)
    return ruta


def _leer(nombre, defecto):
    ruta = _dir() / nombre
    return json.loads(ruta.read_text("utf-8")) if ruta.exists() else defecto


def _escribir(nombre, datos):
    ruta = _dir() / nombre
    temporal = ruta.with_suffix(".tmp")
    temporal.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    temporal.replace(ruta)


def cargar_config():
    config = _leer("config.json", {})
    config.setdefault("fuentes", [])
    config.setdefault("vigilancia", [])
    config.setdefault("umbral", "baja")
    return config


def guardar_config(config):
    _escribir("config.json", config)


def cargar_alertas():
    return _leer("alertas.json", [])


def guardar_alertas(alertas):
    _escribir("alertas.json", alertas[-MAX_ALERTAS:])


MAX_ALERTAS = 3000
MAX_FUENTES = 30
MAX_VISTOS = 3000
MAX_ITEMS_POR_CONSULTA = 80
MAX_CAPTURAS_POR_CONSULTA = 15
PAUSA_ENTRE_CAPTURAS = 1.2
INTERVALOS = (900, 1800, 3600, 10800, 21600, 86400)
TIPOS_PAGINA = ("text/html", "application/xhtml")
TIPOS_FEED = ("xml", "rss", "atom", "text/html")
PRIORIDADES = ("baja", "media", "alta")
ESTADOS = ("nueva", "revisada", "descartada")

# Fuentes preconfiguradas (feeds públicos comprobados). Las cuentas de X no se pueden leer sin sesión: se usa el sitio web
# que publica lo mismo que la cuenta (Dark Web Informer, Daily Dark Web).
PRESETS = {
    "darkwebinformer": {
        "tipo": "rss", "nombre": "Dark Web Informer", "url": "https://darkwebinformer.com/rss/", "intervalo": 3600,
        "resumen": {"titulo": "daily dose", "selector": ".op-email-card"},
        "descripcion": "RSS + resumen diario con los posts de @DarkWebInformer en X.",
    },
    "dailydarkweb": {
        "tipo": "rss", "nombre": "Daily Dark Web", "url": "https://dailydarkweb.net/feed/", "intervalo": 3600,
        "descripcion": "Sitio de @DailyDarkWeb: brechas, ventas de accesos y bases de datos anunciadas en foros.",
    },
    "ransomwarelive": {
        "tipo": "rss", "nombre": "Ransomware.live", "url": "https://www.ransomware.live/rss.xml", "intervalo": 3600,
        "descripcion": "Víctimas nuevas publicadas en los sitios de filtración de grupos de ransomware.",
    },
    "ransomfeed": {
        "tipo": "rss", "nombre": "RansomFeed", "url": "https://ransomfeed.it/rss.php", "intervalo": 3600,
        "descripcion": "Reivindicaciones de grupos de ransomware, con grupo y víctima.",
    },
    "ransomnews": {
        "tipo": "rss", "nombre": "RansomNews", "url": "https://ransomnews.com/feed/", "intervalo": 10800,
        "descripcion": "Noticias sobre reivindicaciones de ransomware y su verificación.",
    },
    "ctinet": {
        "tipo": "rss", "nombre": "Cyber Threat Intelligence", "url": "https://cyberthreatintelligence.net/feed", "intervalo": 10800,
        "descripcion": "Análisis de CTI sobre extorsión, brechas y actores.",
    },
    "hibp": {
        "tipo": "rss", "nombre": "Have I Been Pwned", "url": "https://feeds.feedburner.com/HaveIBeenPwnedLatestBreaches", "intervalo": 21600,
        "descripcion": "Brechas verificadas e incorporadas a HIBP, con número de cuentas afectadas.",
    },
    "databreaches": {
        "tipo": "rss", "nombre": "DataBreaches.net", "url": "https://databreaches.net/feed/", "intervalo": 3600,
        "descripcion": "Periodismo especializado en brechas de datos.",
    },
    "securityaffairs": {
        "tipo": "rss", "nombre": "Security Affairs · Data Breach", "url": "https://securityaffairs.com/category/data-breach/feed", "intervalo": 3600,
        "descripcion": "Categoría de brechas de datos de Security Affairs.",
    },
    "hackread": {
        "tipo": "rss", "nombre": "Hackread", "url": "https://hackread.com/feed/", "intervalo": 3600,
        "descripcion": "Noticias de ciberseguridad con muchas filtraciones y ventas en foros.",
    },
    "hackmanac": {
        "tipo": "rss", "nombre": "Hackmanac", "url": "https://hackmanac.com/feed", "intervalo": 21600,
        "descripcion": "Resúmenes semanales de ciberataques y ransomware.",
    },
    "infosecmag": {
        "tipo": "rss", "nombre": "Infosecurity Magazine", "url": "https://www.infosecurity-magazine.com/rss/news/", "intervalo": 3600,
        "descripcion": "Noticias de ciberseguridad con cobertura amplia de brechas.",
    },
    "krebs": {
        "tipo": "rss", "nombre": "Krebs on Security", "url": "https://krebsonsecurity.com/feed/", "intervalo": 21600,
        "descripcion": "Investigaciones de Brian Krebs sobre cibercrimen y brechas.",
    },
    "theregister": {
        "tipo": "rss", "nombre": "The Register · Security", "url": "https://www.theregister.com/security/headlines.atom", "intervalo": 10800,
        "descripcion": "Sección de seguridad de The Register.",
    },
    "therecord": {
        "tipo": "rss", "nombre": "The Record", "url": "https://therecord.media/feed", "intervalo": 3600,
        "descripcion": "Noticias de ciberseguridad de Recorded Future News.",
    },
    "welivesecurity": {
        "tipo": "rss", "nombre": "WeLiveSecurity (ES)", "url": "https://www.welivesecurity.com/es/rss/feed/", "intervalo": 10800,
        "descripcion": "ESET en español: incidentes y filtraciones en Latinoamérica.",
    },
    "vecertradar": {
        "tipo": "telegram", "nombre": "Telegram @VECERTRadar", "url": "https://t.me/s/VECERTRadar", "canal": "VECERTRadar", "intervalo": 3600,
        "descripcion": "Canal público de VECERT Analyzer (CTI Latinoamérica). analyzer.vecert.io exige un desafío de Cloudflare y no se lee.",
    },
    "darkfeed": {
        "tipo": "telegram", "nombre": "Telegram @DarkfeedNews", "url": "https://t.me/s/DarkfeedNews", "canal": "DarkfeedNews", "intervalo": 3600,
        "descripcion": "Canal público de Telegram sobre víctimas de ransomware y filtraciones.",
    },
}


# ── Detección ─────────────────────────────────────────────────────────────────────────────────────────────────────────

PALABRAS = [
    # (expresión, peso, etiqueta)
    (r"data ?breach(?:es)?|breach(?:ed|es)?", 2, "breach"),
    (r"leak(?:ed|s|ing)?", 2, "leak"),
    (r"databases?|db dump", 2, "database"),
    (r"dump(?:ed|s)?", 2, "dump"),
    (r"combo ?lists?", 2, "combolist"),
    (r"(?:info)?stealer(?: logs?)?", 2, "stealer"),
    (r"ransomware", 2, "ransomware"),
    (r"(?:for sale|offered for|up for sale|selling|auction)", 2, "venta"),
    (r"records", 1, "records"),
    (r"exfiltrat\w*", 2, "exfiltración"),
    (r"extortion|ransom", 1, "extorsión"),
    (r"compromised|hacked|unauthorized access", 1, "compromiso"),
    (r"exposed|exposes|exposure", 1, "exposición"),
    (r"credentials?|passwords?", 1, "credenciales"),
    (r"initial access|(?:admin|server|shell|rdp|vpn) access", 1, "acceso"),
    (r"doxx?(?:ed|ing)?", 1, "doxeo"),
    (r"cyber-?attacks?|ciberataques?", 1, "ciberataque"),
    (r"filtraci[oó]n(?:es)?|filtrad[oa]s?", 2, "filtración"),
    (r"fuga de (?:datos|informaci[oó]n)", 2, "fuga de datos"),
    (r"bases? de datos", 2, "base de datos"),
    (r"brecha de (?:datos|seguridad)", 2, "brecha"),
    (r"expuest[oa]s?|vulnerad[oa]s?|hackead[oa]s?|comprometid[oa]s?", 1, "compromiso"),
    (r"a la venta|se vende|subasta", 2, "venta"),
    (r"credenciales|contraseñas", 1, "credenciales"),
    (r"secuestro de datos", 2, "ransomware"),
    (r"(?:published|posted|added|listed|claims?)\s+(?:a\s+)?new victims?|new victims?|nueva v[ií]ctima", 2, "víctima publicada"),
    (r"breached accounts|cuentas (?:filtradas|comprometidas)", 2, "cuentas filtradas"),
]
_PALABRAS_RE = [(re.compile(rf"(?<![\w]){patron}(?![\w])", re.I), peso, etiqueta) for patron, peso, etiqueta in PALABRAS]

CATEGORIAS_FUGA = ("breach", "leak", "ransomware", "filtrac", "unauthorized access", "brecha")

VOLUMEN_RE = re.compile(
    r"(?:~|approximately |about |over |more than |m[aá]s de |aproximadamente )?"
    r"\d[\d.,]*\s?(?:k|m|million|millions|billion|mil|millones)?\s?"
    r"(?:records|registros|rows|users|usuarios|customers|clientes|accounts|cuentas|patients|pacientes|lines|l[ií]neas|"
    r"emails|correos|employees|empleados|students|estudiantes|members|miembros|entries)"
    r"|\d[\d.,]*\s?(?:gb|tb|mb)(?![\w])", re.I)
PRECIO_RE = re.compile(r"(?:\$|usd\s?|€)\s?\d[\d,.]*\s?k?|\d[\d,.]*\s?(?:usd|dollars|d[oó]lares|btc|xmr)", re.I)
GRUPO_RE = re.compile(r"(?<![\w])([A-Z][\w.-]{1,30}|[A-Z0-9]{2,20})\s+(?:ransomware|group|gang)(?![\w])")
GRUPO_LLAMADO_RE = re.compile(r"(?:ransomware\s+)?group\s+(?:called|named|known as)\s+([\w.-]{2,30})", re.I)
ACTOR_RE = re.compile(r"(?:threat actor|actor|user|handle)\s+(?:using the handle\s+|known as\s+|named\s+)?[\"“']?([\w.-]{3,30})", re.I)

VICTIMA_RES = [
    re.compile(r"new victim\s*:\s*([^\n]{2,60}?)\s*$", re.I | re.M),
    re.compile(r"claims?\s+(?:an?\s+)?attack\s+(?:for|on|against)\s+([^\n]{2,60}?)\s*\.?(?:\s+We\b|\s*$)", re.I | re.M),
    re.compile(r"^([A-Z][^\n:]{2,80}?)\s+(?:suffers|suffered|hit by|targeted by|allegedly (?:breached|hacked)|faces?\s+(?:\w+\s+)?data breach|data breach exposes)\b", re.I),
    re.compile(r"^([A-Z][^\n:]{2,80}?)\s+(?:(?:super )?admin |shell |rdp |vpn |database |data |network )?access(?:es)? (?:sale|for sale|offered|leak)", re.I),
    re.compile(r"(?:data|database|records|access|information|files|documents)\s+(?:of|from|belonging to|for)\s+(?:the\s+)?"
               r"([A-Z][^,.;:()\n]{2,60}?)(?=\s+(?:allegedly|has|have|is|was|were|offered|leaked|exposed|claims|posted|for sale|on\b)|[,.;:(]|$)"),
    re.compile(r"(?:breach|attack|leak|hack|compromise|cyberattack)\s+(?:at|on|of|against|targeting)\s+(?:the\s+)?"
               r"([A-Z][^,.;:()\n]{2,60}?)(?=\s+(?:and|in|exposes|has|after|by)\b|[,.;:(]|$)"),
    re.compile(r"claims?\s+(?:to have\s+)?(?:leaked|breached|hacked|attacked|compromised|stolen data from|responsibility for (?:an? )?(?:attack|breach) on)\s+(?:the\s+)?"
               r"([A-Z][^,.;:()\n]{2,60}?)(?=\s+(?:and|in|with|after)\b|[,.;:(]|$)"),
    re.compile(r"^([A-Z][\w&'’.\- ]{2,60}?)\s+(?:data breach|breach|allegedly|hit by|suffers|confirms|discloses|database|leak)"),
    re.compile(r"(?:filtraci[oó]n|brecha|ataque|fuga de datos)\s+(?:de|en|contra)\s+(?:la\s+|el\s+|los\s+|las\s+)?"
               r"([A-ZÁÉÍÓÚÑ][^,.;:()\n]{2,60}?)(?=\s+(?:y|en|tras|por)\b|[,.;:(]|$)"),
]

TIPOS_DATO = {
    "correos electrónicos": r"e-?mails?|correos?(?: electr[oó]nicos?)?",
    "contraseñas": r"passwords?|contraseñas?|hashes",
    "credenciales": r"credentials?|logins?|stealer logs?|combo ?lists?|credenciales",
    "datos personales": r"pii|personal (?:data|information|details)|datos personales|full names?|nombres completos",
    "documentos de identidad": r"passports?|national ids?|id cards?|ssns?|social security|c[eé]dulas?|dni|pasaportes?",
    "datos financieros": r"credit cards?|card data|bank(?:ing)? (?:data|details|accounts?)|iban|tarjetas?|financial",
    "datos médicos": r"patients?|medical|health(?:care)? (?:data|records)|pacientes?|m[eé]dic[oa]s?|cl[ií]nic[oa]s?",
    "teléfonos": r"phone numbers?|tel[eé]fonos?|mobile numbers?",
    "direcciones": r"(?:home |physical )?addresses|direcciones?",
    "acceso a sistemas": r"(?:admin|server|shell|rdp|vpn|root|panel|network|domain) access|acceso (?:a|al|administrador)",
    "código fuente": r"source code|c[oó]digo fuente|repositor(?:y|ies|ios?)",
    "documentos internos": r"internal documents?|contracts?|invoices?|documentos internos|contratos?",
}
_TIPOS_DATO_RE = {k: re.compile(rf"(?<![\w])(?:{v})(?![\w])", re.I) for k, v in TIPOS_DATO.items()}

PAISES = {
    "Ecuador": "ecuador|ecuatorian[oa]s?|ecuadorian", "Colombia": "colombia|colombian(?:[oa]s?)?", "Perú": "per[uú]|peruvian|peruan[oa]s?", "Hong Kong": "hong kong",
    "México": "m[eé]xico|mexican[oa]?s?|yucat[aá]n", "Argentina": "argentina|argentin[oa]s?|argentinian", "Chile": "chile|chilean[oa]?s?",
    "Brasil": "brazil|brasil|brazilian|brasileñ[oa]s?", "Venezuela": "venezuela|venezolan[oa]s?|venezuelan", "Bolivia": "bolivia|bolivian[oa]?s?",
    "Uruguay": "uruguay|uruguay[oa]s?|uruguayan", "Paraguay": "paraguay|paraguay[oa]s?|paraguayan", "Panamá": "panam[aá]|panameñ[oa]s?|panamanian",
    "Costa Rica": "costa rica|costarricenses?|costa rican", "Guatemala": "guatemala|guatemaltec[oa]s?|guatemalan",
    "Honduras": "honduras|hondureñ[oa]s?|honduran", "El Salvador": "el salvador|salvadoreñ[oa]s?|salvadoran", "Nicaragua": "nicaragua|nicaragüenses?|nicaraguan",
    "República Dominicana": "dominican republic|rep[uú]blica dominicana", "Cuba": "cuba|cuban[oa]?s?", "Puerto Rico": "puerto ric[oa]n?",
    "España": "spain|españa|spanish|españoles?", "Estados Unidos": "united states|u\\.s\\.|usa|estados unidos|american",
    "Canadá": "canada|canad[aá]|canadian", "Reino Unido": "united kingdom|u\\.k\\.|uk|britain|british|reino unido",
    "Francia": "france|francia|french|franc[eé]s", "Alemania": "germany|alemania|german", "Italia": "italy|italia|italian",
    "Portugal": "portugal|portuguese", "Países Bajos": "netherlands|dutch|holland", "Bélgica": "belgium|belgian", "Suiza": "switzerland|swiss",
    "Austria": "austria|austrian", "Polonia": "poland|polish", "Chequia": "czech(?:ia| republic)?", "Rumanía": "romania|romanian",
    "Grecia": "greece|greek", "Suecia": "sweden|swedish", "Noruega": "norway|norwegian", "Dinamarca": "denmark|danish", "Finlandia": "finland|finnish",
    "Irlanda": "ireland|irish", "Ucrania": "ukraine|ukrainian", "Rusia": "russia|russian", "Turquía": "turkey|türkiye|turkish",
    "Israel": "israel|israeli", "Irán": "iran|iranian", "Arabia Saudita": "saudi(?: arabia)?", "Emiratos Árabes Unidos": "uae|united arab emirates|emirati",
    "India": "india|indian", "Pakistán": "pakistan|pakistani", "Bangladés": "bangladesh|bangladeshi", "China": "china|chinese", "Japón": "japan|japanese",
    "Corea del Sur": "south korea|korean", "Taiwán": "taiwan|taiwanese", "Indonesia": "indonesia|indonesian", "Filipinas": "philippines|filipino",
    "Vietnam": "vietnam|vietnamese", "Tailandia": "thailand|thai", "Malasia": "malaysia|malaysian", "Singapur": "singapore|singaporean",
    "Australia": "australia|australian", "Nueva Zelanda": "new zealand", "Sudáfrica": "south africa|south african", "Nigeria": "nigeria|nigerian",
    "Kenia": "kenya|kenyan", "Egipto": "egypt|egyptian", "Marruecos": "morocco|moroccan",
}
_PAISES_RE = {k: re.compile(rf"(?<![\w])(?:{v})(?![\w])", re.I) for k, v in PAISES.items()}
CCTLD_PAIS = {"ec": "Ecuador", "co": "Colombia", "pe": "Perú", "mx": "México", "ar": "Argentina", "cl": "Chile", "br": "Brasil", "ve": "Venezuela",
              "bo": "Bolivia", "uy": "Uruguay", "py": "Paraguay", "pa": "Panamá", "cr": "Costa Rica", "gt": "Guatemala", "hn": "Honduras",
              "sv": "El Salvador", "ni": "Nicaragua", "do": "República Dominicana", "es": "España", "fr": "Francia", "de": "Alemania",
              "it": "Italia", "pt": "Portugal", "uk": "Reino Unido", "nz": "Nueva Zelanda", "au": "Australia", "in": "India", "jp": "Japón",
              "cz": "Chequia", "pl": "Polonia", "nl": "Países Bajos", "be": "Bélgica", "ch": "Suiza", "ru": "Rusia", "ua": "Ucrania", "tr": "Turquía"}

DOMINIO_RE = re.compile(r"(?<![\w@./-])((?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,24})(?![\w-])", re.I)
DOMINIOS_IGNORADOS = {"x.com", "twitter.com", "t.me", "telegram.org", "darkwebinformer.com", "www.darkwebinformer.com", "web.archive.org",
                      "archive.org", "youtube.com", "www.youtube.com", "linkedin.com", "www.linkedin.com", "facebook.com", "instagram.com"}
# Los dominios de las propias fuentes no son víctimas.
DOMINIOS_IGNORADOS |= {d for p in PRESETS.values() for d in (urlparse(p["url"]).hostname, urlparse(p["url"]).hostname.removeprefix("www."))}
DOMINIOS_IGNORADOS |= {"haveibeenpwned.com", "feeds.feedburner.com"}
EXTENSIONES_NO_DOMINIO = {"js", "css", "png", "jpg", "jpeg", "gif", "zip", "rar", "sql", "csv", "txt", "json", "pdf", "exe", "html", "php", "xlsx", "docx"}

ALOJAMIENTOS = ("mega.nz", "mega.io", "mediafire.com", "gofile.io", "pixeldrain.com", "anonfiles", "sendspace.com", "catbox.moe", "dropbox.com",
                "drive.google.com", "files.fm", "uploadnow", "krakenfiles", "transfer.sh", "wetransfer.com", "1fichier.com", "qiwi.gg", "buzzheavier")
EXT_ARCHIVO = re.compile(r"\.(?:zip|rar|7z|tar|gz|tgz|bz2|xz|sql|csv|txt|json|xlsx?|docx?|pdf|bak|db|sqlite|dump|mdb|log)(?:$|[?#])", re.I)


def clasificar_enlace(url):
    """Clasifica un enlace mencionado en la publicación. Nunca se visita."""
    try:
        partes = urlparse(url)
    except ValueError:
        return "no válido"
    host = (partes.hostname or "").lower()
    if host.endswith(".onion"):
        return "onion (Tor)"
    if EXT_ARCHIVO.search(partes.path or ""):
        return "archivo directo"
    if any(a in host for a in ALOJAMIENTOS):
        return "servicio de archivos"
    if host in ("x.com", "twitter.com", "www.x.com", "mobile.twitter.com"):
        return "X/Twitter"
    if host in ("t.me", "telegram.me"):
        return "Telegram"
    if any(p in host for p in ("forum", "breach", "leak", "dread", "xss.is", "exploit.in", "cracked", "nulled")):
        return "foro"
    return "web"


def _coincide(termino, texto):
    termino = termino.strip().lower()
    if not termino:
        return False
    if termino.startswith("."):
        return termino in texto
    return re.search(rf"(?<![\w]){re.escape(termino)}(?![\w])", texto) is not None


def detectar(texto, titulo="", categorias=(), vigilancia=(), enlaces=()):
    """Reglas explicables: palabras clave con peso, volumen, categoría de la fuente y lista de vigilancia."""
    completo = f"{titulo}\n{texto}".strip()
    sin_defang = re.sub(r"\[\.\]|\(\.\)|\[dot\]", ".", completo, flags=re.I)
    minusculas = completo.lower()
    palabras, puntos = [], 0
    for patron, peso, etiqueta in _PALABRAS_RE:
        if patron.search(completo) and etiqueta not in palabras:
            palabras.append(etiqueta)
            puntos += peso
    categorias_fuga = [c for c in categorias if any(k in c.lower() for k in CATEGORIAS_FUGA)]
    if categorias_fuga:
        puntos += 2
    volumen = list(dict.fromkeys(m.group(0).strip() for m in VOLUMEN_RE.finditer(completo)))[:4]
    if volumen:
        puntos += 1
    precio = list(dict.fromkeys(m.group(0).strip(" ,.") for m in PRECIO_RE.finditer(completo)))[:3]

    dominios = []
    for m in DOMINIO_RE.finditer(sin_defang):
        dominio = m.group(1).lower().rstrip(".")
        if dominio in DOMINIOS_IGNORADOS or dominio.rsplit(".", 1)[-1] in EXTENSIONES_NO_DOMINIO:
            continue
        dominios.append(dominio)
    dominios = list(dict.fromkeys(dominios))[:15]

    paises = [pais for pais, patron in _PAISES_RE.items() if patron.search(completo)]
    for dominio in dominios:
        pais = CCTLD_PAIS.get(dominio.rsplit(".", 1)[-1])
        if pais and pais not in paises:
            paises.append(pais)

    datos = [tipo for tipo, patron in _TIPOS_DATO_RE.items() if patron.search(completo)]

    victima = None
    for fuente in (titulo, texto):
        for patron in VICTIMA_RES:
            m = patron.search(fuente or "")
            if not m:
                continue
            candidato = re.split(r"\s+(?:has|have|had|is|was|were|suffered|allegedly|claims?|confirms?)\b", re.sub(r"\s+", " ", m.group(1)))[0]
            candidato = candidato.strip(" -–—'\"“”’")
            if 2 < len(candidato) <= 60 and not re.match(r"(?i)(?:the|a|an|its|their|his|her|our|hackers?|attackers?)\b", candidato):
                victima = candidato
                break
        if victima:
            break

    grupos = [m.group(1) for m in GRUPO_LLAMADO_RE.finditer(completo)]
    grupos += [m.group(1) for m in GRUPO_RE.finditer(completo) if m.group(1).lower() not in ("the", "a", "new", "this", "ransomware", "threat", "hacker", "hacking")]
    grupos = list(dict.fromkeys(grupos))[:3]
    actores = list(dict.fromkeys(m.group(1) for m in ACTOR_RE.finditer(completo)))[:3]

    busqueda = " ".join([minusculas, *dominios, *(e.lower() for e in enlaces)])
    vigilancia_hits = [t for t in vigilancia if _coincide(t, busqueda)]

    if vigilancia_hits:
        prioridad = "alta"
    elif puntos >= 4 or (puntos >= 2 and volumen):
        prioridad = "media"
    elif puntos >= 2:
        prioridad = "baja"
    else:
        prioridad = None
    return {"prioridad": prioridad, "puntuacion": puntos, "palabras": palabras, "categorias": categorias_fuga,
            "vigilancia": vigilancia_hits, "volumen": volumen, "precio": precio, "victima": victima,
            "grupos": grupos, "actores": actores, "paises": paises, "datos": datos, "dominios": dominios}


# ── Lectores de fuentes ───────────────────────────────────────────────────────────────────────────────────────────────

CANAL_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{3,63}$")


def normalizar_canal(valor):
    valor = valor.strip()
    m = re.match(r"^(?:https?://)?(?:www\.)?(?:t\.me|telegram\.me)/(?:s/)?([A-Za-z0-9_]+)", valor)
    canal = m.group(1) if m else valor.lstrip("@")
    if not CANAL_RE.match(canal):
        raise ValueError("Nombre de canal de Telegram no válido (por ejemplo: @canal o https://t.me/canal).")
    return canal


def _host(url):
    host = (urlparse(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def _texto(html):
    return BeautifulSoup(html or "", "html.parser").get_text(" ", strip=True)


def _fecha_iso(valor):
    if not valor:
        return None
    valor = valor.strip()
    try:
        from email.utils import parsedate_to_datetime
        return parsedate_to_datetime(valor).astimezone(timezone.utc).isoformat()
    except (TypeError, ValueError):
        pass
    try:
        dt = datetime.fromisoformat(valor.replace("Z", "+00:00"))
        return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).isoformat()
    except ValueError:
        return None


def _enlaces_de(nodo):
    enlaces = []
    for a in nodo.select("a[href]") if nodo else []:
        href = a["href"].strip()
        if href.startswith(("http://", "https://")):
            enlaces.append(href)
    return list(dict.fromkeys(enlaces))


def leer_rss(cuerpo):
    """Devuelve las entradas de un RSS 2.0 o Atom."""
    soup = BeautifulSoup(cuerpo, "xml")
    entradas = []
    for item in soup.find_all(["item", "entry"])[:MAX_ITEMS_POR_CONSULTA]:
        enlace = None
        if item.name == "entry":
            link = item.find("link", rel="alternate") or item.find("link")
            enlace = link.get("href") if link else None
        else:
            link = item.find("link")
            enlace = link.get_text(strip=True) if link else None
        guid = item.find(["guid", "id"])
        fecha = item.find(["pubDate", "published", "updated", "dc:date"])
        descripcion = item.find(["description", "summary", "content:encoded", "content"])
        html_desc = descripcion.get_text() if descripcion else ""
        entradas.append({
            "post_id": enlace or (guid.get_text(strip=True) if guid else None),
            "enlace": enlace, "titulo": item.title.get_text(" ", strip=True) if item.title else "",
            "texto": _texto(html_desc)[:4000], "fecha": _fecha_iso(fecha.get_text() if fecha else None),
            "categorias": [c.get("term") or c.get_text(strip=True) for c in item.find_all("category")][:10],
            "enlaces": _enlaces_de(BeautifulSoup(html_desc, "html.parser")),
        })
    return entradas


def leer_resumen(cuerpo, pagina_url, selector):
    """Extrae cada tarjeta de un resumen diario: etiqueta, texto y enlace al post original."""
    soup = BeautifulSoup(cuerpo, "html.parser")
    entradas = []
    for tarjeta in soup.select(selector)[:MAX_ITEMS_POR_CONSULTA]:
        enlaces = _enlaces_de(tarjeta)
        bloques = [t.get_text(" ", strip=True) for t in tarjeta.find_all(recursive=False)]
        etiqueta = bloques[0] if len(bloques) > 1 and len(bloques[0]) <= 24 and bloques[0].isupper() else None
        texto = tarjeta.get_text(" ", strip=True)
        if etiqueta and texto.startswith(etiqueta):
            texto = texto[len(etiqueta):].strip()
        if not texto:
            continue
        principal = enlaces[0] if enlaces else None
        entradas.append({
            "post_id": principal or hashlib.sha256(texto.encode("utf-8")).hexdigest()[:24],
            "enlace": principal, "titulo": "", "texto": texto[:4000], "fecha": None, "etiqueta": etiqueta,
            "categorias": [], "enlaces": enlaces[1:], "pagina": pagina_url,
        })
    return entradas


def leer_telegram(cuerpo, canal):
    soup = BeautifulSoup(cuerpo, "html.parser")
    entradas = []
    for msg in soup.select("div.tgme_widget_message[data-post]")[:MAX_ITEMS_POR_CONSULTA]:
        post = msg["data-post"]
        texto_nodo = msg.select_one(".tgme_widget_message_text")
        hora = msg.select_one(".tgme_widget_message_date time[datetime]") or msg.select_one("time[datetime]")
        enlaces = _enlaces_de(texto_nodo)
        vista = msg.select_one("a.tgme_widget_message_link_preview[href]")
        if vista:
            enlaces.append(vista["href"])
        numero = post.rsplit("/", 1)[-1]
        entradas.append({
            "post_id": post, "enlace": f"https://t.me/{post}", "titulo": "",
            "texto": (texto_nodo.get_text(" ", strip=True) if texto_nodo else "")[:4000],
            "fecha": _fecha_iso(hora["datetime"]) if hora else None, "categorias": [], "enlaces": list(dict.fromkeys(enlaces)),
            "pagina": f"https://t.me/{canal}/{numero}?embed=1&mode=tme",
            "pagina_nota": "Vista incrustada oficial del post, renderizada por el servidor de Telegram.",
        })
    return entradas


# ── Preservación: WARC + HTML + PNG ───────────────────────────────────────────────────────────────────────────────────

def _warc_registro(cabeceras, bloque):
    lineas = ["WARC/1.1", *(f"{k}: {v}" for k, v in cabeceras), f"Content-Length: {len(bloque)}"]
    return gzip.compress(("\r\n".join(lineas) + "\r\n\r\n").encode("utf-8") + bloque + b"\r\n\r\n")


def _digest(datos):
    return "sha1:" + base64.b32encode(hashlib.sha1(datos).digest()).decode("ascii")


QUITAR_CABECERAS = {"content-encoding", "transfer-encoding", "content-length", "set-cookie"}


def construir_warc(url, cuerpo, status, meta, capturado_at):
    """WARC 1.1 (warcinfo + request + response), un miembro gzip por registro, legible por ReplayWeb.page o warcio.

    El cuerpo se guarda ya descomprimido (tal como se le calculó el SHA-256), por eso se omiten Content-Encoding y
    Transfer-Encoding originales y Content-Length se recalcula.
    """
    fecha = capturado_at.strftime("%Y-%m-%dT%H:%M:%SZ")
    info_id, req_id, resp_id = (f"<urn:uuid:{uuid.uuid4()}>" for _ in range(3))
    info = (f"software: {ENTORNO.user_agent}\r\nformat: WARC File Format 1.1\r\n"
            f"description: Captura forense de una publicación en fuente abierta; sin subrecursos ni JavaScript.\r\n").encode("utf-8")
    partes = urlparse(meta.get("request_url") or url)
    ruta = (partes.path or "/") + (f"?{partes.query}" if partes.query else "")
    peticion = [f"GET {ruta} HTTP/1.1", f"Host: {partes.netloc}"]
    peticion += [f"{k}: {v}" for k, v in (meta.get("request_headers") or {}).items() if k.lower() != "host"]
    bloque_req = ("\r\n".join(peticion) + "\r\n\r\n").encode("utf-8")
    respuesta = [f"{meta.get('http_version', 'HTTP/1.1')} {status} {meta.get('reason', '')}".rstrip()]
    originales = []
    for k, v in meta.get("headers") or []:
        if k.lower() in QUITAR_CABECERAS:
            if k.lower() != "set-cookie":
                originales.append(f"X-Archive-Orig-{k}: {v}")
            continue
        respuesta.append(f"{k}: {v}")
    respuesta += originales + [f"Content-Length: {len(cuerpo)}"]
    bloque_resp = ("\r\n".join(respuesta) + "\r\n\r\n").encode("utf-8") + cuerpo
    destino = meta.get("request_url") or url
    return b"".join([
        _warc_registro([("WARC-Type", "warcinfo"), ("WARC-Record-ID", info_id), ("WARC-Date", fecha),
                        ("Content-Type", "application/warc-fields")], info),
        _warc_registro([("WARC-Type", "request"), ("WARC-Record-ID", req_id), ("WARC-Date", fecha), ("WARC-Target-URI", destino),
                        ("WARC-Warcinfo-ID", info_id), ("WARC-Concurrent-To", resp_id),
                        ("Content-Type", "application/http;msgtype=request")], bloque_req),
        _warc_registro([("WARC-Type", "response"), ("WARC-Record-ID", resp_id), ("WARC-Date", fecha), ("WARC-Target-URI", destino),
                        ("WARC-Warcinfo-ID", info_id), ("WARC-Payload-Digest", _digest(cuerpo)), ("WARC-Block-Digest", _digest(bloque_resp)),
                        ("Content-Type", "application/http;msgtype=response")], bloque_resp),
    ])


def capturar_pagina(url, origen, nota=None):
    """Preserva una página: HTML (SHA-256), WARC y snapshot PNG sin conexión. No sigue enlaces ni baja recursos."""
    capturado = _now()
    meta = {}
    registro = {"at": capturado.isoformat(), "url": url, "nota": nota, "origen": origen}
    inicio = time.monotonic()
    try:
        final_url, cuerpo, content_type, status, cabeceras = ENTORNO.download(url, 20, allowed_types=TIPOS_PAGINA, meta=meta)
    except Exception as exc:
        registro["error"] = str(exc)[:240]
        return registro
    registro.update({"final_url": final_url, "status": status, "ms": round((time.monotonic() - inicio) * 1000), "content_type": content_type})
    html = ENTORNO.save_evidence(final_url, cuerpo, content_type, status, cabeceras, origen)
    registro.update({"sha256": html["sha256"], "bytes": html["bytes"], "evidence_file": f"data/osint_evidence/{html['file']}"})
    warc = construir_warc(final_url, cuerpo, status, meta, capturado)
    archivo_warc = ENTORNO.save_evidence(final_url, warc, "application/warc", status, cabeceras, origen)
    registro["warc"] = {"file": archivo_warc["file"], "sha256": archivo_warc["sha256"], "bytes": archivo_warc["bytes"]}
    png, error = ENTORNO.capturar_snapshot(cuerpo)
    if png:
        shot = ENTORNO.save_evidence(final_url, png, "image/png", status, cabeceras, origen)
        registro["snapshot"] = {"file": shot["file"], "sha256": shot["sha256"], "bytes": shot["bytes"], "html": registro["evidence_file"],
                                "render": "HTML capturado, sin JavaScript ni recursos externos"}
    else:
        registro["snapshot"] = {"error": error, "html": registro["evidence_file"]}
    return registro


# ── Wayback Machine ───────────────────────────────────────────────────────────────────────────────────────────────────

WAYBACK_RE = re.compile(r"/web/(\d{14})/(.+)$")


def _sesion():
    sesion = requests.Session()
    sesion.headers["User-Agent"] = ENTORNO.user_agent
    proxies = ENTORNO.outbound_proxies() if ENTORNO.outbound_proxies else None
    if proxies:
        sesion.proxies.update(proxies)
    return sesion


def _fecha_wayback(timestamp):
    return datetime.strptime(timestamp, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc).isoformat()


def wayback_consultar(url):
    """Copia más cercana ya archivada en la Wayback Machine (no crea nada)."""
    respuesta = _sesion().get("https://archive.org/wayback/available", params={"url": url}, timeout=30)
    respuesta.raise_for_status()
    cercana = (respuesta.json().get("archived_snapshots") or {}).get("closest")
    if not cercana or not cercana.get("available"):
        return {"consultado_at": _now().isoformat(), "url_objetivo": url, "existente": None}
    return {"consultado_at": _now().isoformat(), "url_objetivo": url,
            "existente": {"url": cercana["url"].replace("http://web.archive.org", "https://web.archive.org"),
                          "timestamp": cercana.get("timestamp"), "fecha": _fecha_wayback(cercana["timestamp"]), "status": cercana.get("status")}}


def wayback_guardar(url):
    """Pide a Save Page Now que archive la URL. Con WAYBACK_ACCESS_KEY y WAYBACK_SECRET_KEY usa la API autenticada (SPN2)."""
    sesion = _sesion()
    acceso, secreto = os.environ.get("WAYBACK_ACCESS_KEY"), os.environ.get("WAYBACK_SECRET_KEY")
    solicitado = _now()
    if acceso and secreto:
        sesion.headers.update({"Accept": "application/json", "Authorization": f"LOW {acceso}:{secreto}"})
        trabajo = sesion.post("https://web.archive.org/save", data={"url": url, "skip_first_archive": "1"}, timeout=60)
        if trabajo.status_code == 429:
            raise ValueError("La Wayback Machine limitó las solicitudes (HTTP 429). Reintenta en unos minutos.")
        trabajo.raise_for_status()
        datos = trabajo.json()
        if not datos.get("job_id"):
            raise ValueError(datos.get("message") or "La Wayback Machine no aceptó la solicitud.")
        for _ in range(30):
            time.sleep(4)
            estado = sesion.get(f"https://web.archive.org/save/status/{datos['job_id']}", timeout=30).json()
            if estado.get("status") == "success":
                ts = estado["timestamp"]
                return {"solicitado_at": solicitado.isoformat(), "url_objetivo": url, "modo": "SPN2 autenticado",
                        "guardado": {"url": f"https://web.archive.org/web/{ts}/{estado.get('original_url') or url}", "timestamp": ts, "fecha": _fecha_wayback(ts)}}
            if estado.get("status") == "error":
                raise ValueError(f"Wayback no pudo archivar la página: {estado.get('message') or estado.get('status_ext')}")
        raise ValueError("La Wayback Machine sigue procesando la captura; consulta de nuevo en unos minutos.")
    respuesta = sesion.get(f"https://web.archive.org/save/{url}", timeout=150, allow_redirects=False)
    if respuesta.status_code == 429:
        raise ValueError("La Wayback Machine limitó las solicitudes anónimas (HTTP 429). Reintenta en unos minutos "
                         "o define WAYBACK_ACCESS_KEY y WAYBACK_SECRET_KEY (claves gratuitas de archive.org/account/s3.php).")
    for cabecera in ("Location", "Content-Location"):
        m = WAYBACK_RE.search(respuesta.headers.get(cabecera, ""))
        if m:
            ts = m.group(1)
            return {"solicitado_at": solicitado.isoformat(), "url_objetivo": url, "modo": "Save Page Now anónimo",
                    "guardado": {"url": f"https://web.archive.org/web/{ts}/{m.group(2)}", "timestamp": ts, "fecha": _fecha_wayback(ts)}}
    # Sin cabecera de destino: se comprueba si apareció una copia reciente.
    consulta = wayback_consultar(url)
    existente = consulta.get("existente")
    if existente and (_now() - datetime.fromisoformat(existente["fecha"])).total_seconds() < 1800:
        return {"solicitado_at": solicitado.isoformat(), "url_objetivo": url, "modo": "Save Page Now anónimo", "guardado": existente}
    raise ValueError(f"La Wayback Machine respondió HTTP {respuesta.status_code} sin confirmar la captura. Reintenta más tarde.")


# ── Fuentes ───────────────────────────────────────────────────────────────────────────────────────────────────────────

def _publica(fuente):
    return {**fuente, "consultando": fuente["id"] in _consultando}


def listar():
    with _lock:
        config = cargar_config()
        alertas = cargar_alertas()
    nuevas = sum(1 for a in alertas if a.get("estado") == "nueva")
    hace_24h = time.time() - 86400
    resumen = {"prioridad": {p: 0 for p in PRIORIDADES}, "estado": {e: 0 for e in ESTADOS}, "fuente": {}, "ultimas_24h": 0}
    for alerta in alertas:
        estado = alerta.get("estado", "nueva")
        resumen["estado"][estado] = resumen["estado"].get(estado, 0) + 1
        if estado == "nueva":
            prioridad = (alerta.get("deteccion") or {}).get("prioridad", "baja")
            resumen["prioridad"][prioridad] = resumen["prioridad"].get(prioridad, 0) + 1
            por_fuente = resumen["fuente"].setdefault(alerta.get("fuente_id"), {p: 0 for p in PRIORIDADES})
            por_fuente[prioridad] = por_fuente.get(prioridad, 0) + 1
        try:
            if datetime.fromisoformat(alerta.get("detectado_at")).timestamp() >= hace_24h:
                resumen["ultimas_24h"] += 1
        except (TypeError, ValueError):
            pass
    return {"resumen": resumen,"fuentes": [_publica(f) for f in config["fuentes"]], "vigilancia": config["vigilancia"], "umbral": config["umbral"],
            "intervalos": INTERVALOS, "presets": {k: {"nombre": v["nombre"], "url": v["url"], "tipo": v["tipo"], "intervalo": v["intervalo"], "descripcion": v.get("descripcion", "")}
                        for k, v in PRESETS.items()},
            "nuevas": nuevas, "wayback_autenticado": bool(os.environ.get("WAYBACK_ACCESS_KEY") and os.environ.get("WAYBACK_SECRET_KEY"))}


def crear_fuente(payload):
    preset = PRESETS.get(str(payload.get("preset") or ""))
    datos = dict(preset) if preset else {}
    if not preset:
        tipo = payload.get("tipo")
        if tipo not in ("rss", "telegram"):
            raise ValueError("Tipo de fuente no válido: usa RSS o Telegram.")
        valor = str(payload.get("url") or "").strip()
        if tipo == "telegram":
            canal = normalizar_canal(valor)
            _, cuerpo, _, status, _ = ENTORNO.download(f"https://t.me/s/{canal}", 15, allowed_types=TIPOS_PAGINA)
            if status >= 400 or "tgme_widget_message" not in cuerpo.decode("utf-8", errors="replace"):
                raise ValueError(f"@{canal} no tiene vista pública en t.me/s/{canal}: es un canal privado o una cuenta de usuario. "
                                 "Solo se pueden vigilar canales públicos.")
            datos = {"tipo": "telegram", "url": f"https://t.me/s/{canal}", "canal": canal, "nombre": str(payload.get("nombre") or f"Telegram @{canal}")}
        else:
            datos = {"tipo": "rss", "url": ENTORNO.public_http_url(valor), "nombre": str(payload.get("nombre") or "").strip() or _host(valor)}
            selector = str(payload.get("resumen_selector") or "").strip()
            if selector:
                datos["resumen"] = {"titulo": str(payload.get("resumen_titulo") or "").strip().lower(), "selector": selector[:120]}
    try:
        intervalo = int(payload.get("intervalo") or datos.get("intervalo") or 3600)
    except (TypeError, ValueError) as exc:
        raise ValueError("Intervalo no válido.") from exc
    if intervalo not in INTERVALOS:
        raise ValueError("Elige un intervalo de la lista.")
    with _lock:
        config = cargar_config()
        existente = next((f for f in config["fuentes"] if f["url"] == datos["url"]), None)
        if existente:
            return _publica(existente)
        if len(config["fuentes"]) >= MAX_FUENTES:
            raise ValueError(f"Máximo {MAX_FUENTES} fuentes.")
        fuente = {"id": uuid.uuid4().hex[:12], "tipo": datos["tipo"], "nombre": datos["nombre"][:80], "url": datos["url"],
                  "canal": datos.get("canal"), "resumen": datos.get("resumen"), "intervalo": intervalo, "activa": True,
                  "captura_auto": bool(payload.get("captura_auto", True)), "creada_at": _now().isoformat(),
                  "proxima_ts": time.time(), "proxima_at": _now().isoformat(), "ultima_consulta_at": None, "ultimo_error": None, "ultimo_resultado": None}
        config["fuentes"].append(fuente)
        guardar_config(config)
    _wake.set()
    return _publica(fuente)


def actualizar_fuente(fuente_id, cambios):
    with _lock:
        config = cargar_config()
        fuente = next((f for f in config["fuentes"] if f["id"] == fuente_id), None)
        if not fuente:
            return None
        if "intervalo" in cambios:
            if int(cambios["intervalo"]) not in INTERVALOS:
                raise ValueError("Elige un intervalo de la lista.")
            fuente["intervalo"] = int(cambios["intervalo"])
        if "activa" in cambios:
            fuente["activa"] = bool(cambios["activa"])
            if fuente["activa"]:
                fuente["proxima_ts"] = time.time()
        if "captura_auto" in cambios:
            fuente["captura_auto"] = bool(cambios["captura_auto"])
        guardar_config(config)
    _wake.set()
    return _publica(fuente)


def eliminar_fuente(fuente_id):
    with _lock:
        config = cargar_config()
        restantes = [f for f in config["fuentes"] if f["id"] != fuente_id]
        if len(restantes) == len(config["fuentes"]):
            return False
        config["fuentes"] = restantes
        guardar_config(config)
    return True


def configurar_vigilancia(payload):
    with _lock:
        config = cargar_config()
        if "vigilancia" in payload:
            terminos = payload["vigilancia"]
            if isinstance(terminos, str):
                terminos = re.split(r"[\n,;]+", terminos)
            config["vigilancia"] = list(dict.fromkeys(t.strip()[:80] for t in terminos if t and t.strip()))[:200]
        if "umbral" in payload:
            if payload["umbral"] not in PRIORIDADES:
                raise ValueError("Umbral no válido.")
            config["umbral"] = payload["umbral"]
        guardar_config(config)
    return {"vigilancia": config["vigilancia"], "umbral": config["umbral"]}


# ── Consulta de una fuente ────────────────────────────────────────────────────────────────────────────────────────────

def _id_alerta(fuente_id, post_id):
    return hashlib.sha256(f"{fuente_id}\n{post_id}".encode("utf-8")).hexdigest()[:12]


def _entradas(fuente):
    """Lee la fuente y devuelve (entradas, página de la fuente para preservar)."""
    allowed = TIPOS_PAGINA if fuente["tipo"] == "telegram" else TIPOS_FEED
    final_url, cuerpo, content_type, status, cabeceras = ENTORNO.download(fuente["url"], 20, allowed_types=allowed)
    if status >= 400:
        raise ValueError(f"La fuente respondió HTTP {status}.")
    listado = {"url": final_url, "cuerpo": cuerpo, "content_type": content_type, "status": status, "cabeceras": cabeceras}
    if fuente["tipo"] == "telegram":
        if "tgme_widget_message" not in cuerpo.decode("utf-8", errors="replace"):
            raise ValueError("El canal no tiene vista pública (t.me/s/…): puede ser privado o una cuenta de usuario.")
        return leer_telegram(cuerpo, fuente["canal"]), listado
    entradas = leer_rss(cuerpo)
    host_fuente = _host(fuente["url"])
    resumen = fuente.get("resumen")
    expandidas = []
    for entrada in entradas:
        mismo_sitio = entrada.get("enlace") and _host(entrada["enlace"]) == host_fuente
        entrada["pagina"] = entrada["enlace"] if mismo_sitio else None
        if not mismo_sitio and entrada.get("enlace"):
            entrada["pagina_nota"] = "El enlace apunta fuera del sitio de la fuente; no se captura automáticamente."
        if resumen and mismo_sitio and resumen.get("titulo", "") in entrada["titulo"].lower():
            entrada["es_resumen"] = True
        expandidas.append(entrada)
    return expandidas, listado


def consultar_fuente(fuente_id):
    """Una consulta: lee la fuente, detecta, crea alertas nuevas y preserva sus páginas. Se ejecuta en segundo plano."""
    with _lock:
        if fuente_id in _consultando:
            return None
        config = cargar_config()
        fuente = next((f for f in config["fuentes"] if f["id"] == fuente_id), None)
        if not fuente:
            return None
        _consultando.add(fuente_id)
        vigilancia, umbral = config["vigilancia"], config["umbral"]
    resultado = {"at": _now().isoformat(), "entradas": 0, "nuevas": 0, "alertas": 0, "capturas": 0}
    error = None
    try:
        origen = ENTORNO.origen_consulta()
        entradas, listado = _entradas(fuente)
        with _lock:
            vistos_todos = _leer("vistos.json", {})
        vistos = set(vistos_todos.get(fuente_id, []))
        nuevas_entradas = []
        resumenes_vistos = set()
        for entrada in entradas:
            if entrada.get("es_resumen"):
                clave = f"resumen:{entrada['post_id']}"
                # El resumen del día puede ampliarse: se relee mientras es reciente; las tarjetas ya vistas se descartan.
                publicado = datetime.fromisoformat(entrada["fecha"]) if entrada.get("fecha") else None
                reciente = publicado and (_now() - publicado).total_seconds() < 36 * 3600
                if clave in vistos and not reciente:
                    continue
                resumenes_vistos.add(clave)
                try:
                    _, cuerpo_resumen, _, status_resumen, _ = ENTORNO.download(entrada["pagina"], 20, allowed_types=TIPOS_PAGINA)
                    if status_resumen < 400:
                        for tarjeta in leer_resumen(cuerpo_resumen, entrada["pagina"], fuente["resumen"]["selector"]):
                            tarjeta["fecha"] = entrada.get("fecha")
                            tarjeta["resumen_titulo"] = entrada["titulo"]
                            nuevas_entradas.append(tarjeta)
                except Exception as exc:
                    resumenes_vistos.discard(clave)
                    error = f"No se pudo leer el resumen «{entrada['titulo'][:60]}»: {str(exc)[:160]}"
                continue
            nuevas_entradas.append(entrada)
        resultado["entradas"] = len(nuevas_entradas)

        nuevas = []
        orden = {p: i for i, p in enumerate(PRIORIDADES)}
        for entrada in nuevas_entradas:
            if entrada["post_id"] in vistos:
                continue
            vistos.add(entrada["post_id"])
            resultado["nuevas"] += 1
            deteccion = detectar(entrada.get("texto", ""), entrada.get("titulo", ""), entrada.get("categorias", ()), vigilancia, entrada.get("enlaces", ()))
            if not deteccion["prioridad"] or orden[deteccion["prioridad"]] < orden[umbral]:
                continue
            enlaces = [{"url": u, "host": urlparse(u).hostname, "clase": clasificar_enlace(u), "visitado": False}
                       for u in entrada.get("enlaces", []) if u != entrada.get("enlace") and u != entrada.get("pagina")][:30]
            nuevas.append({
                "id": _id_alerta(fuente_id, entrada["post_id"]), "fuente_id": fuente_id, "fuente": fuente["nombre"], "fuente_tipo": fuente["tipo"],
                "fuente_url": fuente["url"], "post_id": entrada["post_id"], "enlace": entrada.get("enlace"), "titulo": entrada.get("titulo") or "",
                "texto": entrada.get("texto") or "", "etiqueta": entrada.get("etiqueta"), "resumen_titulo": entrada.get("resumen_titulo"),
                "categorias": entrada.get("categorias") or [], "fecha_publicacion": entrada.get("fecha"), "detectado_at": _now().isoformat(),
                "deteccion": deteccion, "enlaces_mencionados": enlaces, "estado": "nueva",
                "pagina": entrada.get("pagina"), "pagina_nota": entrada.get("pagina_nota"), "captura": None, "wayback": None, "monitor_id": None,
            })
        resultado["alertas"] = len(nuevas)

        if nuevas:
            # La página de la fuente prueba que la publicación figuraba en ella en ese momento.
            fuente_ev = ENTORNO.save_evidence(listado["url"], listado["cuerpo"], listado["content_type"], listado["status"], listado["cabeceras"], origen)
            listado_ref = {"url": listado["url"], "sha256": fuente_ev["sha256"], "evidence_file": f"data/osint_evidence/{fuente_ev['file']}", "at": fuente_ev["captured_at"]}
            cache = {}
            for alerta in sorted(nuevas, key=lambda a: -orden[a["deteccion"]["prioridad"]]):
                alerta["listado"] = listado_ref
                pagina = alerta.get("pagina")
                if not (fuente.get("captura_auto", True) and pagina):
                    continue
                if pagina not in cache:
                    if len(cache) >= MAX_CAPTURAS_POR_CONSULTA:
                        continue
                    if cache:
                        time.sleep(PAUSA_ENTRE_CAPTURAS)
                    cache[pagina] = capturar_pagina(pagina, origen, alerta.get("pagina_nota"))
                    resultado["capturas"] += 1
                alerta["captura"] = cache[pagina]
            with _lock:
                alertas = cargar_alertas()
                existentes = {a["id"] for a in alertas}
                alertas.extend(a for a in nuevas if a["id"] not in existentes)
                guardar_alertas(alertas)
        with _lock:
            vistos_todos = _leer("vistos.json", {})
            combinados = list(dict.fromkeys([*vistos_todos.get(fuente_id, []), *vistos, *resumenes_vistos]))
            vistos_todos[fuente_id] = combinados[-MAX_VISTOS:]
            _escribir("vistos.json", vistos_todos)
    except Exception as exc:
        error = str(exc)[:240]
    finally:
        with _lock:
            config = cargar_config()
            actual = next((f for f in config["fuentes"] if f["id"] == fuente_id), None)
            if actual:
                actual["ultima_consulta_at"] = _now().isoformat()
                actual["proxima_ts"] = time.time() + actual["intervalo"]
                actual["proxima_at"] = datetime.fromtimestamp(actual["proxima_ts"], timezone.utc).isoformat()
                actual["ultimo_error"] = error
                actual["ultimo_resultado"] = resultado
                guardar_config(config)
            _consultando.discard(fuente_id)
    return resultado


def consultar_en_segundo_plano(fuente_id):
    with _lock:
        if fuente_id in _consultando:
            return False
        if not any(f["id"] == fuente_id for f in cargar_config()["fuentes"]):
            return None
    threading.Thread(target=consultar_fuente, args=(fuente_id,), name=f"fugas-{fuente_id}", daemon=True).start()
    return True


def ciclo():
    """Programador en segundo plano: consulta cada fuente activa cuando le toca."""
    while True:
        try:
            with _lock:
                fuentes = [f for f in cargar_config()["fuentes"] if f.get("activa")]
            ahora = time.time()
            for fuente in fuentes:
                if fuente.get("proxima_ts", 0) <= ahora and fuente["id"] not in _consultando:
                    consultar_fuente(fuente["id"])
            with _lock:
                pendientes = [f.get("proxima_ts", 0) for f in cargar_config()["fuentes"] if f.get("activa")]
            espera = min(60, max(1, min(pendientes) - time.time())) if pendientes else 60
        except Exception as exc:
            print(f"Error en la vigilancia de fugas: {exc}")
            espera = 60
        _wake.wait(espera)
        _wake.clear()


# ── Alertas ───────────────────────────────────────────────────────────────────────────────────────────────────────────

def listar_alertas(filtros):
    with _lock:
        alertas = cargar_alertas()
    estado, prioridad, fuente = filtros.get("estado"), filtros.get("prioridad"), filtros.get("fuente")
    texto = (filtros.get("q") or "").lower().strip()
    salida = []
    for alerta in reversed(alertas):
        if estado and estado != "todas" and alerta.get("estado") != estado:
            continue
        if prioridad and alerta["deteccion"]["prioridad"] != prioridad:
            continue
        if fuente and alerta["fuente_id"] != fuente:
            continue
        if texto and texto not in f"{alerta.get('titulo')} {alerta.get('texto')} {alerta['deteccion'].get('victima') or ''}".lower():
            continue
        salida.append(alerta)
    rango = {p: i for i, p in enumerate(PRIORIDADES)}
    salida.sort(key=lambda a: (rango.get(a["deteccion"]["prioridad"], 0), a["detectado_at"]), reverse=True)
    return salida[:500]


def _modificar(alerta_id, cambio):
    with _lock:
        alertas = cargar_alertas()
        alerta = next((a for a in alertas if a["id"] == alerta_id), None)
        if not alerta:
            return None
        cambio(alerta)
        guardar_alertas(alertas)
        return alerta


def obtener(alerta_id):
    with _lock:
        return next((a for a in cargar_alertas() if a["id"] == alerta_id), None)


def cambiar_estado(alerta_id, estado):
    if estado not in ESTADOS:
        raise ValueError("Estado no válido.")
    return _modificar(alerta_id, lambda a: a.update({"estado": estado, "estado_at": _now().isoformat()}))


def recapturar(alerta_id):
    alerta = obtener(alerta_id)
    if not alerta:
        return None
    if not alerta.get("pagina"):
        raise ValueError(alerta.get("pagina_nota") or "Esta alerta no tiene una página de la fuente que se pueda capturar.")
    captura = capturar_pagina(alerta["pagina"], ENTORNO.origen_consulta(), alerta.get("pagina_nota"))
    def aplicar(a):
        if a.get("captura") and not a["captura"].get("error"):
            a.setdefault("capturas_previas", []).append(a["captura"])
        a["captura"] = captura
    return _modificar(alerta_id, aplicar)


def wayback(alerta_id, accion, objetivo):
    alerta = obtener(alerta_id)
    if not alerta:
        return None
    url = alerta.get("pagina") if objetivo == "pagina" else alerta.get("enlace")
    if objetivo == "pagina" and url and "?embed=1" in url:
        url = alerta.get("enlace")  # En Telegram se archiva el enlace canónico del post.
    if not url:
        raise ValueError("La alerta no tiene esa URL.")
    resultado = wayback_guardar(url) if accion == "guardar" else wayback_consultar(url)
    resultado["accion"] = accion

    def aplicar(a):
        a.setdefault("wayback_registros", []).append(resultado)
        a["wayback"] = resultado
    return _modificar(alerta_id, aplicar)


def registro_para_monitor(alerta, monitor_url):
    """Registro de línea de tiempo (tipo «fuga») que lleva la alerta y su preservación al informe pericial."""
    captura = alerta.get("captura") or {}
    guardados = [w for w in alerta.get("wayback_registros") or [] if w.get("guardado") or w.get("existente")]
    registro = {
        "at": _now().isoformat(), "tipo": "fuga", "url": monitor_url, "alerta_id": alerta["id"],
        "fuente": alerta["fuente"], "fuente_url": alerta["fuente_url"], "enlace": alerta.get("enlace"), "titulo": alerta.get("titulo"),
        "texto": (alerta.get("texto") or "")[:3000], "etiqueta": alerta.get("etiqueta"), "resumen_titulo": alerta.get("resumen_titulo"),
        "fecha_publicacion": alerta.get("fecha_publicacion"), "detectado_at": alerta["detectado_at"], "deteccion": alerta["deteccion"],
        "enlaces_mencionados": alerta.get("enlaces_mencionados") or [], "listado": alerta.get("listado"),
        "wayback": [{"url": (w.get("guardado") or w.get("existente"))["url"], "fecha": (w.get("guardado") or w.get("existente"))["fecha"],
                     "accion": w.get("accion"), "url_objetivo": w.get("url_objetivo")} for w in guardados],
        "origen": captura.get("origen"),
    }
    if captura and not captura.get("error"):
        registro.update({"status": captura.get("status"), "sha256": captura.get("sha256"), "bytes": captura.get("bytes"),
                         "evidence_file": captura.get("evidence_file"), "captura_url": captura.get("final_url") or captura.get("url"),
                         "captura_at": captura.get("at"), "warc": captura.get("warc"), "snapshot": captura.get("snapshot")})
    elif captura.get("error"):
        registro["captura_error"] = captura["error"]
    return registro


def marcar_monitor(alerta_id, monitor_id):
    return _modificar(alerta_id, lambda a: a.update({"monitor_id": monitor_id, "estado": "revisada" if a.get("estado") == "nueva" else a.get("estado")}))
