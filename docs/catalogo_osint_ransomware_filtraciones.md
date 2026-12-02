# Catálogo OSINT global: ransomware y filtraciones de información

**Objetivo:** identificar organizaciones que hayan sido mencionadas como
víctimas de ransomware, extorsión o filtraciones de información.

**Alcance:** global; fuentes públicas y gratuitas siempre que sea
posible.  
**Enfoque:** inteligencia de amenazas defensiva y OSINT. Las
publicaciones de grupos criminales deben tratarse como **afirmaciones no
verificadas** hasta que exista corroboración independiente.

> **Nota importante sobre cobertura y validación:** este inventario
> reúne 117 entradas, pero no equivale a 117 fuentes únicas e
> independientes. Incluye sitios, cuentas sociales, consultas de
> búsqueda, canales RSS, herramientas y algunas entradas repetidas. No
> se garantiza que todas las URL estén activas ni que cada servicio sea
> completamente gratuito. Las direcciones deben validarse antes de
> integrarlas en procesos automatizados. No es posible enumerar
> literalmente todas las fuentes públicas y privadas existentes.

## Integración con F0R3nsic Web

La columna **En F0R3nsic Web** indica cómo se usa cada entrada en la pestaña **Fugas** de la plataforma (comprobado en diciembre de 2026):

- **✅ Preconfigurada:** se agrega con un clic desde «Agregar fuente» o con «Agregar las N preconfiguradas».
- **RSS disponible:** tiene un feed que funciona; agrégalo como fuente «RSS / Atom» con la URL indicada.
- **⛔:** el sitio bloquea a los clientes automatizados. La herramienta no evade esas protecciones; usa la captura manual del analista.
- **Consulta manual:** búsquedas, redes que exigen sesión o recursos que no son un feed.
- **Vacío:** no tiene un feed público comprobado; consúltalo en el navegador.

## Índice

