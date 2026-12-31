"""End to end: the bot takes attempts at the sample exam in a real browser and learns.

Attempt 1 guesses (deterministically: always the first option) and fails some questions; the
feedback page teaches it which options were right or wrong, the Questions API stores that;
attempt 2 uses it. Nothing touches a network beyond 127.0.0.1.
"""

import httpx
import pytest

from exam_bot.adapters.http_store import HttpAnswerStore
from exam_bot.application import LearnExam, LearningReport
from exam_bot.browser import BrowserOptions
from exam_bot.domain import ExamNumber, FirstOptionGuesser, KnowledgeFirst
from exam_bot.sample import sample_site_adapter

pytestmark = pytest.mark.browser

LIST = "/api/v1/questions/"


def learner(site_url: str, api_url: str, attempts: int = 3) -> LearnExam:
    return LearnExam(
        sample_site_adapter(site_url, BrowserOptions.from_env()),
        HttpAnswerStore(api_url),
        KnowledgeFirst(FirstOptionGuesser()),
        max_attempts=attempts,
    )


def percents(report: LearningReport) -> list[int]:
    return [a.score.percent for a in report.attempts]


def test_the_second_attempt_scores_higher_and_reaches_100_percent(
    sample_site_url: str, api_url: str
) -> None:
    report = learner(sample_site_url, api_url)(ExamNumber(1))

    assert percents(report) == [40, 100]
    assert report.mastered


def test_what_it_learned_is_in_the_api(sample_site_url: str, api_url: str) -> None:
    learner(sample_site_url, api_url)(ExamNumber(1))

    stored = httpx.get(f"{api_url}{LIST}").json()
    right = httpx.post(
        f"{api_url}{LIST}search/contains", json={"exam_number": 1, "is_correct": True}
    ).json()

    assert stored["Count"] == 14  # every option of the five questions, once
    assert right["Count"] == 7  # the correct options of exam 1


def test_a_second_run_knows_the_exam_and_stores_nothing_new(
    sample_site_url: str, api_url: str
) -> None:
    learner(sample_site_url, api_url)(ExamNumber(1))

    report = learner(sample_site_url, api_url)(ExamNumber(1))

    assert percents(report) == [100]
    assert report.attempts[0].new_facts == 0
    assert httpx.get(f"{api_url}{LIST}").json()["Count"] == 14


def test_another_exam_is_learned_the_same_way(sample_site_url: str, api_url: str) -> None:
    report = learner(sample_site_url, api_url)(ExamNumber(2))

    assert percents(report) == [50, 100]
