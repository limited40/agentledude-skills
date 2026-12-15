<!-- from: .claude/skills/korean-study-coach/references/observations.md -->

# Observations: what to judge and how to send it

An observation judges one answer or one question of the student on narrow, closed items. You judge only these items; the stage is computed
by fixed rules on the server (rules `learn-mastery-v1`), so the same record always gives the same stage.

For an item of a prepared lesson, `check_answer` returns the finished observations: send them unchanged (fill in `success`, and `explained` for an explain item, only
when it did not grade). The tables below are for activities you run yourself.

Never put the student's words, name, school or any personal detail in an observation. `task` is a short code
(letters, digits, `.`, `_`, `-`, up to 40 characters), for example `lin-slope-2`. Use a new `task` for a different problem and the same
`task` when the student retries the same problem. Leave `id` out: the server makes it, and counts the same observation once when you send it again.

## Performance (the student solved or explained something)

| Field | Values | How to judge |
|---|---|---|
| `kind` | `performance` | |
| `concept` | concept id | The concept the task is anchored on (one per observation). |
| `task` | short code | Different problems get different codes. |
| `success` | true / false | true only if the final answer is correct, or the explanation is complete. |
| `hints` | 0-5 | Hint steps you gave before the answer. A full worked example counts as 5. |
| `context` | `same` / `new` | `new` when the concept is used as a tool in a new setting (a recipe, a map scale, another subject). |
| `activity` | see references/activities.md | |
| `explained` | true / false | true only if the student explained it in their own words, complete enough that another student could follow, without hints. |
| `signals` | up to 4 | Mood signals you saw during this answer (below). |

## Conversation (a question, a link they made, a misconception they said)

| Field | Values | How to judge |
|---|---|---|
| `kind` | `conversation` | |
| `concept` | concept id | The concept the question is about. A question about an earlier concept goes on that earlier concept. |
| `questionLevel` | `term` / `procedure` / `principle` / `boundary` / `connection` | "이게 뭐예요?" term, "어떻게 풀어요?" procedure, "왜 그렇게 돼요?" principle, "이 경우엔 안 되지 않나요?" boundary, "저번에 배운 그거랑 같은 건가요?" connection. |
| `misconception` | true / false | true when their words rest on a wrong idea ("나누면 항상 작아지는데 왜 커졌어요?"). It is a hypothesis; plan a short check task. |
| `signals` | up to 4 | |

Conversation observations never move a stage and are never a minus. Do not record "no question" as anything.

## Mood signals

- Bored: `fast-correct` (very fast and right), `short-replies`, `already-know` ("이거 아는 건데"), `off-topic`.
- Frustrated: `more-hints` (asks for hints more and more), `slow`, `dont-know` ("모르겠어요" again and again), `give-up`.

Tag only what you saw. The dials are adjusted by the rules, not by you.

## How the stages are computed (for explaining them to the student)

- 미확인 (`unverified`): no successful answer recorded yet.
- 힌트로 가능 (`with-hints`): solved at least once, hints allowed.
- 혼자 가능 (`independent`): three different tasks in a row without hints. A miss or a hint breaks the run; the same task counts once.
- 다른 맥락에 적용 (`transfer`): after that, a new-context task without hints.
- 설명 가능 (`explain`): after that, a complete explanation in their own words without hints.
- A stage never goes down. Instead, `confidence` drops when the concept has not been confirmed for a while (after 14 days, halving every 30 days),
  and `reviewDue` turns true below 0.5. `recentMiss` shows the latest attempt failed or needed two or more hints.
