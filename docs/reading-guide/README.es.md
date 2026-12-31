# Guía de lectura

[Read in English](README.md)

Este es un proyecto de práctica: un bot que **aprende** un examen de práctica. Hace un intento, lee
la corrección, guarda lo aprendido mediante una pequeña API HTTP y lo hace mejor en el siguiente
intento. Todo se ejecuta en local; nada está desplegado. Esta guía es para quien tenga unos diez
minutos.

El sitio de examen de muestra es inventado. Los adaptadores incluidos y los datos que sirven no
contienen texto de ningún examen ni sitio web real.

## Empieza aquí (10 minutos)

Primero, 30 segundos: abre [`docs/media/demo.gif`](../media/demo.gif). El intento 1 saca 40%, las
respuestas aprendidas se guardan en la API y el intento 2 saca 100%.

Luego lee estos archivos, en este orden:

| # | Archivo | Qué muestra |
|---|---|---|
| 1 | [`bot/application/ports.py`](../../packages/bot/src/exam_bot/application/ports.py) | Las costuras: `ExamSite`, `AttemptSession`, `AnswerStore`. Todo depende de ellas, no de un sitio ni de una base de datos. |
| 2 | [`bot/application/learn.py`](../../packages/bot/src/exam_bot/application/learn.py) | `PlayAttempt` y `LearnExam`: todo el ciclo de aprendizaje en menos de 100 líneas. |
| 3 | [`bot/domain/knowledge.py`](../../packages/bot/src/exam_bot/domain/knowledge.py) y [`attempt.py`](../../packages/bot/src/exam_bot/domain/attempt.py) | Los dos agregados y sus invariantes: donde de verdad se decide el "aprender". |
| 4 | [`bot/domain/policy.py`](../../packages/bot/src/exam_bot/domain/policy.py) | `KnowledgeFirst` frente a `GuessOnly`: usar lo conocido, descartar lo incorrecto, adivinar el resto. |
| 5 | [`bot/plugins.py`](../../packages/bot/src/exam_bot/plugins.py) | El registro: sitio, almacén y estrategia elegidos por nombre; también la raíz de composición. |
| 6 | [`bot/adapters/http_store.py`](../../packages/bot/src/exam_bot/adapters/http_store.py) | La capa anticorrupción entre los hechos del bot y los registros planos de la API. |
| 7 | [`api/application/`](../../packages/api/src/exam_api/application) (`write/`, `read/`) | Los dos lados de la API, cada uno con su puerto y sus handlers. |
| 8 | [`.importlinter`](../../.importlinter) y [`tests/architecture`](../../tests/architecture) | La regla de dependencias, impuesta por una prueba que además demuestra que muerde. |

Después, para las razones: la [visión general de la arquitectura](../architecture/README.md), el
[registro de decisiones](../architecture/decision-log.md), [plugging](../architecture/plugging.md) y la
[trazabilidad](../architecture/traceability.md) de filas de especificación a pruebas. La prueba de extremo a extremo
[`tests/e2e/test_the_bot_learns_the_sample_exam.py`](../../tests/e2e/test_the_bot_learns_the_sample_exam.py)
ejecuta el bot real en un navegador real contra la API en `127.0.0.1`.

## El camino de una petición

### (a) Una ejecución de aprendizaje: de la línea de comandos a un hecho guardado

```bash
uv run uvicorn exam_api.entrypoints.local:app --port 8000      # la API, en memoria
uv run exam-bot run --exam 1 --site simulated --store http --api-url http://127.0.0.1:8000
```

```mermaid
sequenceDiagram
    participant CLI as cli.main
    participant L as LearnExam
    participant P as PlayAttempt
    participant S as sesión del sitio
    participant A as Attempt
    participant K as ExamKnowledge
    participant H as HttpAnswerStore
    participant API as handler de escritura de la API
    CLI->>L: learn(ExamNumber(1))
    L->>H: load(exam), ver (b)
    loop hasta la nota perfecta o max_attempts
        L->>P: play(exam, number, knowledge)
        P->>S: next_question / answer, por pregunta
        S-->>P: corrección en grade()
        P->>A: start, answer de cada una, grade(feedback)
        A-->>P: AttemptGraded (nota, hechos)
        P-->>L: AttemptGraded
        L->>K: learn(facts)
        K-->>L: solo los hechos que cambiaron
        L->>H: save(exam, changes)
        H->>API: PUT /api/v1/questions/batch
    end
```

1. `cli.main` construye `Settings` y `plugins.learn_exam_from` los convierte en un `LearnExam`
   (sitio, almacén y política elegidos de los registros).
2. `LearnExam.__call__` carga el conocimiento y luego itera hasta `max_attempts` (5 por defecto).
3. `PlayAttempt` abre un intento en el sitio y, por cada pregunta, consulta a la política
   (`choose(question, knowledge)`) y responde. Luego `session.grade()` devuelve la corrección del sitio.
