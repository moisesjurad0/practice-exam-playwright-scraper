# Glossary

The words the code uses, per bounded context ([context-map.md](context-map.md)). One line each.
Names are the ones in the source, so a search for the word finds the code.

## Exam Taking and Learning (`exam_bot`)

| Term | Meaning |
| --- | --- |
| **Exam** | A numbered practice exam on a site. Identified by an `ExamNumber`. |
| **ExamNumber** | A positive integer naming an exam; a value below 1 cannot be built. |
| **Question** | What the site presents (`ExamQuestion`): its text, its `QuestionKind` (`RADIO`, `CHECK`, `RADIO_BOOL`) and its options in order. The text identifies it. |
| **Option** | One answer choice of a question, written as text. |
| **Selection** | The options chosen for one question. Built only by `Selection.of`, which refuses an empty choice, a foreign option, or more than one option for a single-choice question. |
| **Attempt** | One pass through an exam, from the first answer to the graded result. Numbered from 1. |
| **Verdict** | The site's judgement of one selected option: correct or not (`Verdict`). Feedback for a question is a `GradedQuestion`. |
| **AttemptGraded** | The domain event returned by `Attempt.grade`: attempt number, `Score` and the `Fact`s learned. |
| **Fact** | One learned verdict: this option of this question is, or is not, correct. |
| **Knowledge** | What is known about one exam (`ExamKnowledge`): its facts, by question and option. `QuestionKnowledge` is the read view of one question. |
| **Score** | Correct answers over total questions, with `percent` and `is_perfect`. |
| **Mastered** | A learning run whose final score is perfect (`LearningReport.mastered`). |
| **Policy** | How the bot picks options (`AnsweringPolicy`): `KnowledgeFirst` uses what is known; `GuessOnly` ignores it. |
| **Guesser** | Picks among options nothing is known about: `FirstOptionGuesser` (deterministic) or `SeededRandomGuesser` (random, repeatable). |
| **Site** | Where an exam is taken (`ExamSite`). Opens an attempt as an `AttemptSession` that yields questions, accepts answers and returns feedback. Adapters: `SimulatedSite`, `ConfiguredSiteAdapter` (the sample site is one configuration of it). **Site configuration** is the TOML file that tells that adapter where everything is ([configured-site.md](configured-site.md)). |
| **Store** | Where learned answers live between runs (`AnswerStore`): `load` an exam's knowledge, `save` facts. Adapters: `InMemoryAnswerStore`, `JsonFileAnswerStore`, `HttpAnswerStore`. |
| **LearnExam** | The use case: repeat attempts until the score is perfect or the attempt limit is reached. |
| **LearningReport** | What a run returns: one `AttemptResult` per attempt (number, score, new facts). |
| **Settings** | The names and values that choose the plug points ([plugging.md](plugging.md)). |
| **Contract suite** | A reusable test class every adapter of a plug point must pass (`exam_bot.testing.contracts`). |

## Answer Catalogue (`exam_api`)

| Term | Meaning |
| --- | --- |
| **Answer record** | One answer option of a question (`AnswerRecord`): `id` (the question text), `answer_text`, `exam_number`, `question_type`, `is_correct`, `last_modified`. `id` plus `answer_text` is its identity. |
| **Criteria** | Optional constraints on the fields of an answer used by searches (`AnswerCriteria`). |
| **Command** | A request to change state: `PutAnswer`, `PutAnswers`, `DeleteAnswer`. Handled by `CommandHandlers`, which return nothing. |
| **Query** | A request to read: `GetAnswer`, `ListAnswers`, `SearchBeginsWith`, `SearchContains`, `SearchExact`. Handled by `QueryHandlers`, which change nothing. |
| **Writer / Reader** | The write port (`AnswerWriter`) and the read port (`AnswerReader`) a store implements. |
| **Text match** | How `last_modified` is compared in a search: `begins_with` or `contains`. |

## Same word, two contexts

The bot's **Fact** and the API's **Answer record** describe the same thing in two languages. The
bot says "this option of this question is (not) correct"; the API says "a record with `id`,
`answer_text` and `is_correct`". `HttpAnswerStore` translates between them and nowhere else does.
