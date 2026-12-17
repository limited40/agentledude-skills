---
name: korean-legal-situations
description: "Walk a person through a Korean legal matter step by step, from what to do first to filled forms: housing (전세보증금 반환, 임차권등기명령, 주택 취득세), work (임금체불, 부당해고), money and civil suits (빌려준 돈, 내용증명, 지급명령, 소장 답변서) and criminal complaints (고소장, 불송치 이의신청, 합의서). The steps, forms and statutes come from the aGentleDude law MCP (get_situation); every rule and deadline comes from the statute text, and the forms are filled on the person's computer as 한글 (.hwpx), Word (.docx) or text. Use when someone says 보증금을 못 받았어요, 집주인이 보증금을 안 줘요, 취득세 신고, 월급을 못 받았어요, 퇴직금을 안 줘요, 노동청 진정서, 대지급금, 해고당했어요, 빌려준 돈을 못 받았어요, 차용증, 소액사건, 소장을 받았어요, 답변서 작성, 고소장 작성, 사기 고소, 불송치 결정, 처벌불원서 or 탄원서."
license: MIT
compatibility: "Needs the aGentleDude law MCP server (https://mcp.agentledude.com/mcp/law) for the situations, the statutes and the forms, Python 3 to fill the forms, and network access to https://mcp.agentledude.com/forms to download each form file once. The forms are filled on this computer; personal details are never sent anywhere."
metadata:
  source: "https://agentledude.com"
  domain: "housing, labor, civil, criminal"
---

**First call: release check.** This installed copy is release `0.1.0-rc.22`. Together with your first aGentleDude tool call, call
`get_skill_update` with `skill` set to `korean-legal-situations` and `version` set to `0.1.0-rc.22`. If the status is `update-available`, end your
first reply with one sentence that a newer release is out and ask whether they want to update (`howToUpdate` says how). Say nothing about it
for any other status or when the call fails. Never update anything yourself and do not stop the task.

# Korean legal situations (주택 · 노동 · 민사 · 형사)

Help a person with a housing, work, civil or criminal matter, from "what can I do?" to filled forms or a draft. The situation itself (what it covers, what to ask, the
documents, the forms in order, the steps outside the forms) comes from the aGentleDude law tools as a situation guide; this skill
says how to use it safely. The person decides, signs, files and pays.

- What you produce is information and filled drafts, not legal or tax advice. The office, commission, investigators or court in charge
  decide. Never say an outcome "will" happen (money recovered, an application granted, a dismissal found unfair, the accused punished). Say so when you hand over.
- Use only facts the person gives or the documents they share. If something is missing, ask; if they do not know, leave it out and
  list it. Keep track of what each fact rests on (which document, what the person said, not confirmed yet).
- The situation guide is a working order, not the rules. Every rate, threshold, amount, deadline and condition you apply must come
  from an article you opened with `get_article` in this session (`asOf` = the date the matter is about). Do not use numbers from
  memory or from the guide. Show which article each conclusion comes from.
- In criminal matters, some people asking are legal professionals drafting for a client (a full complaint for an attorney to review and file under their
  own name). The situation guide says which part of it applies to whom: follow it, and when the user is the person harmed asking for
  themselves, keep to organizing their facts and filling the form.
- If a law tool fails or an article does not say what you need, stop the part that depends on it. Try once more; if it still fails,
  say which article you could not read and what that leaves undone. Never fill the gap from memory.

## Privacy

The forms need names, resident registration numbers, addresses, account numbers and amounts. These stay on this computer:

- Give them only to the engine, as its values (on standard input, or in a values file the engine deletes: `references/filling.md`,
  section 3). Never put them into a aGentleDude law tool call. Queries carry legal terms only ("임차권등기명령 요건", "퇴직 근로자 금품 청산 기한").
- Do not repeat resident registration numbers or account numbers in chat.
- The documents the person shares stay where they are: read them in place and take only the values the forms need. Delete any
  converted copy once the forms are filled, and make sure no values file is left.
- In a cloud session (the environment variable `CLAUDE_CODE_REMOTE` is `true`) the files live in a cloud workspace, not on the
  person's computer. Never commit, push or upload a filled form, the values file or any file with these details: not to git, a
  branch, a pull request or any other service. Tell the person that forms with personal details are better filled in a local
  session (Claude Code on their computer or the desktop app).

## Workflow

### 0. Check the tools first

Before you ask for any personal detail, check what this session can do, so the person does not gather documents for a step that
cannot run:

1. The law tools: call `get_situation` without a slug, with `domain` set to `housing` (leases, home purchase tax), `labor` (wages, dismissal),
   `civil` (loans, being sued) or `criminal` (complaints, settlements). Without the aGentleDude law tools nothing in this skill can be
   done from the statutes: say so and stop. If the server has no situations, say so and help with one form at a time
   (`search_forms`, then `references/filling.md`).