4. `Attempt.grade` comprueba que todas las preguntas se respondieron y crea un `Fact` por veredicto.
   Si una pregunta salió completamente bien, cada opción no elegida es también un hecho incorrecto (inferencia).
5. `ExamKnowledge.learn` conserva el veredicto nuevo por `(pregunta, opción)` y devuelve solo lo
   que cambió. Si nada cambió, no se guarda nada.
6. `HttpAnswerStore.save` convierte los hechos en registros de la API y hace
   `PUT /api/v1/questions/batch`. Un error de red o un estado 400 o superior se vuelve `StoreError`.
7. En la API, `routes.put_items` valida el cuerpo (`AnswerIn`, `422` ante un elemento inválido) y
   `CommandHandlers.put_answers` llama a `AnswerWriter.put_many`. Solo tiene el puerto de escritura.
8. La clave es `(texto de la pregunta, texto de la respuesta)`, así que guardar el mismo hecho dos veces lo sobrescribe.

### (b) Una petición de lectura: cargar lo que se sabe

1. `LearnExam` empieza con `store.load(exam)`.
2. `HttpAnswerStore.load` envía `POST /api/v1/questions/search/contains` con `{"exam_number": 1}`.
3. `routes.search_contains` construye `AnswerCriteria` y llama a `QueryHandlers.search_contains`,
   que llama a `AnswerReader.search(criteria, TextMatch.CONTAINS)`. Solo tiene el puerto de lectura.
4. El adaptador filtra (memoria) o hace un scan con un `FilterExpression` que recorre todas las
   páginas (DynamoDB). La respuesta es `{"Items": [...], "Count": n}`.
5. `load` convierte cada elemento otra vez en un `Fact` y devuelve un `ExamKnowledge`.

La [especificación 002](../specs/002-search-answers.md) lista cada regla de búsqueda con su prueba.

## Qué muestra cada parte

| Parte | Qué demuestra | Dónde mirar |
|---|---|---|
| Ciclo de aprendizaje | Un caso de uso pequeño, acotado y comprobable sin navegador | `application/learn.py`, `packages/bot/tests/application` |
| DDD táctico | Agregados solo donde un invariante necesita un hogar; un evento devuelto; sin framework | `domain/`, [tactical-ddd](../architecture/tactical-ddd.md), ADR-0012 |
| Capa anticorrupción | Dos modelos (hechos, registros planos) que se encuentran en un único adaptador | `adapters/http_store.py`, [mapa de contextos](../architecture/context-map.md) |
| CQRS explícito | Paquetes de escritura y lectura separados con sus puertos; nunca se importan entre sí | `application/write`, `application/read`, ADR-0003, ADR-0013 |
| Puntos de enchufe | Sitio, almacén y estrategia intercambiados por nombre, sin cambiar código | `plugins.py`, [plugging](../architecture/plugging.md), ADR-0014 |
| Suites de contrato | Un adaptador nuevo se demuestra pasando una suite compartida; la suite se prueba contra un adaptador malo | `testing/contracts.py`, `packages/bot/tests/test_contracts_bite.py` |
| Regla de dependencias | Contratos de import-linter dentro de pytest, con paquetes de prueba que demuestran que cada contrato muerde | `.importlinter`, `tests/architecture`, especificación 007 |
| Conector de sitio configurable | Un único adaptador de Playwright que sabe cómo se rinde un examen y nada de ningún sitio: direcciones, selectores y pasos vienen de un archivo TOML validado; el sitio de ejemplo es uno de esos archivos | `adapters/configured_site.py`, `adapters/site_config.py`, `sample_site/site.toml`, [configured-site](../architecture/configured-site.md), ADR-0016 |
| Sitio de muestra inventado | Un objetivo de pruebas propio, con corrección, en vez del sitio de otra persona | `sample_site/`, `sample_server.py`, ADR-0008 |
| Trazabilidad | Filas de especificación ligadas a pruebas | [trazabilidad](../architecture/traceability.md), `docs/specs` |
| Entrega | CI que nunca despliega; despliegues manuales y un plan opcional de Terraform que no hacen nada hasta configurarse | `.github/workflows/`, ADR-0009, ADR-0011 |

## Preguntas probables de entrevista

**¿Por qué DDD táctico ahora, y qué reemplazó?**
El primer bot solo recogía registros planos, así que no había estado que pudiera estar mal y el
ADR-0007 decía que no había agregados. Aprender añade reglas que un registro no puede llevar: una
pregunta se responde una vez, un intento corregido se cierra, una opción nunca es correcta e
incorrecta a la vez, guardar dos veces no debe duplicar. `Attempt` y `ExamKnowledge` las sostienen.
El ADR-0012 reemplaza solo la fila "DDD aggregates" del ADR-0007 (y la mitad de eventos de dominio de su fila de eventos);
las demás filas siguen en pie. La API sigue siendo simple a propósito: sus registros no tienen invariantes que justifiquen un agregado.

