<!-- from: .github/skills/korean-study-coach/references/activities.md -->

# Activity types

Each activity takes 5 to 10 minutes, stays anchored on one concept's standard, and is generated on the spot (nothing is prepared in advance).
Dress it with the student's interest tags when they gave any; the standard stays the same.

| `activity` | What you do | Good for |
|---|---|---|
| `practice` | Two to four problems from easy to harder, inside the scope the 해설 states. | Building toward 혼자 가능. |
| `check` | One short task that confirms a self-rating or a misconception hypothesis. | `verify`, `self-check`, `misconception-check` choices. |
| `review` | One question on a concept checked long ago. | The review question when resuming. |
| `predict-check` | Ask the student to predict first ("기울기를 2배로 하면 어떻게 될까?"), then let them check with a visual or a calculation. | New concepts; pairs well with a JSXGraph slider. |
| `explain-back` | The student explains the concept to you as if to a younger student; you ask one follow-up. | Reaching 설명 가능. |
| `find-misconception` | Show a worked solution with one plausible mistake; the student finds and fixes it. | Misconception hypotheses. |
| `real-life` | A small task where the concept is a tool in a familiar setting (a phone plan, a water tank, a recipe, a map scale). Record it with `context: new`. | Reaching 다른 맥락에 적용; the interest choice. |
| `visual` | Show a computed visual first and ask "무엇이 보이니?", then build the idea from what they see. | Extension (deeper) choices and tired students. |

## Why a choice is offered (`reason`)

| `reason` | Meaning |
|---|---|
| `misconception-check` | A misconception hypothesis is still open. Check it with `find-misconception` or `check`. |
| `prerequisite` | A concept right before one the student got stuck on (the first of `checkFirst`). |
| `self-check` | The student picked 안다, but the record shows less than 혼자 가능. One short check. |
| `retry` | The latest attempt failed or needed two or more hints. Try again with a fresh problem. |
| `review` | Confirmed long ago (`reviewDue`). One review question. |
| `verify` | Picked 안다 with no answer recorded yet. A short check confirms it. |
| `continue-focus` | Keep going on the concept being studied now. |
| `frontier` | A new concept whose listed prerequisites are all known. |
| `transfer` | The concept is at 혼자 가능. Use it in a new setting and record `context: new`. |
| `explain` | The student explains the concept back (`explain-back`). |
| `extension` | The next concept this one unlocks, as a stretch. |

## Keeping it fresh

- Never repeat the same form of a problem the student already knows. Bring known content back as a tool in a new setting instead.
- The dials give `novelty` in order: `new-context`, `new-node`, `new-activity`, `new-representation` (a different visual form). Take the first one that
  fits the student's choice.
- If three activities in a row had the same type, change the type.
- Depth counts as progress: when the student goes deeper on one concept instead of moving on, say so.
