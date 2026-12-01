# Configuración

[← Volver al README](../README.md)

Todo se ajusta en [`config.py`](../config.py), que se puede editar con el Bloc de notas. Los cambios se aplican la siguiente vez que ejecutes el script (ver [Cambiar la configuración](INSTALACION.md#cambiar-la-configuración)). Si usas Docker, tienes que reconstruir la imagen o montar el archivo.

## Resumen de opciones

### Búsqueda

| Opción | Por defecto | Para qué sirve |
|---|---|---|
| `TEMA` | `"Bomberos"` | Nombre del tema, para el título y el nombre de los informes |
| `DIAS` | `3` | Cuántos días hacia atrás revisar |
| `PALABRAS_TITULO` | ejemplo de bomberos | Se buscan en títulos y resúmenes |
| `PALABRAS_TEXTO` | ejemplo de bomberos | Se buscan en el texto completo de los anuncios con título genérico. Conviene que sean más concretas |
| `EXCLUIR` | contratos de suministro y mantenimiento | Palabras que descartan un resultado |

### BOE

| Opción | Por defecto | Para qué sirve |
|---|---|---|
| `LEER_BOE` | `True` | Leer el BOE |
| `SECCIONES_BOE` | `["1", "2B", "3"]` | `1` disposiciones generales, `2A` nombramientos, `2B` oposiciones, `3` otras disposiciones, `5A`/`5B` anuncios |
| `BOE_DEPARTAMENTOS_TEXTO_COMPLETO` | administración local, comunidades y ciudades | En la sección 2B, departamentos cuyo texto se abre siempre |

### Boletines provinciales

| Opción | Por defecto | Para qué sirve |
|---|---|---|
| `LEER_BOP` | `True` | Leer los boletines provinciales |
| `COMUNIDADES` | `[]` (todas) | Limitar a ciertas comunidades autónomas |
| `PROVINCIAS` | `[]` (todas) | Limitar a ciertas provincias; se suma a `COMUNIDADES` |
| `EXCLUIR_COMUNIDADES` | `["Galicia", "País Vasco"]` | Comunidades que no se leen nunca |
| `BOP_LEER_TEXTO` | `True` | Abrir el texto de los anuncios dudosos. Encuentra más, pero tarda más |

### Funciones para opositores

| Opción | Por defecto | Para qué sirve |
|---|---|---|
| `OCULTAR_SISTEMAS` | promoción interna, libre designación, traslados | Sistemas de acceso que no salen en el informe principal |
| `SEGUIMIENTO` | `True` | Agrupar los anuncios de cada convocatoria en una línea de tiempo |
| `AVISO_TEMARIO` | `True` | Avisar de cambios en las leyes del temario |
| `TEMARIO` | 16 leyes de ejemplo para bomberos | Leyes del temario, con su id del BOE |

Las tres se explican en [Funciones para opositores](OPOSITORES.md).

### Salida y red

| Opción | Por defecto | Para qué sirve |
|---|---|---|
| `CARPETA_INFORMES` | `"informes"` | Dónde se guardan los informes |
| `ARCHIVO_VISTOS` | `"data/vistos.json"` | Lo ya avisado |
| `ARCHIVO_SEGUIMIENTO` | `"data/convocatorias.json"` | Historia de las convocatorias |
| `ARCHIVO_TEMARIO` | `"data/temario.json"` | Estado del temario |
| `TIMEOUT` | `30` | Segundos máximos por petición |
| `PAUSA_ENTRE_DESCARGAS` | `0.3` | Pausa entre descargas, para no saturar los servidores |

## Palabras clave

Las palabras son **expresiones regulares** de Python. No distinguen mayúsculas ni tildes: `extincion` encuentra *Extinción*.

```python
PALABRAS_TITULO = [
    r"(?<![a-z])bombe(r|ir)",   # bombero, bombera, bomberos y, en gallego, bombeiro
    r"extincion de incendios",
    r"salvamento",
    r"servicios? de emergencias?",   # servicio, servicios, emergencia, emergencias
]
```

- `PALABRAS_TITULO` se busca en títulos y resúmenes, que son cortos: puede ser amplia.
- `PALABRAS_TEXTO` se busca dentro de textos largos: mejor que sea concreta, o saldrán anuncios que solo mencionan el tema de pasada.
- `EXCLUIR` quita falsos positivos. Por ejemplo, `r"suministro de"` evita los contratos de suministro de material contra incendios.

## Zona geográfica

```python
COMUNIDADES = ["Andalucía", "Extremadura"]   # todas sus provincias
PROVINCIAS = ["Toledo", "Madrid"]            # y además estas
EXCLUIR_COMUNIDADES = ["Galicia", "País Vasco"]
```

- Las listas `COMUNIDADES` y `PROVINCIAS` se suman. Si las dos están vacías, se leen todas.
- **Nombres:** mayúsculas, tildes y guiones dan igual, y se admiten nombres alternativos ("Euskadi", "Comunidad Valenciana", "Baleares", "Vizcaya", "La Coruña"…). Si escribes uno que no existe, el script avisa y enseña los válidos.
- **El BOE no se filtra** con `COMUNIDADES` y `PROVINCIAS`: es nacional y se lee entero.
- **`EXCLUIR_COMUNIDADES`** afecta a los BOP y también a los anuncios del BOE cuyo título delata un organismo de esas comunidades, como "Ayuntamiento de Narón (A Coruña)" o "Xunta de Galicia".

**Por qué se excluyen Galicia y el País Vasco:** en sus oposiciones se suele exigir o puntuar el gallego o el euskera. Navarra sí se lee, porque su boletín se publica en castellano. Los boletines de Cataluña no están en `fuentes_bop.py`. Si te interesa alguna de estas comunidades, quítala de la lista.

La lista de comunidades y sus provincias está en `COMUNIDADES`, en [`fuentes_bop.py`](../fuentes_bop.py).

## Ejemplos para otros temas

**Policía local:**

```python
TEMA = "Policía local"
PALABRAS_TITULO = [r"polic[ií]a local", r"agentes? de (la )?polic[ií]a"]
PALABRAS_TEXTO = [r"polic[ií]a local"]
```

**Normativa de autoconsumo eléctrico** (solo BOE, sin boletines provinciales):

```python
TEMA = "Autoconsumo"
SECCIONES_BOE = ["1", "3"]
PALABRAS_TITULO = [r"autoconsumo", r"fotovoltaic", r"comunidades? energ[eé]ticas?"]
LEER_BOP = False
AVISO_TEMARIO = False
```

En otros temas, revisa también `TEMARIO`: la lista que viene es de bomberos.
