# Hasta ti

Juego de conducción 3D en el navegador (Three.js, WebGL 2). Hugo y Lola cruzan Sevilla al atardecer para encontrarse.

## Ejecutar
Necesita un servidor web local (no vale abrir el archivo con doble clic):

    python3 -m http.server 8000      # y abrir http://localhost:8000

## Publicar en GitHub Pages
Sube la carpeta a un repositorio, rama `main`. En Settings > Pages elige "GitHub Actions". El flujo `.github/workflows/pages.yml` hace el resto. No hay claves ni servicios de pago.

## Estructura
- `index.html`, `css/estilo.css`: interfaz
- `js/main.js`: estados, cámaras, cinemáticas, controles
- `js/mundo.js`: ciudad por sectores de 200 m · `js/texturas.js`: materiales procedurales
- `js/fisica.js`: ruta, corredor y dinámica del coche · `js/trafico.js`: tráfico, semáforos y peatones
- `js/cielo.js`, `js/gps.js`, `js/coches.js`, `js/personajes.js`, `js/portales.js`, `js/sonido.js`, `js/calidad.js`
- `data/mundo.json`: mapa ya procesado · `data/coche.json`: coche (GLB en base64; original en `data/coche.glb`)
- `data/p/`: paquetes por zonas con el suelo sacado de la ortofoto (color y pintura vial) y las fachadas rectificadas
- `tools/`: scripts con los que se generaron los datos (`prep.py` mapa, `suelo.py` ortofoto, `real.py` árboles y coches, `rectifica.py` fachadas). Necesitan los datos de origen (ortofoto, LiDAR y fotos), que no van en el paquete.

## Qué es real y qué es aproximado
| Elemento | Origen |
|---|---|
| Trazado, nombres, sentidos, carriles, semáforos y pasos | OpenStreetMap; comprobado encima de la ortofoto en las dos rutas |
| Asfalto, medianas, aceras, césped y pintura vial | Ortofoto PNOA a unos 20-25 cm por píxel. Se borraron coches, copas y sombras; la pintura bajo árboles y en unos 260 m con obras (Luis Uruñuela) es estimada |
| Planta de los edificios | Catastro |
| Altura de edificios | LiDAR del IGN donde hay dato; si no, número de plantas |
| Fachadas | Foto oficial del Catastro en unos 150 edificios junto a la ruta y color visto en foto en otros 93. Otros bloques sin foto útil heredan la del bloque fotografiado parecido más próximo. El resto, por año y uso |
| Plantas bajas | Aproximadas; 169 rótulos con nombre de OpenStreetMap |
| Árboles | Unos 14.300 detectados en ortofoto y LiDAR (posición, altura y copa) y unos 4.200 deducidos solo del LiDAR. Especie estimada salvo los censados |
| Coches aparcados | Unos 3.100 detectados en la ortofoto (posición, orientación y color aproximado) |
| Farolas, bancos, papeleras, contenedores | Modelo según fotos; colocación estimada |
| Pórticos de la A-92 | Posición de la ortofoto; textos aproximados |
| Portal Genaro Parladé, 8 | Coordenada del Catastro; torres con balcones curvos y valla según su foto |
| Portal Doctor Ítalo Cortella, 6 | Coordenada de Google Maps; el Catastro no asigna el número 6 a ese edificio |
| Relieve | Plano, salvo puentes; el puente de la A-92 no tiene rampa |
| Street View | No se ha usado: las condiciones de Google no permiten copiarlo ni derivar modelos de él |

## Pruebas (24-12-2026)
Con piloto automático y sin saltos: ambas rutas completas hasta la escena final, sin salir del corredor (Hugo 8,82 km, Lola 8,02 km). No probado en un iPhone físico.

## Licencias
- Mapa © colaboradores de OpenStreetMap, ODbL 1.0. Rutas: OSRM.
- Ortofoto PNOA y LiDAR-PNOA: CC BY 4.0 Instituto Geográfico Nacional (scne.es). Modificados.
- Edificios y fotos de fachada: Dirección General del Catastro, transformados.
- KartaView (CC BY-SA 4.0): solo referencia visual, no se incluye ninguna foto.
- Coche: "Car Concept", © 2024 Darmstadt Graphics Group GmbH, Eric Chadwick, CC BY 4.0. Modificado: optimizado, repintado, sin logotipos.
- Three.js: MIT. Hugo y Lola: ilustración del autor del proyecto.
