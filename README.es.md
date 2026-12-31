# practice-exam-playwright-scraper

[English](README.md)

![python 3.14](https://img.shields.io/badge/python-3.14-blue)
![license MIT](https://img.shields.io/badge/license-MIT-green)
![ruff](https://img.shields.io/badge/lint-ruff-261230)
![mypy strict](https://img.shields.io/badge/types-mypy%20strict-2a6db2)
![tests 447 passed](https://img.shields.io/badge/tests-447%20passed-brightgreen)

Un bot que **aprende** un examen de práctica. Hace un intento, lee la corrección, recuerda lo aprendido en una API HTTP pequeña y lo usa en el siguiente intento hasta sacar la nota perfecta. Python 3.14, DDD táctico, arquitectura hexagonal, CQRS explícito en la API, Playwright, FastAPI, AWS Lambda y DynamoDB (con SAM), Terraform, GitHub Actions.

![Un bot hace un examen de práctica en un navegador real, saca 40%, guarda en una API lo que le enseñó la retroalimentación y en el intento 2 saca 100%](docs/media/demo.gif)

*Intento 1: 40%. Las respuestas aprendidas se guardan en la API. Intento 2: 100%. Derivado de una grabación completa, sin cortes, hecha con Playwright sobre un examen de ejemplo inventado; [cómo reeditarlo](docs/showcase/re-editing-the-gif.md).*

## Cómo aprende

- **Adivina.** Si no sabe nada de una pregunta, la política de respuesta elige con un `Guesser` (la primera opción, o aleatorio con semilla).
- **Lee la corrección.** El sitio corrige el intento terminado y da un veredicto por cada opción elegida.
- **Convierte la corrección en hechos.** Cada veredicto es un `Fact` (esta opción es correcta o incorrecta). Si una pregunta salió completamente bien, también sabe que todas las opciones que no eligió son incorrectas.
- **Guarda solo lo nuevo.** `ExamKnowledge.learn` devuelve únicamente los hechos que cambiaron, así que guardar es idempotente: repetir un examen ya aprendido no guarda nada.
- **Lo usa la próxima vez.** `KnowledgeFirst` elige las opciones que sabe correctas, descarta las que sabe incorrectas y adivina solo entre el resto. Repite hasta la nota perfecta o hasta el límite de intentos (`--attempts`, 5 por defecto). Cada intento con dudas añade al menos un veredicto, así que termina.

```text
$ uv run exam-bot run --exam 1 --site simulated
attempt 1: 2/5 (40%) · 8 new answers stored
attempt 2: 5/5 (100%) · 6 new answers stored
mastered exam 1 in 2 attempts
```

## Qué hay aquí

| Parte | Qué es | Dónde |
| --- | --- | --- |
| **Bot** | El caso de uso de aprendizaje (`LearnExam` sobre `PlayAttempt`), un dominio de DDD táctico, tres puntos de enchufe y un registro que elige adaptadores por nombre. | [`packages/bot`](packages/bot) |
| **API de preguntas** | FastAPI con lados de escritura y lectura explícitos. Guarda en DynamoDB o en memoria. Corre en AWS Lambda (Mangum) o en local. | [`packages/api`](packages/api) |
| **Sitio de ejemplo** | Un sitio de examen inventado que corrige un intento y muestra la corrección, servido en local. Un sitio simulado en Python puro no necesita navegador. | [`packages/bot/src/exam_bot/sample_site`](packages/bot/src/exam_bot/sample_site) |
| **Pruebas** | Unitarias, suites de contrato para cada punto de enchufe, la regla de dependencias y pruebas de extremo a extremo con navegador real. | [`packages/*/tests`](packages), [`tests`](tests) |
| **Infraestructura** | Terraform para un host EC2 con Docker, cerrado por defecto; plantilla SAM para la API. | [`infra`](infra), [`packages/api/template.yaml`](packages/api/template.yaml) |
| **Pipelines** | CI (lint, tipos, pruebas, comprobaciones de Terraform, build y ejecución de la imagen Docker); plan opcional en HCP Terraform; despliegues manuales e inertes. | [`.github/workflows`](.github/workflows) |
| **Decisiones** | 16 ADR, 9 especificaciones con trazabilidad y las notas de arquitectura. | [`docs/adr`](docs/adr), [`docs/specs`](docs/specs), [`docs/architecture`](docs/architecture) |

¿Eres nuevo aquí? Lee la [guía de lectura](docs/reading-guide/README.es.md): diez minutos, una petición seguida de punta a punta y preguntas probables con respuestas cortas y honestas.

## Arquitectura

Dos contextos delimitados que nunca importan el código del otro. Se encuentran por HTTP.

```mermaid
flowchart LR
    subgraph bot["Contexto del bot (packages/bot)"]
        CLI["CLI / API del bot"] --> REG["plugins.py<br/>registro por nombre"]
        REG --> UC["LearnExam"]
        UC --> PA["PlayAttempt"]
        PA --> SITE(["ExamSite (puerto)"])
        PA --> POL(["AnsweringPolicy (puerto)"])
        UC --> STORE(["AnswerStore (puerto)"])
        UC --> DOM["dominio: Attempt, ExamKnowledge, Fact"]
        SITE --> SS["ConfiguredSiteAdapter<br/>Playwright + un archivo del sitio"]
        SITE -.-> SIM["SimulatedSite"]
        STORE --> HS["HttpAnswerStore<br/>capa anticorrupción"]
        STORE -.-> MF["almacenes memory / file"]
    end
    SS -- maneja --> EXAM[("sitio de examen<br/>de ejemplo inventado")]
    HS -- "POST /search/contains, PUT /batch" --> HTTP
    subgraph api["Contexto de la API de preguntas (packages/api)"]
        HTTP["adaptador HTTP<br/>FastAPI"] --> CMD["lado de escritura<br/>command handlers"]
        HTTP --> QRY["lado de lectura<br/>query handlers"]
        CMD --> W(["AnswerWriter (puerto)"])
        QRY --> R(["AnswerReader (puerto)"])
        W --> DDB[("DynamoDB")]
        R --> DDB
        W -.-> MEM[("almacén en memoria")]
        R -.-> MEM
    end
```

Las cajas redondeadas son puertos. Los puntos de enchufe son `ExamSite`, `AnswerStore` y `AnsweringPolicy`. Las líneas discontinuas son adaptadores para ejecuciones locales y pruebas. Mira el [mapa de contextos](docs/architecture/context-map.md) y la [visión general de la arquitectura](docs/architecture/README.md).

## Enchúfalo

El sitio, el almacén y la estrategia se eligen por nombre, desde la línea de comandos o en código (`exam_bot.plugins`):

| Opción | Valores | Por defecto |
| --- | --- | --- |
| `--site` | `simulated` (Python puro, sin navegador), `sample` (navegador real sobre el sitio de ejemplo inventado, requiere `--site-url` o `--serve-sample`), `configured` (navegador real sobre un sitio descrito por un archivo TOML, requiere `--site-config`) | `sample` |
| `--store` | `memory`, `file` (`--store-path`), `http` (`--api-url`) | `memory` |
| `--strategy` | `learning`, `guess-only` (el bot sin aprendizaje) | `learning` |
| `--guesser` | `first`, `random` (`--seed`) | `first` |

Para añadir un adaptador: escríbelo, haz que pase la suite de contrato correspondiente de `exam_bot.testing.contracts` y añade una línea al registro. Paso a paso: [docs/architecture/plugging.md](docs/architecture/plugging.md).

Un sitio con la forma habitual de un examen de práctica no necesita adaptador: `--site configured` lo maneja desde un archivo TOML (direcciones, selectores, pasos de inicio y de fin, cómo marca cada opción la página de resultados). El sitio de ejemplo es también uno de esos archivos. Las claves están en [docs/architecture/configured-site.md](docs/architecture/configured-site.md) ([ADR-0016](docs/adr/0016-configurable-site-connector.md)). **Tú eres responsable de tener permiso para automatizar cualquier sitio que describas**; este repositorio no incluye configuración de ningún sitio real.

## Pruébalo

Necesita [uv](https://docs.astral.sh/uv/). Los tres primeros comandos no necesitan navegador.

```bash
uv sync --all-packages

# aprende el examen simulado: 40% y luego 100%
uv run exam-bot run --exam 1 --site simulated

# lo mismo sin aprender: se queda en 40% y no guarda nada nuevo
uv run exam-bot run --exam 1 --site simulated --strategy guess-only --attempts 2

# conserva lo aprendido en un archivo entre ejecuciones
uv run exam-bot run --exam 1 --site simulated --store file --store-path knowledge.json

# un navegador real contra el sitio de ejemplo inventado (necesita Chrome, o `uv run playwright install chromium`)
EXAM_BOT_BROWSER_CHANNEL=chrome uv run exam-bot run --exam 1 --serve-sample

# el mismo sitio, descrito por un archivo (el conector lee direcciones y selectores de él)
EXAM_BOT_BROWSER_CHANNEL=chrome uv run exam-bot run --exam 1 --serve-sample \
  --site configured --site-config packages/bot/src/exam_bot/sample_site/site.toml

# guarda las respuestas en una API que corre en local
uv run uvicorn exam_api.entrypoints.local:app --port 8000          # terminal 1
uv run exam-bot run --exam 1 --site simulated --store http --api-url http://127.0.0.1:8000   # terminal 2
curl http://127.0.0.1:8000/api/v1/questions/                        # la clave de respuestas guardada
```

## Estándares y dónde verlos

| Práctica | Cómo se aplica aquí | Mira |
| --- | --- | --- |
| **DDD (táctico)** | Solo donde el dominio tiene invariantes: agregados `Attempt` y `ExamKnowledge`, objetos de valor, un evento de dominio, políticas. No se aplica a los registros planos de la API. | [tactical-ddd](docs/architecture/tactical-ddd.md), [ADR-0012](docs/adr/0012-tactical-ddd-where-the-learning-domain-holds-invariants.md) |
| **CQRS** | La API tiene lados de escritura y lectura explícitos con sus propios puertos, y una prueba de que nunca se importan entre sí. | [ADR-0013](docs/adr/0013-explicit-command-and-query-sides-in-the-api.md), [`packages/api/src/exam_api/application`](packages/api/src/exam_api/application) |
| **Hexagonal** | El dominio y la aplicación no importan navegador, HTTP ni framework web; los adaptadores implementan puertos. | [ADR-0001](docs/adr/0001-hexagonal-architecture.md), [ADR-0005](docs/adr/0005-site-adapter-port-in-the-bot.md) |
| **SDD** | Una especificación por funcionalidad en Dado/Cuando/Entonces, cada fila ligada a una prueba. | [`docs/specs`](docs/specs), [trazabilidad](docs/architecture/traceability.md) |
| **ADR** | Decisiones con su coste, incluidos los patrones que se descartaron a propósito. | [`docs/adr`](docs/adr) |
| **TDD** | Los cambios de comportamiento se escribieron primero como prueba; las suites de contrato obligan a un adaptador nuevo a demostrarse. | [`packages/bot/src/exam_bot/testing`](packages/bot/src/exam_bot/testing), [especificación 008](docs/specs/008-plug-points.md) |

## Controles de calidad

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy packages/api/src packages/api/tests packages/bot/src packages/bot/tests tests
uv run lint-imports                                              # la regla de dependencias: 7 contratos
EXAM_BOT_BROWSER_CHANNEL=chrome uv run pytest packages tests -q  # 447 passed, unos 5 minutos
uv run pytest packages tests -q -m "not browser"                 # 402 passed, 45 deselected, sin navegador
```

447 pruebas: 148 de la API (la misma suite de contrato HTTP corre contra el adaptador en memoria y contra DynamoDB mediante `moto`), 228 del bot, 9 de arquitectura, 13 de extremo a extremo, 8 de cableado del servidor, 41 de los scripts del video. La regla de dependencias la hace cumplir una prueba (`tests/architecture`) que además demuestra que la regla muerde: añade un import prohibido a un paquete de prueba y espera que el build falle. Las dependencias están fijadas en `uv.lock`.

## Límites honestos

- Es un proyecto de práctica. **No está desplegado** y no tiene escala ni tráfico de producción.
- La API **no tiene autenticación**. El bot puede enviar una cabecera `x-api-key`; la API la ignora. No la expongas.
- Las búsquedas en DynamoDB son scans: bien para una tabla pequeña, mal para una grande.
- La CI corre en GitHub Actions y además construye la imagen del bot, la arranca y ejecuta dentro el examen de ejemplo. La imagen **no está publicada**, y los workflows manuales de despliegue, publicación y Terraform **no se han ejecutado**. Terraform se validó (`fmt`, `validate`), nunca se aplicó.
- El único sitio con navegador real que se incluye es un **sitio de ejemplo inventado**. Otro sitio es un archivo de configuración para `--site configured` (o su propio adaptador), y solo los sitios cuyos términos permitan el acceso automatizado deberían tenerlo: tú eres responsable de tener permiso, y ninguna configuración de un sitio real forma parte de este repositorio. El conector no tiene inicio de sesión, CAPTCHA, proxies ni funciones de sigilo, a propósito.
- El aprendizaje supone que la corrección del sitio es veraz y que el texto de una pregunta la identifica.

## Terraform

Un plan para un video de extremo a extremo de 60 a 90 segundos (commit, HCP Terraform, AWS, el bot que aprende, destruir), con las brechas que hoy impiden esa cadena y una estimación de costo, está en [docs/showcase/end-to-end-video.md](docs/showcase/end-to-end-video.md) (en inglés). Nada de eso se ha ejecutado en una nube.

El backend remoto es opcional ([HCP Terraform](docs/adr/0011-hcp-terraform-optional-remote-backend.md)): el estado es local por defecto. El workflow de plan solo corre cuando están configuradas sus variables y su token, y `apply` es manual. Mira el [README de infra](infra/terraform/ec2-docker-host/README.md).

## Estructura del repositorio

```text
packages/api/     exam-api: dominio, aplicación (escritura, lectura), adaptadores, puntos de entrada
packages/bot/     exam-bot: dominio, aplicación, adaptadores, plugins, contratos de pruebas, CLI, sitio de ejemplo
tests/            architecture (regla de dependencias), e2e (bot + API)
infra/terraform/  host EC2 con Docker
docs/             adr, specs, architecture, reading-guide, media
scripts/          record_video.py (corrida completa -> video), build_gif.py (video + lista de cortes -> GIF)
```

## Licencia

[MIT](LICENSE). Los cambios están en el [CHANGELOG](CHANGELOG.md).
