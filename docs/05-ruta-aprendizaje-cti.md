# Ruta de aprendizaje en CTI

Seis módulos prácticos, del scraping básico a un informe pericial con evidencia preservada. Cada módulo indica qué herramienta del repositorio usar, qué practicar y qué entregar. Trabaja siempre sobre los sitios de práctica indicados o sobre objetivos para los que tengas autorización.

| Módulo | Tema | Herramienta | Duración orientativa |
|---|---|---|---|
| 1 | Fundamentos de scraping | `ejemplos_basicos.py`, `ejercicios_practicos.py` | 2 h |
| 2 | Recolección estructurada | `scraper_universal.py` | 2 h |
| 3 | OSINT de infraestructura | `osint_tools/osint_cli.py` | 3 h |
| 4 | Mapeo y evidencia web | F0R3nsic Web, pestaña «Mapa» | 3 h |
| 5 | Monitoreo y red forense | F0R3nsic Web, pestaña «Monitoreo» | 4 h |
| 6 | Vigilancia de fugas e informe | F0R3nsic Web, pestaña «Fugas» e informe pericial | 4 h |

---

## Módulo 1 · Fundamentos de scraping

**Objetivo:** entender cómo se estructura un documento HTML y cómo extraer datos con BeautifulSoup4.

- Lee [03-cheat-sheet-beautifulsoup.md](03-cheat-sheet-beautifulsoup.md).
- Ejecuta `python3 ejemplos_basicos.py` y resuelve `python3 ejercicios_practicos.py`.
- **Entrega:** un script que extraiga título, autor y etiquetas de `https://quotes.toscrape.com`.

## Módulo 2 · Recolección estructurada

**Objetivo:** recolectar de forma repetible y exportar a formatos de análisis.

```bash
python3 scraper_universal.py https://books.toscrape.com --selector article.product_pod --output libros.csv
```

- Ajusta el selector CSS y compara la salida en JSON y CSV.
- **Entrega:** un CSV limpio y una nota de qué datos se descartaron y por qué.

## Módulo 3 · OSINT de infraestructura

**Objetivo:** perfilar un dominio o una IP con fuentes públicas: WHOIS, DNS, cabeceras HTTP de seguridad, geolocalización y ASN.

```bash
python3 osint_tools/osint_cli.py ejemplo.com --output reporte.json
```

- Identifica el proveedor de correo (registro MX), el alojamiento (ASN) y las cabeceras de seguridad que faltan.
- **Entrega:** una ficha de infraestructura con cada dato y su fuente.

## Módulo 4 · Mapeo y evidencia web

**Objetivo:** mapear las relaciones de un sitio y preservar cada respuesta con hash.

```bash
venv/bin/python app.py      # abre http://127.0.0.1:8000
```

- Explora un sitio con profundidad 1 y luego 2, y observa cómo crece el grafo.
- Ubica en `data/osint_evidence/` una captura y verifica su hash: `shasum -a 256 <archivo>`.
- **Entrega:** el JSON exportado del análisis y la verificación de dos hashes.

## Módulo 5 · Monitoreo y red forense

**Objetivo:** seguir un sitio en el tiempo y documentar cambios de estado, contenido, DNS e infraestructura.

- Crea un monitor cada 15 minutos sobre un sitio de práctica.
- Lanza «DNS» y «Traza» y compara dos observaciones.
- Si el sitio bloquea las consultas automatizadas, incorpora una captura manual del analista.
- **Entrega:** la línea de tiempo exportada en CSV con al menos un cambio explicado.

## Módulo 6 · Vigilancia de fugas e informe pericial

**Objetivo:** vigilar fuentes abiertas de CTI, priorizar alertas y llevarlas a un informe con cadena de custodia.

1. En la pestaña **Fugas**, agrega las fuentes preconfiguradas. Para ampliar la cobertura, elige otras en el [catálogo de fuentes](catalogo_osint_ransomware_filtraciones.md) (columna «RSS disponible»).
2. Carga una lista de vigilancia de tu sector o país (por ejemplo `.ec`, `Ecuador` y los dominios de la organización que proteges).
3. Revisa las alertas por prioridad, abre la evidencia (HTML, WARC y snapshot) y consulta la Wayback Machine.
4. Lleva una alerta a monitoreo y emite el informe pericial.

- Aplica a la alerta los criterios de la sección 12 del catálogo: estado de verificación (`alegación`, `corroborado`, `confirmado`…) y nivel de confianza.
- **Entrega:** el informe pericial con la alerta incorporada, el WARC abierto en [ReplayWeb.page](https://replayweb.page) y una reflexión: ¿qué datos confirman la fuga y cuáles son solo afirmaciones del actor?

---

## Reglas del laboratorio

- **No se visitan ni se descargan** archivos, bases de datos, enlaces `.onion` ni servicios de descarga mencionados en las publicaciones. La herramienta los registra solo como texto, y así debe hacerse en la práctica.
- No se evaden controles de acceso (Cloudflare, inicio de sesión, CAPTCHA). Si un sitio bloquea, se documenta el bloqueo o se usa la captura manual.
- No se publican datos personales obtenidos de una fuga. El objetivo es detectar, preservar y notificar, no redistribuir.
