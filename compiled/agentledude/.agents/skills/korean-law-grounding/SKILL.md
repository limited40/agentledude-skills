---
name: korean-law-grounding
description: "Answer from Korean law with sources: confirm the articles in force on the reference date, read the precedents you rely on, and verify every citation before finishing. Use when someone asks what Korean law or a court says, wants an answer or a document grounded in statutes or precedents, or asks to check citations: 법적으로 어떻게 돼, 이 조문 찾아 줘, 관련 판례, 법령 근거, 법 개정 내용, 인용한 조문이 맞는지 확인. Results are information, not legal advice."
license: MIT
compatibility: "Needs the aGentleDude law MCP server (https://mcp.agentledude.com/mcp/law). Free, no sign-up."
metadata:
  source: "https://agentledude.com"
---

# Korean law grounding

Use this skill whenever an answer depends on Korean statutes (법령) or court precedents (판례). It keeps the answer tied to
the text in force on the right date and makes sure every article and case number you cite exists.

The aGentleDude law MCP server gives you the tools. The `law` plugin connects it for you. If the tools are missing, ask the
user to connect the server: `claude mcp add --transport http agentledude-law https://mcp.agentledude.com/mcp/law` (other clients: see
https://agentledude.com/servers/law#connect).

## 1. Fix the reference date

- Ask or infer the date the question is about (the date of the event, the contract, the filing). If there is none, use today.
- Pass it as `asOf` (YYYY-MM-DD) to every tool. Laws change; an article in force today may differ from the one that applied.

## 2. Find the law

- For a known article ("민법 제840조"), call `get_article` with `law` and `article`. It returns the full text in force on `asOf`,
  its effective dates, the source URL, and precedents that cite it.
- For a topic, call `search_laws` with Korean statute terms ("재산분할청구권", "해고의 예고"). Then open the hits you will rely on with
  `get_article`. Do not quote a search gist as if it were the article.
- Use `get_law` when you need the list of articles or the other versions of a statute.

## 3. Find precedents

- Call `search_precedents` with the legal issue in Korean ("재산분할 기여도 판단 기준"). Narrow with `court` (prefer 대법원), `field`,
  `instance`, or decision years when the question calls for it.
- Before you rely on a precedent, open it with `get_precedent`. Check its holdings (판시사항 · 판결요지), the articles it cites, and
  whether it was later overruled (`overruledBy`). Never cite an overruled precedent as current law.
- For several issues at once, `research_issues` gathers related articles, leading precedents, and recent precedents per issue.

## 4. Write the answer

- Cite each article as "법령명 제N조" with its effective date, and each precedent with its court, decision date, and case number
  (for example "대법원 2003. 11. 14. 선고 2000므1257 판결"). Include the source URL the tools return.
- Say which reference date you used and the data as-of date the tools report.
- Keep facts from the tools separate from your reasoning. Do not invent article numbers, case numbers, or quotations.

## 5. Verify before finishing

- Run `verify_citations` on your final answer text with the same `asOf`.
- Fix or remove every citation it marks as not found, repealed, or not yet in force (`scheduled`), then run it again until it is clean.

## Limits and disclaimer

- The service is free and needs no account. Anonymous use allows 60 calls per minute and 1,000 per week per IP (the week resets on Monday 00:00 Korea time). On HTTP 429, wait for `Retry-After`
  seconds. Signing in raises the limit: connect `https://mcp.agentledude.com/mcp/law/auth` (OAuth sign-in to an aGentleDude account,
  see https://agentledude.com/servers/law#limits).
- The tools return information, not legal advice. End answers that apply the law to someone's situation with a short note that a
  lawyer should review the conclusion.

## Newer releases

If a file `VERSION` sits next to this SKILL.md (an installed copy has one; a copy served over MCP has none and is always current),
call `get_skill_update` once per conversation, after the first tool call works, with `skill` set to `korean-law-grounding` and `version` set to
the file's text. If the status is `update-available`, tell the person once, in one sentence, that a newer release is out and ask
whether they want to update (`howToUpdate` says how). Never update anything yourself and do not stop the task. Say nothing about it
when the status is `current` or `unknown`, or when the call fails.

## If something is wrong

If the person says an answer, a form or these instructions are wrong or out of date, tell them they can report it to the aGentleDude
operators. Only with their agreement, call `report_issue` with the target (for example `skill:korean-law-grounding`, `form:<formId>` or
`tool:<tool name>`), the wrong part quoted, and why it is wrong. Never put their name, ID numbers, contact details or the facts of their
case in the report. Do not ask for feedback at the end of every task.
