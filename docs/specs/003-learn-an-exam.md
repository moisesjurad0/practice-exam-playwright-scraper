# Spec 003: learn an exam

What the bot does when asked to learn one exam: take attempts, learn from the graded feedback,
store only what is new, and do better next time. Tests are in `packages/bot/tests/{domain,
application,adapters}` and `tests/e2e`. Design: [ADR-0012](../adr/0012-tactical-ddd-where-the-learning-domain-holds-invariants.md)
and [ADR-0015](../adr/0015-learning-by-attempts-and-feedback.md).

Invented sample exam 1 used below: five questions, 14 options, 7 of them correct. A guesser that
always takes the first option gets 2 of 5 on a first attempt.

## The learning loop (`application/test_learn_exam.py`)

| # | Behaviour | Test |
| --- | --- | --- |
| 1 | **Given** an unlearned exam **When** `LearnExam` runs **Then** the second attempt scores higher than the first | `test_learn_exam.py::test_the_second_attempt_scores_higher_than_the_first` |
| 2 | **Given** the deterministic first-option guesser **Then** correct answers go 1, 4, 5 of 5 and the exam is mastered (100%) by attempt 3 | `test_with_deterministic_guessing_the_exam_is_mastered_by_the_third_attempt` |
| 3 | **Given** any of 25 seeded random guessers **Then** the exam is mastered within as many attempts as its largest question has options | `test_any_guesser_masters_the_exam_within_as_many_attempts_as_the_largest_question_has_options` |
| 4 | **Given** a perfect score **Then** it stops at once, even with a limit of 10 | `test_it_stops_as_soon_as_the_score_is_perfect` |
| 5 | **Given** an attempt limit of 1 **Then** it stops after one attempt and the exam is not mastered | `test_it_stops_at_the_attempt_limit_when_not_perfect` |
| 6 | **Given** a limit below 1 **Then** it is refused with "at least one attempt" | `test_an_attempt_limit_below_one_is_refused` |
| 7 | **Given** each attempt **Then** only the verdicts that were new are saved (6, 6 and 1; 13 facts in all, one save per attempt) | `test_each_attempt_stores_only_what_is_new` |
| 8 | **Given** an exam already learned **When** run again **Then** the first attempt is 100%, teaches nothing and stores nothing | `test_running_again_on_a_learned_exam_is_perfect_at_once_and_stores_nothing` |
| 9 | **Given** the guess-only policy **Then** the score never improves and the exam is not mastered | `test_guess_only_never_improves_because_it_does_not_learn` |
| 10 | **Given** an exam the site does not have **Then** `ExamNotFoundError` is raised | `test_an_unknown_exam_is_reported` |

## The domain rules (`domain/`)

| # | Behaviour | Test |
| --- | --- | --- |
| 11 | **Given** an exam number below 1 **Then** it cannot be built | `test_exam_values.py::test_exam_number_must_be_positive` |
| 12 | **Given** a selection **Then** it must pick something, only presented options, exactly one for single choice, and keeps the presented order for multiple choice | `test_a_selection_must_pick_something`, `test_a_selection_can_only_pick_presented_options`, `test_single_choice_questions_take_exactly_one_option`, `test_a_multiple_choice_selection_may_pick_several_and_keeps_presented_order` |
| 13 | **Given** an attempt **Then** a question is answered once, grading needs every question answered, and a graded attempt is closed | `test_attempt.py::test_a_question_can_be_answered_only_once`, `test_grading_needs_every_question_answered`, `test_a_graded_attempt_is_closed` |
| 14 | **Given** a graded attempt **Then** the event carries the score and what each selected option taught | `test_grading_scores_the_attempt`, `test_the_event_carries_what_each_selected_option_taught_us` |
| 15 | **Given** a fully correct question **Then** the unselected options are learned as wrong | `test_a_fully_correct_question_also_teaches_that_the_unselected_options_are_wrong` |
| 16 | **Given** the same fact learned twice **Then** the second time reports no change | `test_knowledge.py::test_learning_the_same_fact_twice_changes_nothing` |
| 17 | **Given** opposite verdicts for one option **Then** the latest wins and the option is never both correct and wrong | `test_an_option_is_never_both_correct_and_wrong_so_the_latest_verdict_wins` |
| 18 | **Given** a known correct answer **Then** `KnowledgeFirst` uses it; **given** known wrong options **Then** it eliminates them before guessing | `test_policy.py::test_a_known_correct_answer_is_used`, `test_options_known_wrong_are_eliminated_before_guessing` |
| 19 | **Given** a multiple-choice question **Then** known correct options are kept and one guess is added from the unknown ones; fully classified, it answers exactly the correct ones | `test_a_multiple_choice_keeps_what_is_known_and_adds_a_guess_from_the_unknown`, `test_a_fully_classified_multiple_choice_answers_exactly_the_correct_options` |
| 20 | **Given** every option known wrong **Then** it guesses again instead of failing | `test_when_everything_is_known_wrong_it_guesses_again_instead_of_failing` |
| 21 | **Given** the seeded random guesser **Then** it is repeatable and never returns an empty or foreign guess | `test_the_seeded_random_guesser_is_repeatable`, `test_the_random_guesser_never_returns_an_empty_or_foreign_guess` |

## The sample site gives feedback (`adapters/`, needs a browser)

| # | Behaviour | Test |
| --- | --- | --- |
| 22 | **Given** the sample site **Then** it presents each question with its kind and options in order | `test_sample_site_adapter.py::test_presents_the_questions_with_their_kind_and_options` |
| 23 | **Given** a graded attempt **Then** the adapter reports a verdict only for the options that were selected, and whether the whole question was correct | `test_grading_reports_verdicts_only_for_what_was_selected` |
| 24 | **Given** the adapter must satisfy the site contract **Then** `ExamSiteContract` passes on it | `TestSampleSiteAdapterContract` |
| 25 | **Given** the simulated site **Then** the same contract passes with no browser | `test_contracts_in_process.py::TestSimulatedSite` |

## End to end (`tests/e2e`, needs a browser)

| # | Behaviour | Test |
| --- | --- | --- |
| 26 | **Given** the bot, the sample site and a fresh API **When** exam 1 is learned with the first-option guesser **Then** attempt 1 is 40% and attempt 2 is 100% | `test_the_bot_learns_the_sample_exam.py::test_the_second_attempt_scores_higher_and_reaches_100_percent` |
| 27 | **Given** that run **Then** the API holds 14 records, 7 of them correct | `test_what_it_learned_is_in_the_api` |
| 28 | **Given** a second run **Then** it scores 100% on attempt 1, learns nothing new and the API still holds 14 records | `test_a_second_run_knows_the_exam_and_stores_nothing_new` |
| 29 | **Given** exam 2 **Then** it goes 50% then 100% | `test_another_exam_is_learned_the_same_way` |