**¿Cómo se acota el aprendizaje y por qué termina?**
`LearnExam` se detiene con la nota perfecta o en `max_attempts`. Además, `KnowledgeFirst` solo
adivina entre opciones aún no juzgadas, y cada intento con dudas juzga al menos una más, así que un
examen se domina en a lo sumo tantos intentos como su mayor número de opciones. El límite honesto:
esto supone una corrección veraz y un texto de pregunta estable.

**¿Por qué un registro por nombre y no entry points?**
Tres puntos de enchufe y unos pocos adaptadores no justifican un descubrimiento dinámico. Un dict se
puede buscar con grep, está tipado y se prueba, y un adaptador nuevo es una línea más una suite de
contrato (ADR-0014). Los entry points serían el siguiente paso si terceros tuvieran que añadir
adaptadores sin tocar este repositorio.

**¿Cómo funciona el almacenamiento idempotente?**
En dos capas. `ExamKnowledge.learn` devuelve solo los hechos que cambiaron, así que un examen ya
aprendido no produce ningún `save`. Y la clave de la API es `(pregunta, opción)`, así que una
escritura repetida sobrescribe. Juntas, ejecutar el bot dos veces no guarda nada la segunda vez
(`test_a_second_run_knows_the_exam_and_stores_nothing_new`).

**¿Cómo demuestras la regla de dependencias?**
`.importlinter` declara siete contratos (capas, independencia de los lados de escritura y lectura,
sin frameworks en el núcleo, el bot nunca importa la API). Una prueba de pytest los ejecuta sobre el
código real, y otras construyen un paquete de prueba, añaden un import prohibido y esperan que el
build falle nombrando ese contrato. Así la regla se comprueba, y la comprobación también.
`uv run lint-imports` la ejecuta.

**¿Cómo añadirías un segundo sitio?**
Si es un examen de práctica normal (inicio, preguntas con opciones, siguiente y fin, una página de
resultados que marca cada opción), escribir un archivo TOML para `--site configured`: sin código, y
el conector rechaza un archivo con una clave faltante o mal escrita antes de abrir el navegador
(ADR-0016). Si no tiene esa forma, escribir una clase con `open_attempt(exam)` que devuelva una
sesión (`next_question`, `answer`, `grade`), heredar `ExamSiteContract` y hacerla pasar, y añadir
una línea a `SITES`. En ambos casos el caso de uso, la política y los almacenes no cambian. Solo
los sitios cuyos términos permitan el acceso automatizado deberían configurarse, y quien configura
uno es responsable de tener permiso; este repositorio no incluye configuración de ningún sitio
real ni forma de ocultar el bot.

**¿Por qué CQRS ligero con lados explícitos y no un bus?**
Ocho operaciones, un único grafo de objetos. Dos puertos hacen imposible que un handler de lectura
escriba y cuestan casi nada; un mediador añadiría indirección. El ADR-0013 hace explícitos los
lados (paquetes separados) y la prueba de la regla los mantiene separados. El límite honesto: hoy
es más disciplina que necesidad.

**¿Por qué Playwright?**
La página de muestra construye su contenido con JavaScript y muestra la corrección solo tras
corregir, así que las peticiones HTTP simples no bastan. El coste es la velocidad y una dependencia
de navegador, por eso existe el sitio simulado: la lógica de aprendizaje se prueba sin uno.

**¿Qué harías con la autenticación?**
Hoy no hay ninguna, y lo digo en todas partes. Primero una API key en API Gateway, luego un
authorizer JWT. `HttpAnswerStore` ya envía `x-api-key` cuando `QUESTIONS_API_KEY` está definida; la
API la ignora.

**¿Qué mejorarías después?**
Autenticación, luego ejecutar de verdad los workflows manuales de despliegue, luego una clave o
índice diseñado para las consultas que la gente hace (hoy las búsquedas son scans).

## Límites conocidos y qué haría después

- **Sin autenticación ni autorización** en ninguna ruta de la API. Después: API key y luego un authorizer.
- **Nada está desplegado.** La plantilla SAM pasa `sam validate --lint`; Terraform se validó y
  nunca se aplicó. El plan opcional en HCP Terraform solo corre si está configurado; apply es manual.
- **Los workflows manuales de despliegue, publicación y Terraform nunca se han ejecutado.** La CI sí corre, y construye y arranca la imagen del bot.
- **Las búsquedas son scans**, y `PUT /batch` no es atómico: un fallo a medias puede dejar una parte escrita.
- **Un solo sitio con navegador real incluido**, inventado. El conector puede describir otros, pero aquí no hay configuración de ningún sitio real y quien lo use debe tener permiso. El aprendizaje confía en la corrección del sitio.
- **Solo escala de práctica.** Sin pruebas de carga, sin métricas, sin uso en producción.
- **Se requiere Python 3.14** (`requires-python` en el `pyproject.toml` raíz).
