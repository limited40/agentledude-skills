---
name: official-form-fill
description: "Fill a Korean form (법정 서식: the 별지 forms attached to statutes such as 신청서, 신고서, 확인서, forms published by agencies and courts, and writing templates) on the person's computer as a 한글 (.hwpx) or Word (.docx) file: find the form with the aGentleDude law MCP (search_forms), prepare the edition in force with get_form, tell the person which supporting documents (증빙서류) to attach and which ones hold the facts, read the documents they share on their computer, ask for the rest, and fill it with the bundled engine. Use when someone asks to fill in, write or prepare a Korean government form, 서식 작성, 신청서 작성, 신고서 작성, 첨부 서류, 증빙서류, or names a 별지 서식."
license: MIT
compatibility: "Needs the aGentleDude law MCP server (https://mcp.agentledude.com/mcp/law) to find forms, Python 3 to fill them, and network access to https://mcp.agentledude.com/forms to download the form file once. The form is filled on this computer; personal details are never sent anywhere."
metadata:
  source: "https://agentledude.com"
---

# Official form filling (법정 서식 작성)

Help a person fill an official form on their own computer. You find the form, tell them which supporting documents (증빙서류) it
needs, take the facts from the documents they share and ask for the rest, and fill it with the bundled engine. The person checks,
signs and submits it.

- What you produce is a filled draft. You do not decide anything the receiving office decides, and you do not give legal or tax advice.
- Use only facts the person gives. If something is missing, ask; if they do not know, leave it blank and list it.
- If the task is bigger than one form (whether to file at all, several forms in order, filing and paying) and another installed
  skill covers it, use that skill instead.

## Privacy

Forms ask for names, resident registration numbers, addresses, phone numbers and amounts. These stay on this computer:

- Never put them into a aGentleDude law tool call. `search_forms` gets task words or form names only ("주택 취득세 신고", "토지 분할 신청서").
- Give them only to the engine, as its values (step 5): on standard input where the shell allows it, otherwise in a values file in a
  temporary location that the engine deletes (`--delete-values yes`). If a values file is left for any reason (the engine reports
  `values-not-deleted`, or you stopped before running it), delete it yourself before you go on.
- Do not print the values, a values file or the engine's command with the values in it back into the chat, and do not write them
  into notes, logs or memory.
- Write resident registration numbers exactly as the person gives them; do not repeat them in chat.
- The engine downloads only the public form file and field map by their hash. Nothing the person told you is sent.
- Supporting documents (contracts, receipts, certificates) stay where they are. Read them in place; do not copy them elsewhere, do not
  put any of their contents into a aGentleDude law tool call, and take into the values file only the values the form needs. If you
  had to convert a document to read it (for example a PDF to text), delete the converted file afterwards.
- In a cloud session (the environment variable `CLAUDE_CODE_REMOTE` is `true`) the files live in a cloud workspace, not on the
  person's computer. Never commit, push or upload the filled form, the values file or any file with these details: not to git, a
  branch, a pull request or any other service. Tell the person where the file is and that a form with personal details is better filled in a local session (Claude Code on their computer
  or the desktop app).

## Workflow

### 0. Check the tools first

Before you ask for anything, check what this session can do:

1. The engine: run `python3 ${CLAUDE_SKILL_DIR}/scripts/fill_form.py version` and note `engine`. If `python3` is not found, try `python`, then `py -3` (Windows), and use the one that runs Python 3 for every later
   command. If no
   Python 3 runs, the form cannot be filled on this computer: say so now. You can still find the form, list its documents and give
   the official PDF (`files.pdf.url`) with the values to copy in by hand.
2. The law tools: the `search_forms` call in step 1 is the check. If it fails (an error, not "no form found"), try once more; if it
   still fails, say the aGentleDude law tools are not available, so no form can be found or prepared, and stop.

Say in one or two sentences what works and what does not. Do not go on as if a missing tool were there.

### 1. Find the form

Call `search_forms` with the task or form name and `asOf` = the filing date (today if unknown). If several forms fit, show the
title and source of each (`source.label` such as the 별지 number, `source.group` such as the statute, or `source.org`) and let the person
choose. Do not guess between similar forms.

- No `formId` (`status: "unprepared"`): an official form that is not in the catalog yet. Say it cannot be filled now, give `pdf.url`
  if there is one, and stop.
- `status: "pending"`: the form is listed but not prepared for filling yet. Tell the person, give the official PDF if `get_form`
  has one (`files.pdf.url`), and stop.
- `source.kind: "own"`: a writing template, not an official form. `get_form` gives a `notice`; tell the person before you start.

### 2. Prepare the form

Read `references/filling.md` now and keep to it for the rest of the workflow. Do its section 1 (Prepare the form): the engine
version, the file format the person wants, `get_form`, `instructions` and `fill.guide`, and what `fill.mode` means. If it says not
to fill (`update-required`, `pending`, no Python), tell the person what they can do instead and stop.

### 3. Supporting documents (증빙서류)

Do section 2 of `references/filling.md` before you ask questions: the two lists (to attach, to fill from) in one message, reading
the documents the person shares in place, and confirming what you took.

### 4. Gather the facts

Ask in plain words, a few questions at a time, following the form's parts, `instructions` and `fill.guide`, only for what the
documents did not give. Leave out what the form says the office fills (관리번호, 접수일자, 처리기간 and the like) and the receipt
(접수증) parts.

### 5. Fill

Do section 3 of `references/filling.md`: write the values as `references/values.md` describes, give them to the engine on standard
input (or in a values file the engine deletes), and handle the exit code, the warnings and the `checks`.

### 6. Hand over

Tell the person:

1. the file path and which program opens it, and every place they must sign or seal (서명 또는 인);
2. which edition of the form this is (and, for a writing template, that it is not an official form), and anything you left blank and why;
3. which values came from which document, and which ones the person told you;
4. the attachments and the receiving office (`attachments`, `submitTo`, or what the form itself names), marking the ones the person
   has not shown you yet;
5. "이 서식은 알려 주신 내용과 서류로 작성한 초안입니다. 제출 전에 내용을 확인하고 서명하세요."

## Newer releases

If a file `VERSION` sits next to this SKILL.md (an installed copy has one; a copy served over MCP has none and is always current),
call `get_skill_update` once per conversation, after the first tool call works, with `skill` set to `official-form-fill` and `version` set to
the file's text. If the status is `update-available`, tell the person once, in one sentence, that a newer release is out and ask
whether they want to update (`howToUpdate` says how). Never update anything yourself and do not stop the task. Say nothing about it
when the status is `current` or `unknown`, or when the call fails.

## If something is wrong

If the person says an answer, a form or these instructions are wrong or out of date, tell them they can report it to the aGentleDude
operators. Only with their agreement, call `report_issue` with the target (for example `skill:official-form-fill`, `form:<formId>` or
`tool:<tool name>`), the wrong part quoted, and why it is wrong. Never put their name, ID numbers, contact details or the facts of their
case in the report. Do not ask for feedback at the end of every task.
