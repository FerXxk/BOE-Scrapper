# Boletines provinciales

[← Volver al README](../README.md)

El BOE solo publica un extracto de las convocatorias locales: las bases completas están en el **boletín oficial de la provincia** (BOP), o en el autonómico en las comunidades de una sola provincia. Cada uno tiene su propia web y ninguno comparte formato, así que cada boletín tiene su propio lector en [`fuentes_bop.py`](../fuentes_bop.py).

## Cobertura

Comprobado el 01/12/2026.

| | Boletines |
|---|---|
| Total | 52 (50 provincias más Ceuta y Melilla) |
| Excluidos por publicar en catalán | 4: Barcelona, Girona, Lleida, Tarragona |
| Se pueden leer | **44** |
| Se leen por defecto | **37**: `EXCLUIR_COMUNIDADES` deja fuera Galicia (4) y País Vasco (3) |
| No se pueden leer | 4 (ver abajo) |

## Cómo se lee cada uno

Los marcados con * son de Galicia o del País Vasco, excluidos por defecto.

| Cómo se lee | Boletines |
|---|---|
| Feed RSS/Atom por anuncio | Badajoz, Murcia, Valladolid, Bizkaia*, Ávila, Madrid (BOCM), Cantabria (solo oposiciones) |
| API de su web | Ourense*, Huelva, Cáceres (con el texto completo de cada anuncio), León (buscador AJAX) |
| Lista de anuncios en HTML, por fecha | Sevilla, Granada, Huesca, Córdoba, Jaén, Toledo, Salamanca, Soria, Burgos, Asturias, La Rioja, Gipuzkoa*, A Coruña*, Pontevedra*, Cuenca |
| Lista en HTML, por número de boletín | Navarra (los 3 últimos, para no perder los extraordinarios) |
| Lista en HTML, solo el último boletín | Teruel, Zamora, Álava*, Málaga, Castellón |
| Página de sumario completa | Cádiz, Zaragoza, Albacete, Lugo*, Las Palmas, Santa Cruz de Tenerife |
| Boletín completo en PDF | Valencia, Alicante (el número de boletín se deduce), Segovia, Ceuta, Palencia, Illes Balears |

**Hay que ejecutarlo a diario:** los boletines de "solo el último boletín" y las páginas de sumario sin fecha solo enseñan el número del día.

## Los que no se leen

| Boletín | Motivo |
|---|---|
| Almería | Toda la web responde con un sistema anti-bots (JavaScript y CAPTCHA) |
| Ciudad Real | Certificado TLS incompleto; no se desactiva la verificación |
| Guadalajara | Su feed pesa unos 50 MB y el cortafuegos bloquea la IP |
| Melilla | Los enlaces de su feed devuelven 404 |

Están documentados en `NO_LEIDOS`, en `fuentes_bop.py`.

## Particularidades

- **Málaga:** los anuncios están detrás de Cloudflare. Solo se busca en el resumen de su portada; los enlaces funcionan en el navegador.
- **Ceuta:** si un día salen un boletín ordinario y uno extraordinario, solo se lee el primero de la lista.
- **Alicante:** el portal bloquea los scripts, pero el PDF completo es público. Su dirección lleva el número de boletín, que se estima por los días laborables del año y se comprueba.
- **Navarra:** no se abren los textos de los anuncios. El título ya es el oficial completo y su servidor a veces tarda más de un minuto por anuncio.
- **Boletines completos y páginas de sumario:** el resultado enlaza al boletín entero, no al anuncio concreto.
- **PDF escaneados:** si un boletín publica PDF sin texto, no se puede buscar dentro.

## Añadir un boletín

Si un boletín tiene una página con la lista de anuncios de cada día, suele bastar con una entrada en `FUENTES_BOP`, con la URL y unos selectores CSS. Por ejemplo, Toledo:

```python
{
    "provincia": "Toledo",
    "boletin": "BOP Toledo",
    "tipo": "html",
    "url": "https://bop.diputoledo.es/webEbop/ebopResumen.jsp?publication_date={0:%d/%m/%Y}&publication_date_to={0:%d/%m/%Y}",
    "item": "div.announce",                              # cada anuncio
    "titulo": "li:-soup-contains('Resumen/Asunto')",     # dónde está el título
    "enlace": "a[href^=DocGet]",                         # enlace al PDF
},
```

`{0:%d/%m/%Y}` se sustituye por cada fecha del periodo. Prueba la entrada con `--solo-bop --no-guardar -v`.

### Tipos de lector

| `tipo` | Para qué web |
|---|---|
| `anuncios` | Feed RSS/Atom con un elemento por anuncio |
| `boletin` | Feed con un elemento por boletín: se abren sus PDF |
| `html` | Página con la lista de anuncios (selectores CSS) |
| `json` | API JSON con la lista de anuncios |
| `pdf_dia` | Un PDF con el boletín completo de cada día |
| `pdf_numerado` | PDF completo cuya dirección lleva el número de boletín |
| `saga` | Buscador AJAX de la plataforma SAGA (León) |
| `ourense` | API propia del BOP de Ourense |

Las opciones de cada tipo están explicadas al principio de `fuentes_bop.py`. Las del lector HTML (`seguir`, `ultimo`, `pagina_entera`, `abrir_pdf`…) están en la función `_leer_html` de [`buscador/bop.py`](../buscador/bop.py).
