# ScrapingMLOpsEc · Framework abierto de CTI y OSINT

[![Licencia: MIT](https://img.shields.io/badge/Licencia-MIT-yellow.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.9%2B-blue?logo=python&logoColor=white)
![Versión](https://img.shields.io/badge/versi%C3%B3n-1.0.0-green)

Framework **gratuito y de código abierto** para aprender y practicar **inteligencia de amenazas (CTI)** y **OSINT** en español: desde extraer datos de una página hasta vigilar publicaciones sobre fugas de información y emitir un informe pericial con cadena de custodia.

Está pensado para estudiantes, analistas SOC, equipos de respuesta a incidentes y peritos informáticos que quieran capacitarse con herramientas reales que corren en su propio equipo.

---

## Qué incluye

| Componente | Para qué sirve |
|---|---|
| **F0R3nsic Web** (`app.py`) | Plataforma web local con cuatro áreas de trabajo (ver abajo). |
| **Mapa de relaciones** | Explora un sitio, dibuja sus enlaces y guarda cada respuesta como evidencia con SHA-256. |
| **Monitoreo** | Sigue una URL en el tiempo: estado HTTP, contenido, DNS, TLS, traza de red, snapshots y capturas manuales. |
| **Fugas** | Vigila fuentes abiertas de CTI (RSS y Telegram), detecta publicaciones sobre fugas, las prioriza con una lista de vigilancia y preserva la página en HTML, WARC y PNG. |
| **Informe pericial** | Genera el informe con línea de tiempo, inventario de evidencias, relacionamiento y declaración del perito (ISO/IEC 27037, RFC 3227). Análisis asistido por IA opcional. |
| `osint_tools/` | CLI de OSINT para dominios e IP (WHOIS, DNS, cabeceras de seguridad, geolocalización). |
| `scraper_universal.py` | Scraper de línea de comandos con exportación a JSON y CSV. |
| `ml_data_science/` | Preprocesamiento de datos para Machine Learning. |
| `docs/` | Tutoriales y la ruta de aprendizaje CTI. |

### Fuentes de fugas preconfiguradas

Dark Web Informer · Daily Dark Web · Ransomware.live · RansomFeed · RansomNews · Cyber Threat Intelligence · Have I Been Pwned · DataBreaches.net · Security Affairs · Hackread · Hackmanac · Infosecurity Magazine · Krebs on Security · The Register · The Record · WeLiveSecurity (ES) · Telegram @VECERTRadar · Telegram @DarkfeedNews.

El [catálogo de fuentes de ransomware y filtraciones](docs/catalogo_osint_ransomware_filtraciones.md) reúne 117 recursos más (rastreadores, CERT, medios, datasets, feeds de IOC) e indica cuáles están integrados.

Además puedes agregar cualquier feed RSS/Atom o canal público de Telegram.

---

## Inicio rápido

```bash
git clone https://github.com/CertAcademico/ScarpingMLOpsEc.git
cd ScarpingMLOpsEc

python3 -m venv venv
source venv/bin/activate             # Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium  # opcional: snapshots PNG

python app.py
```

Abre **http://127.0.0.1:8000**. La plataforma solo escucha en tu equipo, y todo lo que captura se guarda en `data/`, que nunca se sube al repositorio.

**Opcional:**
- El análisis asistido por IA requiere Python 3.10+ y la variable `ANTHROPIC_API_KEY`.
- Con `WAYBACK_ACCESS_KEY` y `WAYBACK_SECRET_KEY` (claves gratuitas de archive.org), el guardado en la Wayback Machine es más fiable.

---

## Ruta de aprendizaje

| # | Módulo | Documento |
|---|---|---|
| 0 | Instalación paso a paso | [docs/01-instalacion.md](docs/01-instalacion.md) |
| 1–3 | Scraping y OSINT por línea de comandos | [docs/02-herramientas-cli.md](docs/02-herramientas-cli.md) · [docs/03-cheat-sheet-beautifulsoup.md](docs/03-cheat-sheet-beautifulsoup.md) |
| 4–6 | Plataforma F0R3nsic Web: mapa, monitoreo, fugas e informe | [docs/04-plataforma-f0r3nsic-web.md](docs/04-plataforma-f0r3nsic-web.md) |
| ★ | Ruta CTI con ejercicios y entregables | [docs/05-ruta-aprendizaje-cti.md](docs/05-ruta-aprendizaje-cti.md) |
| 📚 | Catálogo de 117 fuentes de ransomware y filtraciones, con criterios de validación | [docs/catalogo_osint_ransomware_filtraciones.md](docs/catalogo_osint_ransomware_filtraciones.md) |

---

## Principios de diseño

- **Local y verificable:** cada respuesta se guarda con su SHA-256, fecha UTC y origen de la consulta. Los snapshots se generan sin conexión y sin JavaScript a partir del HTML capturado.
- **Sin tocar lo ilícito:** los archivos, bases de datos, enlaces `.onion` y servicios de descarga que mencione una publicación **nunca se visitan ni se descargan**. Solo se registran como texto, marcados «no visitado».
- **Sin evasión:** si un sitio bloquea (403, Cloudflare, inicio de sesión), se documenta el bloqueo y se ofrece la captura manual del analista. La herramienta no intenta eludir controles de acceso.
- **Explicable:** la detección de fugas usa reglas visibles (palabras clave con peso, volumen, categoría y lista de vigilancia), no una caja negra.

---

## Uso ético y legal

Este framework es para **formación y defensa**. Al usarlo te comprometes a:

- Investigar solo fuentes públicas u objetivos para los que tengas autorización.
- No descargar, redistribuir ni publicar datos personales procedentes de fugas.
- Respetar los términos de uso y el `robots.txt` de los sitios, y no hacer consultas masivas.
- Cumplir la legislación aplicable de protección de datos y delitos informáticos de tu país.

Los autores no se hacen responsables del uso indebido de la herramienta.

---

## Contribuir

Las contribuciones son bienvenidas: nuevas fuentes de CTI, reglas de detección, ejercicios o traducciones.

1. Haz un fork y crea una rama (`git checkout -b feat/mi-mejora`).
2. Explica en el pull request qué cambia y cómo lo probaste.
3. No incluyas datos de `data/`, credenciales ni datos personales.

Para reportar un problema o proponer una fuente, abre un *issue*.

---

## Licencia y autoría

Distribuido bajo la [licencia MIT](LICENSE): puedes usarlo, modificarlo y compartirlo libremente, conservando el aviso de autoría.

Creado por **CertAcademico** para la comunidad hispanohablante de ciberseguridad. Comunidad: **@RedCiberSeg** · [github.com/CertAcademico](https://github.com/CertAcademico)