1.  [Rastreadores y sitios de
    víctimas](#1-rastreadores-y-sitios-de-víctimas)
2.  [X](#2-x)
3.  [Telegram](#3-telegram)
4.  [Reddit](#4-reddit)
5.  [Fuentes de brechas y
    exposición](#5-fuentes-de-brechas-y-exposición)
6.  [Organismos oficiales y CERT](#6-organismos-oficiales-y-cert)
7.  [Medios especializados y RSS](#7-medios-especializados-y-rss)
8.  [GitHub, datasets y colecciones
    CTI](#8-github-datasets-y-colecciones-cti)
9.  [Feeds de IOC y malware](#9-feeds-de-ioc-y-malware)
10. [Buscadores y alertas](#10-buscadores-y-alertas)
11. [Automatización y gestión de
    inteligencia](#11-automatización-y-gestión-de-inteligencia)
12. [Recomendaciones de uso y
    validación](#12-recomendaciones-de-uso-y-validación)

## 1. Rastreadores y sitios de víctimas

| # | Fuente | URL | En F0R3nsic Web |
|---:|---|---|---|
| 1 | Ransomware.live | <https://www.ransomware.live/> | ✅ Preconfigurada (RSS) |
| 2 | API de Ransomware.live | <https://api.ransomware.live/> | Cubierta por Ransomware.live |
| 3 | RansomLook | <https://www.ransomlook.io/> | RSS disponible (duplica Ransomware.live) |
| 4 | RansomFeed | <https://ransomfeed.it/> | ✅ Preconfigurada (RSS) |
| 5 | Cyber Threat Intelligence | <https://cyberthreatintelligence.net/> | ✅ Preconfigurada (RSS) |
| 6 | ThreatCluster — datasets | <https://threatcluster.io/datasets> |  |
| 7 | RansomPosts | <https://ransom.privtools.eu/> |  |
| 8 | Ransom Scope | <https://ransomscope.com/> |  |
| 9 | Ransomnews / Ransomtracker | <https://ransomnews.com/ransomtracker/> | ✅ Preconfigurada (RSS) |
| 10 | Comparitech — Ransomware Tracker | <https://www.comparitech.com/blog/information-security/ransomware-tracker/> |  |
| 11 | WatchGuard — Ransomware Tracker | <https://www.watchguard.com/wgrd-security-hub/ransomware-tracker> |  |
| 12 | eCrime.ch | <https://www.ecrime.ch/> |  |
| 13 | DarkFeed | <https://darkfeed.io/> | ✅ Vía Telegram @DarkfeedNews |
| 14 | Breach House | <https://breach.house/> |  |

## 2. X

Las siguientes consultas son puntos de partida; los resultados dependen
de la indexación, el acceso y los cambios de la plataforma.

| # | Fuente / consulta | URL | En F0R3nsic Web |
|---:|---|---|---|
| 15 | Búsqueda: ransomware leak | <https://x.com/search?q=ransomware%20leak> | Requiere sesión: consulta manual |
| 16 | Búsqueda: ransomware victim | <https://x.com/search?q=ransomware%20victim> | Requiere sesión: consulta manual |
| 17 | Búsqueda: data leak ransomware | <https://x.com/search?q=data%20leak%20ransomware> | Requiere sesión: consulta manual |
| 18 | Búsqueda: data exfiltration | <https://x.com/search?q=data%20exfiltration> | Requiere sesión: consulta manual |
| 19 | Búsqueda: cyber extortion | <https://x.com/search?q=cyber%20extortion> | Requiere sesión: consulta manual |
| 20 | Búsqueda: "data published" ransomware | <https://x.com/search?q=%22data%20published%22%20ransomware> | Requiere sesión: consulta manual |
| 21 | CISA | <https://x.com/CISAgov> | Requiere sesión: consulta manual |
| 22 | FBI | <https://x.com/FBI> | Requiere sesión: consulta manual |
| 23 | Europol | <https://x.com/Europol> | Requiere sesión: consulta manual |
| 24 | BleepingComputer | <https://x.com/BleepinComputer> | Requiere sesión: consulta manual |
| 25 | Krebs on Security | <https://x.com/krebsonsecurity> | Requiere sesión: consulta manual |
| 26 | The Record | <https://x.com/TheRecord_Media> | Requiere sesión: consulta manual |
| 27 | Malwarebytes | <https://x.com/Malwarebytes> | Requiere sesión: consulta manual |
| 28 | Unit 42 | <https://x.com/Unit42_Intel> | Requiere sesión: consulta manual |
| 29 | Cisco Talos | <https://x.com/CiscoTalos> | Requiere sesión: consulta manual |
| 30 | ESET Research | <https://x.com/ESETresearch> | Requiere sesión: consulta manual |

## 3. Telegram

Los directorios y las consultas permiten descubrir canales públicos. No
se debe asumir que un canal es auténtico por su nombre o logotipo.

| # | Fuente / consulta | URL | En F0R3nsic Web |
|---:|---|---|---|
| 31 | Telegram | <https://telegram.org/> |  |
| 32 | TGStat | <https://tgstat.com/> |  |
| 33 | Telemetr | <https://telemetr.io/> |  |
| 34 | Google: canales CTI en Telegram | <https://www.google.com/search?q=site%3At.me+cybersecurity+threat+intelligence> | Búsqueda: consulta manual |
| 35 | Google: brechas de datos en Telegram | <https://www.google.com/search?q=site%3At.me+data+breach+cybersecurity> | Búsqueda: consulta manual |
| 36 | Google: alertas CERT en Telegram | <https://www.google.com/search?q=site%3At.me+CERT+cybersecurity+alerts> | Búsqueda: consulta manual |
| 37 | Google: investigación ransomware en Telegram | <https://www.google.com/search?q=site%3At.me+ransomware+research> | Búsqueda: consulta manual |

## 4. Reddit

| # | Comunidad | URL | En F0R3nsic Web |
|---:|---|---|---|
| 38 | r/cybersecurity | <https://www.reddit.com/r/cybersecurity/> | Consulta manual |
| 39 | r/netsec | <https://www.reddit.com/r/netsec/> | Consulta manual |
| 40 | r/OSINT | <https://www.reddit.com/r/osint/> | Consulta manual |
| 41 | r/ransomware | <https://www.reddit.com/r/ransomware/> | Consulta manual |
| 42 | r/DataHoarder | <https://www.reddit.com/r/DataHoarder/> | Consulta manual |
| 43 | r/blueteamsec | <https://www.reddit.com/r/blueteamsec/> | Consulta manual |
| 44 | r/sysadmin | <https://www.reddit.com/r/sysadmin/> | Consulta manual |
| 45 | r/msp | <https://www.reddit.com/r/msp/> | Consulta manual |
| 46 | r/Malware | <https://www.reddit.com/r/Malware/> | Consulta manual |

## 5. Fuentes de brechas y exposición

Estas fuentes tienen alcances diferentes: algunas permiten comprobar
exposición de cuentas o dominios, otras ofrecen inteligencia comercial o
indexación. No todas identifican víctimas de ransomware directamente.

| # | Fuente | URL | En F0R3nsic Web |
|---:|---|---|---|
| 47 | Have I Been Pwned | <https://haveibeenpwned.com/> | ✅ Preconfigurada (RSS) |
| 48 | XposedOrNot | <https://www.xposedornot.com/> |  |
| 49 | Intelligence X | <https://intelx.io/> |  |
| 50 | Psbdmp | <https://psbdmp.ws/> |  |
| 51 | DataBreaches.net | <https://www.databreaches.net/> | ✅ Preconfigurada (RSS) |
| 52 | Mozilla Monitor | <https://monitor.mozilla.org/> |  |
| 53 | Hudson Rock — Threat Intelligence | <https://www.hudsonrock.com/threat-intelligence-cybercrime-tools> |  |
| 54 | Breach House (repetido; véase #14) | <https://breach.house/> |  |

## 6. Organismos oficiales y CERT

| # | Organismo / recurso | URL | En F0R3nsic Web |
|---:|---|---|---|
| 55 | CISA — StopRansomware | <https://www.cisa.gov/stopransomware> |  |
| 56 | CISA — Cybersecurity Advisories | <https://www.cisa.gov/news-events/cybersecurity-advisories> | RSS disponible: `/cybersecurity-advisories/all.xml` (avisos, no víctimas) |
| 57 | FBI — Cyber | <https://www.fbi.gov/investigate/cyber> |  |
| 58 | Europol | <https://www.europol.europa.eu/> |  |
| 59 | ENISA | <https://www.enisa.europa.eu/> |  |
| 60 | CERT-EU | <https://cert.europa.eu/> |  |
| 61 | UK NCSC | <https://www.ncsc.gov.uk/> | RSS disponible (avisos generales) |
| 62 | Australian Cyber Security Centre (ACSC) | <https://www.cyber.gov.au/> |  |
| 63 | JPCERT/CC | <https://www.jpcert.or.jp/english/> |  |
| 64 | BSI Alemania | <https://www.bsi.bund.de/> |  |
| 65 | NCSC Países Bajos | <https://www.ncsc.nl/> |  |
| 66 | INCIBE España | <https://www.incibe.es/> |  |
| 67 | ANSSI Francia | <https://cyber.gouv.fr/> |  |
| 68 | CERT.br Brasil | <https://www.cert.br/> | RSS disponible: `/rss/certbr-rss.xml` |
| 69 | CERT-In India | <https://www.cert-in.org.in/> |  |
| 70 | CCN-CERT España | <https://www.ccn-cert.cni.es/> | ⛔ Desafío de Cloudflare: no se lee de forma automática |

## 7. Medios especializados y RSS

| # | Medio / feed | URL | En F0R3nsic Web |
|---:|---|---|---|
| 71 | BleepingComputer | <https://www.bleepingcomputer.com/> | ⛔ Desafío de Cloudflare: no se lee de forma automática |
| 72 | BleepingComputer RSS | <https://www.bleepingcomputer.com/feed/> | ⛔ Desafío de Cloudflare: no se lee de forma automática |
| 73 | The Record | <https://therecord.media/> | ✅ Preconfigurada (RSS) |
| 74 | The Record RSS | <https://therecord.media/feed> | ✅ Preconfigurada (RSS) |
| 75 | Krebs on Security | <https://krebsonsecurity.com/> | ✅ Preconfigurada (RSS) |
| 76 | Krebs on Security RSS | <https://krebsonsecurity.com/feed/> | ✅ Preconfigurada (RSS) |
| 77 | SecurityWeek | <https://www.securityweek.com/> | ⛔ Responde 403 a clientes automatizados |
| 78 | SecurityWeek RSS | <https://www.securityweek.com/feed/> | ⛔ Responde 403 a clientes automatizados |
| 79 | Dark Reading | <https://www.darkreading.com/> | RSS disponible: `/rss.xml` |
| 80 | Dark Reading RSS | <https://www.darkreading.com/rss.xml> | RSS disponible: `/rss.xml` |
| 81 | Security Affairs | <https://www.securityaffairs.com/> | ✅ Preconfigurada (RSS, categoría Data Breach) |
| 82 | Infosecurity Magazine | <https://www.infosecurity-magazine.com/> | ✅ Preconfigurada (RSS) |
| 83 | Help Net Security | <https://www.helpnetsecurity.com/> | RSS disponible: `/feed/` |
| 84 | The Register — Security | <https://www.theregister.com/security/> | ✅ Preconfigurada (RSS) |
| 85 | CyberScoop | <https://www.cyberscoop.com/> | RSS disponible: `/feed/` |
| 86 | Schneier on Security | <https://www.schneier.com/> |  |
| 87 | WIRED — Security | <https://www.wired.com/category/security/> |  |

## 8. GitHub, datasets y colecciones CTI

| # | Fuente / recurso | URL | En F0R3nsic Web |
|---:|---|---|---|
| 88 | GitHub — tema ransomware | <https://github.com/topics/ransomware> |  |
| 89 | GitHub — tema threat intelligence | <https://github.com/topics/threat-intelligence> |  |
| 90 | GitHub — tema OSINT | <https://github.com/topics/osint> |  |
| 91 | Threat Intelligence Feeds | <https://github.com/kraloveckey/threat-intelligence-feeds> |  |
| 92 | ThreatCluster — datasets | <https://threatcluster.io/datasets> |  |
| 93 | Hugging Face — ThreatCluster ransomware leak site victims | <https://huggingface.co/datasets/threatcluster/ransomware-leak-site-victims> |  |
| 94 | MISP Feeds | <https://misp-project.org/feeds/> |  |
| 95 | Proyecto MISP | <https://www.misp-project.org/> |  |
| 96 | Threat Intelligence Academy — colección de fuentes | <https://www.threatintel.academy/resources/intelligence-and-threat-hunting-collection-sources/> |  |
| 97 | Threat Watch — fuentes | <https://threat.myanna.net/sources/> |  |
| 98 | CTI.FYI | <https://cti.fyi/> |  |
| 99 | Anomali | <https://www.anomali.com/> |  |

## 9. Feeds de IOC y malware

No son, por sí solos, listas de organizaciones víctimas. Son
complementarios para enriquecer investigaciones técnicas e identificar
infraestructura o indicadores relacionados.

| # | Fuente | URL | En F0R3nsic Web |
|---:|---|---|---|
| 100 | ThreatFox | <https://threatfox.abuse.ch/> |  |
| 101 | URLhaus | <https://urlhaus.abuse.ch/> |  |
| 102 | MalwareBazaar | <https://bazaar.abuse.ch/> |  |
| 103 | Feodo Tracker | <https://feodotracker.abuse.ch/> |  |
| 104 | VirusTotal | <https://www.virustotal.com/> |  |

## 10. Buscadores y alertas

| # | Fuente / consulta | URL | En F0R3nsic Web |
|---:|---|---|---|
| 105 | Google | <https://www.google.com/> | Búsqueda: consulta manual |
| 106 | Google News — ransomware y filtraciones | <https://news.google.com/search?q=ransomware%20data%20leak> | Búsqueda: consulta manual |
| 107 | Google Alerts | <https://www.google.com/alerts> | Búsqueda: consulta manual |
| 108 | Google: "data exfiltration" y organización | <https://www.google.com/search?q=%22data+exfiltration%22+organization> | Búsqueda: consulta manual |
| 109 | Google: "ransomware" y "victim" | <https://www.google.com/search?q=%22ransomware%22+%22victim%22> | Búsqueda: consulta manual |

## 11. Automatización y gestión de inteligencia

Estas son herramientas para construir y operar un flujo OSINT/CTI; no
son necesariamente fuentes de víctimas.

| # | Herramienta | URL | En F0R3nsic Web |
|---:|---|---|---|
| 110 | n8n | <https://n8n.io/> |  |
| 111 | Python | <https://www.python.org/> |  |
| 112 | PostgreSQL | <https://www.postgresql.org/> |  |
| 113 | Metabase | <https://www.metabase.com/> |  |
| 114 | OpenCTI | <https://www.opencti.io/> |  |
| 115 | MISP (repetido; véase #95) | <https://www.misp-project.org/> |  |
| 116 | Feedly | <https://feedly.com/> |  |
| 117 | Miniflux | <https://miniflux.app/> |  |

## 12. Recomendaciones de uso y validación

### Clasificar la evidencia

Para cada posible incidente, registrar como mínimo:

-   **Organización:** nombre normalizado y posibles alias.
-   **Fecha de publicación:** cuándo apareció la afirmación.
-   **Fecha del incidente:** si se conoce, separada de la fecha de
    publicación.
-   **Actor o grupo:** nombre tal como aparece en la fuente.
-   **Fuente primaria:** URL directa a la publicación original, cuando
    sea seguro y legal consultarla.
-   **Fuentes secundarias:** medios, CERT u otras fuentes
    independientes.
-   **Estado de verificación:** `alegación`, `corroborado`,
    `confirmado por la organización/autoridad`, `refutado` o
    `desconocido`.
-   **Sector y país:** solo cuando exista evidencia fiable.
-   **Confianza:** alta, media o baja, con una explicación.
-   **Última comprobación:** fecha en la que se revisó el registro.

### Corroborar antes de informar

1.  No considerar una publicación de un grupo criminal como
    confirmación.
2.  Buscar confirmación independiente en comunicados de la organización,
    autoridades, CERT o medios fiables.
3.  Distinguir entre incidente de ransomware, extorsión, acceso no
    autorizado y filtración de datos; no son sinónimos.
4.  Evitar contar varias publicaciones del mismo incidente como víctimas
    distintas.
5.  Conservar la URL y la fecha de observación para que la información
    sea auditable.
6.  Registrar correcciones y retirar o marcar afirmaciones que hayan
    sido refutadas.

### Límites éticos y legales

-   No descargar, comprar, almacenar ni redistribuir datos robados,
    documentos privados o credenciales.
-   No intentar acceder a portales criminales, cuentas o sistemas
    ajenos.
-   No contactar con actores criminales ni interactuar con ellos para
    obtener información.
-   Minimizar los datos personales y limitar el almacenamiento a
    metadatos necesarios para la investigación defensiva.
-   Respetar términos de servicio, legislación aplicable y políticas de
    retención.
-   Usar las fuentes para alerta temprana, evaluación de exposición,
    coordinación de respuesta y notificación responsable.

### Observaciones sobre calidad del inventario

-   Las entradas #14 y #54 son la misma fuente.
-   ThreatCluster aparece en #6 y #92.
-   MISP aparece en #94, #95 y #115 con distintas rutas o referencias.
-   Las entradas de X y medios pueden apuntar a la misma organización,
    pero son canales diferentes.
-   Las consultas de Google y X son búsquedas, no feeds estables ni
    bases de datos.
-   La URL de una API o página raíz no garantiza que exista
    documentación pública, acceso sin autenticación o un endpoint
    estable.
-   Antes de automatizar, comprobar manualmente disponibilidad,
    documentación, límites de uso, autenticación, licencia y frecuencia
    de actualización.

------------------------------------------------------------------------

**Fin del catálogo.**
