# Red de leyes federales de México

**Borrador, no validado jurídicamente.** Dibuja en forma de ramas las leyes federales del sitio de la Cámara de Diputados y las conexiones que hay entre sus artículos: más de 300 leyes y 28,000 conexiones. El mapa muestra los totales del día.

**[Abrir el mapa en el navegador](https://andreness.github.io/red-leyes-federales-mexico/)**. También puedes descargar `mapa/red.html` y abrirlo con doble clic; así no necesita Internet ni instalar nada.

- **Rojo, comprobado en el texto:** se cita algo derogado, abrogado, invalidado o que no aparece. El texto dice de qué ley habla y dos lecturas del PDF coinciden.
- **Ámbar, por confirmar:** hay señales de un problema, pero falta algo. Incluye las 33 dudas del mapa a detalle de la Constitución y la Ley de Amparo.
- **Gris:** sin problemas encontrados.

«Comprobado» se refiere al texto, no a su efecto legal; eso lo decide un abogado. En la sección Problemas cada caso se puede confirmar, descartar o anotar. Las respuestas se guardan en el navegador y se pueden exportar.

**Se actualiza solo.** Después de la revisión diaria de la base, `scripts/mapa_diario.py` compara los textos, los nombres y las fechas de abrogación con los que usó el mapa. Si algo cambió, vuelve a unir todas las citas, las verifica con Lean y publica el mapa nuevo; si no, no hace nada. Arriba a la derecha el mapa dice si está al día. Las revisiones guardadas en el navegador se conservan aunque una reforma mueva el párrafo.

- **Se detiene y abre un aviso en Issues** si aparecen más de 30 problemas nuevos de una vez, si se pierde más de 2 % de las citas o si Lean rechaza algo. Mientras tanto sigue publicada la versión anterior. Si el cambio es correcto, se acepta desde **Actions → Base de leyes → Run workflow** escribiendo `MAPA`.
- **Una ley nueva** aparece en «Leyes nuevas, por clasificar» hasta que alguien le asigne una materia en `scripts/r7_mapa.py`.
- **No se actualizan solos** el mapa a detalle de la Constitución y la Ley de Amparo, porque sus casos se revisaron a mano, ni las copias descargadas.

**Límites:** solo el cuerpo de cada ley, sin transitorios ni jurisprudencia; las conexiones llegan hasta el artículo; no hay reglamentos ni leyes estatales; la agrupación por materias es propia, no oficial.

**Qué probó Lean en la red:** cada cita es literal, cada destino existe, cada problema en rojo apunta a algo marcado como derogado o ausente de la lista, y los totales son correctos. No prueba que los PDF se hayan leído bien ni que se haya entendido a qué ley se refiere cada frase.

Para rehacerla se necesita Python 3.12, Lean 4 y `pdftotext`. Los PDF de las leyes (unos 250 MB) no están en el repositorio; el primer comando los descarga del sitio de la Cámara de Diputados:

```powershell
python -X utf8 scripts/r1_catalogo.py
python ejecutar.py --red
```

**Corrección del 31 de diciembre de 2026.** La primera versión partía mal unos párrafos en los cambios de página, perdía unas 16,000 palabras (0.3 %) y confundía el destino de 158 citas. Uno de los casos en rojo era falso: el artículo 17 de la Ley de Obras Públicas sí cita una ley vigente. Ahora el mapa y la base usan el mismo lector, comprobado contra las versiones Word.

**Corrección del 1 de enero de 2027.** El lector guardaba transitorios como si fueran texto de un artículo en 17 leyes, y leía mal el número de dos artículos: el 74 de la Ley Federal de Presupuesto y Responsabilidad Hacendaria y el 890 de la Ley Federal del Trabajo. Del mapa salieron 13 casos en rojo que no debían estar (12 citas hechas en transitorios y una al artículo 74, que sí existe) y unas 270 conexiones. En la base, el caso más grave era el impuesto sobre servicios de interés público de 1968 (`LISIPL`): en lugar de sus siete artículos tenía los transitorios.

Si alguna ley se reformó desde el corte, el resultado puede cambiar. Los programas son `scripts/r1` a `r7` y los datos están en `datos/red/`.

---

# Base de leyes: qué cambió

**[Ver los cambios](https://andreness.github.io/red-leyes-federales-mexico/base/)**. Una revisión diaria compara las leyes federales con lo que publican la Cámara de Diputados y el Diario Oficial, y guarda cada artículo antes y después de su reforma. Corre a las 9:23 a. m. (hora del centro); si GitHub se la salta o queda incompleta, se intenta otra vez a las 11:47 y a las 15:47. El historial empieza el 3 de marzo de 2026, fecha de la última compilación completa que ofrece la Cámara.

- **Publicado en el DOF, texto pendiente:** el decreto ya salió, pero la Cámara aún no lo integra a la ley.
- **Texto actualizado:** la Cámara ya cambió su archivo; se muestra qué se quitó y qué se agregó.
- **Por revisar:** si algo no cuadra (un artículo desaparece sin constancia, cambian muchos sin nota de reforma o el archivo es más viejo), se conserva la copia anterior y se abre un aviso en Issues. Cuando una persona confirma que el texto es correcto, se publica desde **Actions → Base de leyes → Run workflow** con la clave de la ley.

**Límites:** no es un texto oficial. Los decretos pendientes se detectan sobre todo por su título: comparado con la relación de 2026 de la Cámara hasta el 18 de diciembre, el programa encontró 58 de 65 cambios; los demás aparecen cuando la Cámara actualiza la ley. Las sentencias de la Suprema Corte se señalan solo si el índice de la Cámara las advierte, sin analizar qué artículos afectan. No incluye reglamentos ni leyes estatales.

`base/supabase.sql` arma una copia en Postgres (Supabase) para buscar en todas las leyes y cruzar datos; se actualiza sola a partir de estos archivos.

### Doble lectura

`base/doble.py` compara todo con otra fuente oficial: las versiones Word que publica la Cámara, leídas con otro programa. El resultado está en `base/doble.json`:

- **Nombre y última reforma:** iguales en las 321 leyes.
- **Artículos:** 43,550 de 43,635 (99.8 %) coinciden letra por letra. Los otros 85 son tablas y fórmulas que cada archivo acomoda distinto, notas y títulos. No falta ningún artículo: el «2-A» de las dos leyes de ingresos que señala el reporte es un renglón de una tabla.
- **Fecha de reforma por artículo:** igual en todos los que la tienen.
- **Transitorios:** 3,485 de 3,540 bloques son idénticos; los otros 55 contienen tablas o notas que se leen en otro orden.

Esto descarta casi cualquier error de lectura, pero no un error que la Cámara haya puesto en los dos archivos. Necesita LibreOffice:

```bash
python base/doble.py
```

`base/paginas.py` hace otra comparación con [Blood Browser](https://github.com/context-dot-dev/blood-browser), que lee páginas en lote sin abrir un navegador: revisa el índice de la Cámara y los decretos pendientes del DOF. No forma parte de la revisión diaria porque es un programa nuevo y sin auditoría de seguridad; conviene usarlo solo con sitios oficiales.

```bash
npm install -g --ignore-scripts @context-dot-dev/blood-browser@0.1.14
```

```bash
python base/paginas.py
```

### Verla en Obsidian

`base/boveda.py` arma una bóveda con una nota por ley, enlazada con las que cita. Con `--articulos` agrega una nota por cada artículo que cita o es citado (unas 17,000):

```bash
python base/boveda.py boveda
```

Obsidian la dibuja en 2D. Para verla en 3D se instala el complemento de la comunidad «New 3D Graph»; los colores por materia ya van puestos.

Los datos están en `base/leyes/CLAVE.json` (texto vigente por artículo y transitorios), `base/cambios/` (antes y después) y `base/estado.json` (qué se revisó y cuándo). Para correrla se necesita Python 3.12 y `pdftotext` de Poppler:

```bash
python base/prueba.py
python base/actualizar.py
```

---

# Mapa de remisiones: Constitución y Ley de Amparo

**Borrador, no validado jurídicamente.** Reúne las citas entre la Constitución (CPEUM) y la Ley de Amparo (LAmp), comprueba con Lean 4 si cada destino existe y está vigente, y deja las dudas a disposición de abogados. Corte: 23 de diciembre de 2026.

## Usarlo

Abre `mapa/mapa.html` con doble clic. No necesita Internet ni instalar nada.

- **Mapa completo:** toca un artículo para leerlo y tócalo otra vez para abrir sus fracciones y párrafos.
- **Conexiones:** muestra quién cita al artículo elegido y a quién cita él.
- **Casos por revisar:** cada caso trae el texto literal, la historia que consta en la fuente, la pregunta, la consecuencia posible y una corrección posible.
- **Señalar una duda:** está debajo de cada cita, en las pestañas Texto y Citas.

## Revisar entre varias personas

1. Cada abogado escribe su nombre arriba, contesta los casos y elige «Guardar respuestas en archivo».
2. Quien coordina junta los archivos con «Reunir respuestas».
3. Dos respuestas iguales resuelven el caso. Si son distintas, decide una tercera persona.

Las respuestas se guardan solo en el navegador de cada quien hasta que se exportan. La página no enseña la opinión ajena antes de dar la propia, pero el archivo exportado se puede abrir y leer: conviene que cada persona lo mande solo a quien coordina.

## Repetir todo

```powershell
python ejecutar.py
```

Tarda unos cinco minutos. Con `--sin-dof` no consulta el Diario Oficial, y con `--sin-alterar` omite la prueba más lenta. Se necesita Python 3.12, Lean 4 y `pdftotext`.

## Qué está probado

Lean prueba que:

- los identificadores son únicos;
- cada fragmento aparece literal en su origen;
- cada destino marcado como existente existe;
- cada remisión tiene el estado que le corresponde según los datos.

**Lean no prueba** que la ley haya querido citar ese destino, que el programa haya encontrado todas las citas ni que el PDF oficial esté libre de errores.

## Límites conocidos

- Solo está el texto vigente. Los transitorios antiguos se comparan con el texto de hoy.
- No se sabe cuántas citas se omitieron: falta revisar a mano los 20 artículos de `revision/muestra.html`.
- De la muestra de 100 citas se revisaron 48, todas de la Constitución.
- Un párrafo citado por número puede existir y tratar ya de otro tema. Una regla avisa cuando se agregaron párrafos antes de él, pero no cubre fracciones, incisos ni transitorios.

## Carpetas

| Carpeta | Contenido |
|---|---|
| `fuentes/` | PDF oficiales sin modificar, con dirección, fecha y huella |
| `parametros/` | Reglas que se pueden cambiar sin tocar el programa |
| `scripts/` | Programas de cada etapa |
| `datos/` | Nodos, remisiones, clasificación y reportes |
| `lean/` | Definiciones y pruebas |
| `revision/` | Expedientes (`casos.json`) y muestra para revisar a mano |
| `mapa/` | La herramienta |
| `lib/` | Cytoscape.js 3.35.1 y su licencia |

## Créditos

El código es propio. El método se inspira en [alandaitch/auditoria-previsional](https://github.com/alandaitch/auditoria-previsional), sin copiar su código. El mapa se dibuja con [Cytoscape.js](https://js.cytoscape.org), de licencia MIT.
