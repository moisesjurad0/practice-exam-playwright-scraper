"""What the site tells us after grading an attempt."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Verdict:
    """The site's judgement of one option that was selected."""

    option: str
    is_correct: bool


@dataclass(frozen=True, slots=True)
class GradedQuestion:
    """Feedback for one question: a verdict per selected option, and the overall result."""

    question: str
    verdicts: tuple[Verdict, ...]
    is_correct: bool