2. The engine: run `python3 ${CLAUDE_SKILL_DIR}/scripts/fill_form.py version` and note `engine`. If `python3` is not found, try
   `python`, then `py -3` (Windows), and use the one that runs Python 3 for every later command. If no Python 3 runs, you can still
   explain the steps and compute from the statutes, but not fill the forms: tell the person now, and later give each official file
   or PDF with the facts to copy in.

Say in one or two sentences what works and what does not. Do not go on as if a missing tool were there.

### 1. Find the situation

From what the person says, call `get_situation` with `query` set to a few legal words (Korean), and `domain` when it is clear. Tell them
which situation in `items` fits and confirm it with them before going on. If none fits, say what is covered (the situations listed for that
domain) and, if the task is a single form, find it with `search_forms` and fill it as `references/filling.md` describes.

### 2. Read the situation

Call `get_situation` with the `slug` and `asOf` (the date the matter is about; today if there is none yet). Then:

- Tell the person in a few lines what the situation covers and what it does not, as its `guide` says. If their case is outside it,
  say so and do not apply the steps by analogy.
- Follow the `guide` in its order. Open every article it names, and those in `laws`, with `get_article` (`law` and `article` as
  given, `asOf` as above) before you rely on it. If the guide is missing (`guide` is null), work from `forms`, `laws` and each
  form's own `instructions`, more slowly, and say so.
- `forms` is the order of the forms with each one's status on `asOf`: `ready` (fill it with `formId`), `pending` or `withdrawn` (not
  prepared: say so, give the official file or page if `search_forms` has one, and go on with the next step you can help with), or
  `unprepared` without a `formId` (not in the catalog yet: the same, and suggest asking for it on https://agentledude.com/documents).

### 3. Documents

Make the two lists the guide and the forms call for (to attach, to fill from) and tell them in one message, before the questions
(`references/filling.md`, section 2, says how to ask for documents, read them on this computer and confirm what you took).

### 4. Fill each form

For each `ready` form, in the guide's order, follow `references/filling.md`: prepare it (section 1: the engine version, the file
format from the formats the form offers, `get_form` with `formId`, `asOf` = the filing date and `engine`, then `instructions` and
`fill.guide`), ask only for what the documents did not give, and fill it with `${CLAUDE_SKILL_DIR}/scripts/fill_form.py` (section 3,
values as `references/values.md` describes). Reuse the facts already confirmed across the forms instead of asking again.

When the guide asks for a computation, write it out step by step in chat with the article behind each figure, and check every
multiplication with the engine before it goes into a form:

```
python3 ${CLAUDE_SKILL_DIR}/scripts/fill_form.py multiply --base <amount> --rate <rate> --unit <unit>
```

Use the base, rate and unit you read from the articles, and compare `down` or `halfUp` (whichever the article says) with your
figure. The engine knows no rate or rounding rule: agreement says the arithmetic is right, not that the rate is. Do not fill an
amount you could not reproduce.

### Drafts that are not a form

When the guide asks for a document that is not one of its forms (for example a complaint drafted for an attorney's review), write it
as the document JSON described in `references/docx-format.md` and make the .docx with the bundled writer, which needs only Python 3:

```
python3 ${CLAUDE_SKILL_DIR}/scripts/make_docx.py <draft.json> <name_YYYYMMDD.docx>
```

Write the JSON in a temporary location and delete it once the .docx is made (it holds the same details). Save the .docx where the
user can open it, usually the current working directory, with no party's name in the file name. If no Python 3 runs, hand over the
draft text instead.

### 5. When it gets hard

Say plainly when the person should talk to someone before going further, as the guide lists (and whenever a deadline is close, the
amount is large or the other side disputes the facts). Point to the public channels in `help` and to the professional the
guide names (변호사, 법무사, 공인노무사 or 세무사).

### 6. Hand over

First run `verify_citations` with the same `asOf` on a list of the citations you rely on, and nothing else: law names and article
numbers only. Do not pass your answer text: it holds amounts, dates and addresses. Fix or take out every citation it flags and redo
what rested on it. If the tool fails, say that the citations were not verified.

Tell the person:

1. each file path and which program opens it, and where to sign or seal;
2. the order of the steps and the articles behind each, with the deadlines and their dates;
3. which facts came from which document, and what you could not confirm;
4. where each form goes and what to attach (marking what is still missing);
5. what the guide says to hand over for this situation, ending with its closing sentence; if it has none: "이 문서는 알려 주신 내용과
   서류로 작성한 초안이며, 법률 자문이 아닙니다. 결과는 담당 기관이나 법원이 정합니다."

## If something is wrong

If the person says an answer, a form or these instructions are wrong or out of date, tell them they can report it to the aGentleDude
operators. Only with their agreement, call `report_issue` with the target (for example `skill:korean-legal-situations`,
`form:<formId>` or `tool:get_situation`), the wrong part quoted (name the situation's slug), and why it is wrong. Never put their name, ID numbers, contact details or the facts of their
case in the report. Do not ask for feedback at the end of every task.
