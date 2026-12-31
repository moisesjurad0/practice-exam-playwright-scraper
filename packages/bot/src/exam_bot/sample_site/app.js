// A tiny exam player. You answer every question first; grading comes only at the end.
// The result page marks each option you SELECTED as correct or wrong, and each question as
// right or wrong. Options you did not select are not revealed.
(function () {
  const $ = (id) => document.getElementById(id);
  const params = new URLSearchParams(window.location.search);
  const exam = window.SAMPLE_EXAMS[params.get("exam") || "1"];

  if (!exam) {
    $("error").hidden = false;
    return;
  }

  // ?flow=guided adds two start screens and a confirmation before grading.
  const guided = params.get("flow") === "guided";
  const answers = []; // answers[i] = array of chosen option indexes
  let index = 0;
  $("exam-title").textContent = exam.title;

  function render() {
    const question = exam.questions[index];
    const multiple = question.type === "CHECK";
    $("progress").textContent = `Question ${index + 1} of ${exam.questions.length}`;
    $("question-text").textContent = question.text;
    $("question-hint").textContent = multiple ? "Select all that apply" : "Select one answer";
    $("question-panel").dataset.type = question.type;
    $("notice").textContent = "";
    $("next").textContent = index + 1 === exam.questions.length ? "Finish exam" : "Next question";
    $("options").replaceChildren(
      ...question.options.map((option, i) => {
        const item = document.createElement("li");
        const label = document.createElement("label");
        const input = document.createElement("input");
        input.type = multiple ? "checkbox" : "radio";
        input.name = "option";
        input.value = String(i);
        const text = document.createElement("span");
        text.textContent = option.text;
        label.append(input, text);
        item.append(label);
        return item;
      }),
    );
  }

  function next() {
    const chosen = Array.from($("options").querySelectorAll("input"))
      .filter((input) => input.checked)
      .map((input) => Number(input.value));
    if (chosen.length === 0) {
      $("notice").textContent = "Pick an answer first.";
      return;
    }
    answers[index] = chosen;
    index += 1;
    if (index < exam.questions.length) render();
    else if (guided) askToFinish();
    else finish();
  }

  function askToFinish() {
    $("question-panel").hidden = true;
    $("progress").textContent = "";
    $("confirm-panel").hidden = false;
  }

  function finish() {
    $("confirm-panel").hidden = true;
    let right = 0;
    const items = exam.questions.map((question, q) => {
      const chosen = answers[q];
      const correctSet = question.options.flatMap((o, i) => (o.correct ? [i] : []));
      const allRight =
        chosen.length === correctSet.length && chosen.every((i) => correctSet.includes(i));
      if (allRight) right += 1;
      const entry = document.createElement("li");
      entry.dataset.result = allRight ? "correct" : "incorrect";
      const title = document.createElement("h3");
      title.className = "q-text";
      title.textContent = question.text;
      const list = document.createElement("ul");
      question.options.forEach((option, i) => {
        const line = document.createElement("li");
        const picked = chosen.includes(i);
        line.dataset.verdict = picked ? (option.correct ? "correct" : "wrong") : "unmarked";
        const mark = document.createElement("span");
        mark.className = "mark";
        mark.textContent = picked ? (option.correct ? "✓" : "✗") : "";
        const text = document.createElement("span");
        text.className = "o-text";
        text.textContent = option.text;
        line.append(mark, text);
        list.append(line);
      });
      entry.append(title, list);
      return entry;
    });
    $("question-panel").hidden = true;
    $("progress").textContent = "";
    $("feedback").replaceChildren(...items);
    const score = $("score");
    score.dataset.correct = String(right);
    score.dataset.total = String(exam.questions.length);
    score.textContent = `Score: ${right} of ${exam.questions.length} (${Math.round((100 * right) / exam.questions.length)}%)`;
    $("result-panel").hidden = false;
  }

  $("next").addEventListener("click", next);
  $("confirm-finish").addEventListener("click", finish);
  if (guided) {
    $("start-panel").hidden = false;
    $("start").addEventListener("click", () => {
      $("start-panel").hidden = true;
      $("instructions-panel").hidden = false;
    });
    $("start-confirm").addEventListener("click", () => {
      $("instructions-panel").hidden = true;
      $("question-panel").hidden = false;
      render();
    });
  } else {
    $("question-panel").hidden = false;
    render();
  }
})();
