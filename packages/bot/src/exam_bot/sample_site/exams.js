// Invented sample exams. None of this text comes from a real exam or website.
window.SAMPLE_EXAMS = {
  1: {
    title: "Sample exam 1 · Python basics",
    questions: [
      {
        type: "RADIO",
        text: "Which keyword starts the definition of a function in Python?",
        options: [
          { text: "def", correct: true },
          { text: "function", correct: false },
          { text: "fn", correct: false },
        ],
      },
      {
        type: "CHECK",
        text: "Which of these are built-in Python collection types?",
        options: [
          { text: "list", correct: true },
          { text: "dict", correct: true },
          { text: "queue", correct: false },
        ],
      },
      {
        type: "RADIO_BOOL",
        text: "True or False: a Python list can be changed after it is created.",
        options: [
          { text: "True", correct: true },
          { text: "False", correct: false },
        ],
      },
      {
        type: "RADIO",
        text: "What does len([10, 20, 30]) return?",
        options: [
          { text: "2", correct: false },
          { text: "3", correct: true },
          { text: "30", correct: false },
        ],
      },
      {
        type: "CHECK",
        text: "Which statements about the with statement are true?",
        options: [
          { text: "It can release a resource such as a file when its block ends", correct: true },
          { text: "It works with objects that define __enter__ and __exit__", correct: true },
          { text: "It only works with files", correct: false },
        ],
      },
    ],
  },
  2: {
    title: "Sample exam 2 · HTTP basics",
    questions: [
      {
        type: "RADIO",
        text: "Which status code means that the resource was not found?",
        options: [
          { text: "200", correct: false },
          { text: "404", correct: true },
          { text: "500", correct: false },
        ],
      },
      {
        type: "RADIO_BOOL",
        text: "True or False: a GET request is expected to be safe, meaning read-only.",
        options: [
          { text: "True", correct: true },
          { text: "False", correct: false },
        ],
      },
      {
        type: "CHECK",
        text: "Which of these are standard HTTP methods?",
        options: [
          { text: "PUT", correct: true },
          { text: "DELETE", correct: true },
          { text: "FETCH", correct: false },
        ],
      },
      {
        type: "RADIO",
        text: "Which header names the media type of a message body?",
        options: [
          { text: "Content-Type", correct: true },
          { text: "Accept-Language", correct: false },
          { text: "User-Agent", correct: false },
        ],
      },
    ],
  },
};
