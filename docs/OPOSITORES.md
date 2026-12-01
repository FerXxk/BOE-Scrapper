# Funciones para opositores

[← Volver al README](../README.md)

Además de encontrar anuncios, el script los interpreta para responder tres preguntas: **en qué punto está cada proceso**, **qué tengo que hacer y antes de cuándo** y **si ha cambiado algo de lo que estudio**. Todo con reglas sobre el texto, sin IA.

## Fase del proceso

Cada resultado se clasifica en una fase, y el informe se agrupa en este orden:

| Fase | Qué significa |
|---|---|
| Plazo de solicitud abierto | Extracto en el BOE que abre el plazo para presentar solicitudes |
| Bases / convocatoria | Se publican las bases, normalmente en el BOP |
| Oferta de empleo público | Aviso temprano: habrá plazas, aún sin convocatoria |
| Admitidos y excluidos | Listas provisionales (plazo para reclamar) o definitivas |
| Tribunal / fecha de examen | Composición del tribunal, fecha y lugar de las pruebas |
| Resultados y aprobados | Calificaciones y personas que superan el proceso |
| Nombramientos | Nombramientos y tomas de posesión |
| Correcciones de errores | Rectificaciones de anuncios anteriores |
| Recursos judiciales | Recursos y emplazamientos sobre un proceso |
| Normativa y otros | Todo lo demás |

## Datos de cada resultado

- **Plazas, categoría y sistema de acceso:** por ejemplo, *8 plazas · Bombero/a-conductor/a · Acceso libre*.
  - **Varios grupos en un anuncio:** salen todos. La Oliva, por ejemplo: *5 Bombero/a-conductor/a (acceso libre) + 5 Cabo (promoción interna) + 1 Sargento (promoción interna)*.
  - **Rangos genéricos** (cabo, sargento, inspector…): solo cuentan si el fragmento es de bomberos. En un anuncio que mezcla policía local y bomberos, se queda con la parte de bomberos.
  - **Plaza que no es de bombero:** se muestra su nombre literal, para que se vea de un vistazo. Por ejemplo, un técnico de SIG en un anuncio que firma el jefe del servicio de incendios.
- **Fecha límite de solicitud:** se lee la frase "plazo de presentación de solicitudes…", no los plazos de recurso.
  - **Si el plazo cuenta desde la propia publicación** (como en los extractos del BOE), se calcula la fecha: días hábiles, sin sábados, domingos ni festivos nacionales.
  - **Si cuenta desde un extracto que aún no ha salido**, se indica tal cual: "15 días hábiles desde la publicación del extracto".
- **Fecha de examen**, si aparece en el texto: "el primer ejercicio se realizará el 12 de diciembre de 2026".

Arriba del informe hay tres cajas: **cambios en el temario**, **plazos de solicitud abiertos** (ordenados por fecha límite) y **próximos exámenes**.

> Las fechas límite son aproximadas: no descuentan festivos autonómicos ni locales. Compruébalas siempre en el boletín original.

## Ocultar lo que no sirve a quien se presenta desde fuera

Por defecto no salen en el informe principal los resultados de **promoción interna**, **libre designación** y **traslados o movilidad**. Van plegados al final ("Ocultados N resultados…"), por si quieres echarles un vistazo.

- Si un anuncio convoca varios grupos y alguno es de acceso libre, se muestra.
- Se configura con `OCULTAR_SISTEMAS`. Valores posibles: `"Promoción interna"`, `"Libre designación"`, `"Traslado / movilidad"`, `"Interinidad / bolsa"` y `"Acceso libre"`.
- Para verlo todo, deja la lista vacía o ejecuta con `--sin-ocultar`.

## Seguimiento de cada convocatoria

Una convocatoria es **un organismo más una categoría**, por ejemplo *Ayuntamiento de Toledo · Bombero/a-conductor/a*. Cada anuncio nuevo se añade a su convocatoria aunque salga otro día o en otro boletín, y la historia se guarda en `data/convocatorias.json`.

```text
Concello de Santiago de Compostela — Bombero/a-conductor/a
  02/11  Bases / convocatoria          (BOP A Coruña)
  24/11  Plazo de solicitud abierto    (BOE)  → solicitudes hasta el 23/12
  20/01  Admitidos y excluidos         (BOP A Coruña)
  Siguiente paso esperado: lista definitiva de admitidos / fecha del examen
```

_(Ejemplo de la prueba del seguimiento, con anuncios simulados. Galicia está excluida por defecto; se eligió porque mezcla "Concello" y "Ayuntamiento" en el mismo proceso.)_

- **En el informe del día:** la sección "Seguimiento de convocatorias" muestra las que han tenido novedades, con la línea de tiempo completa, la fase actual, el plazo y el examen si se conocen, y el **siguiente paso esperado**.
- **En `informes/convocatorias.html`:** todas las convocatorias en seguimiento. Las terminadas, con nombramientos, van al final.
- **Nombres equivalentes:** "Concello", "Ajuntament" y "Udala" cuentan como "Ayuntamiento", y "Bombero/a" y "Bombero/a-conductor/a" como la misma categoría. Así se juntan las bases del BOP con el extracto del BOE.
- **Qué no se sigue:** solo se siguen categorías de bombero y emergencias con un organismo reconocible. Los boletines completos y las páginas de sumario no entran, porque no se sabe de qué organismo son.

Se desactiva con `SEGUIMIENTO = False`.

## Aviso de cambios en el temario

En el examen se pregunta por la versión **vigente** de cada ley, normalmente a la fecha de la convocatoria. Si una ley de tu temario cambia, tienes que actualizar los apuntes.

En `TEMARIO` pones las leyes con su identificador del BOE, que es el que aparece en su dirección:

```python
# https://www.boe.es/buscar/act.php?id=BOE-A-2015-10565
{"id": "BOE-A-2015-10565", "nombre": "Ley 39/2015, del Procedimiento Administrativo Común"},
```

El script avisa de dos formas:

1. **El mismo día, en el BOE:** si sale una norma cuyo título modifica, deroga o refunde una ley de la lista. Los títulos que solo la citan, como un convenio "de conformidad con la Ley 40/2015", no cuentan.
2. **Con la legislación consolidada del BOE:** para cada ley, el BOE mantiene la lista de normas que la han modificado. El script guarda la lista conocida y avisa de las nuevas, con el artículo afectado. Por ejemplo: *"Ley 39/2015: SE AÑADE la disposición adicional 9, por Real Decreto-ley 6/2024"*. También avisa si una ley está **derogada**, con la norma que la deroga.

Cada aviso enlaza a la norma que cambia la ley y al **texto vigente**. La página `informes/temario.html` muestra el estado de todas las leyes: texto vigente, fecha de su versión consolidada y últimas modificaciones.

**La primera ejecución** solo guarda el estado de cada ley y avisa de las derogadas. Con la lista de ejemplo, ya en esa primera ejecución detectó dos derogadas que suelen aparecer en temarios de bomberos:

| Ley del temario | Situación |
|---|---|
| RD 2267/2004, seguridad contra incendios en establecimientos industriales | Derogado por el Real Decreto 164/2025 |
| RD 393/2007, Norma Básica de Autoprotección | Dejado sin efecto por la Orden INT/1068/2026 |

La lista que viene es un ejemplo. Cámbiala por el temario de tu convocatoria, que se publica en sus bases, y añade la normativa autonómica de emergencias de tu comunidad.
