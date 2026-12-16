<!-- from: .claude/skills/korean-legal-situations/references/filling.md -->

# Filling a form with the bundled engine

How to prepare a form, gather its supporting documents and fill it on the person's computer with the engine in
`scripts/fill_form.py`. The skill that sent you here says which form, which facts and in what order; this file says how each step is
done. The values file format is in `references/values.md`.

## 1. Prepare the form

1. Run `python3 ${CLAUDE_SKILL_DIR}/scripts/fill_form.py version` and note `engine`. (Use the path relative to the skill if
   `${CLAUDE_SKILL_DIR}` is not available.) If `python3` is not found, try `python`, then `py -3` (Windows), and use the one that
   runs Python 3 in every command below. If no Python 3 runs, the form cannot be filled on this computer: say so, and give the
   official PDF from `get_form` (`files.pdf.url`) with the values to copy in by hand.
2. Ask which file the person wants from the formats the form offers, and wait for the answer:
   - **한글 (.hwpx)**: opens in 한글 (Hancom Office) 2014 or later and 한컴오피스 웹. Most public offices use 한글. The older 한글
     format (.hwp) is not supported; a .hwpx file can be saved as .hwp in 한글.
   - **Word (.docx)**: opens in Microsoft Word, LibreOffice, Google Docs.
   - A form whose `formats` are `["md"]` is a writing template kept as Markdown, not a file: the engine draws it itself as **한글
     (.hwpx)** (engine 5 and later) or **Word (.docx)** in the same layout, or writes it as **text (.md)** to paste into an email or a
     message. Offer all three. If the engine is older than 5, offer Word and text only and say the 한글 file needs an update of this
     skill (or the plugin it came with). `get_form` gives the Markdown template whichever `format` you pass.
3. Call `get_form` with `formId`, the chosen `format`, `asOf` (the filing date) and `engine`. Tell the person which edition
   (`edition`, `effectiveFrom`) you are using.
4. Read `instructions` (the form's own 작성방법): it says what goes in each part and what must not be filled by the applicant.
   Then read `fill.guide` if it is there (`fields` mode only): the operator's 작성 지침 for this form, in Korean. It says what to ask
   first, which article decides which field (field ids in backticks), the order of computations and the last checks. Follow that
   order. It is a working order, not the rules: open every article it names with `get_article` (`asOf` = the date the form is about)
   and take rates, thresholds and deadlines from the article text, never from memory or from the guide.
5. `fill.mode` tells you how to fill:
   - `fields`: a field map exists. `fill.fields` lists each field id with its `kind`, `help` and allowed `options`.
   - `cells`: no map. `fill.tables` lists every cell by `table`, `row`, `col` with its `text`, check boxes (`boxes`), how many
     `lines` fit and about how many Korean characters fit on one line (`chars`). Blank cells next to a label are where values go.
   - `update-required`: the engine is too old. Ask the person to update this skill (or the plugin it came with), and do not fill.
   - `pending` (also when the edition was withdrawn: `status: "withdrawn"`): the edition in force is not prepared. Tell the person,
     give the official PDF if there is one (`files.pdf.url`), and do not fill. Do not use another edition instead.

## 2. Supporting documents (증빙서류)

Many forms need documents: some must be attached when the form is submitted, and some hold the facts the form asks for (amounts,
dates, addresses, areas). Settle both before you ask questions, so the person can gather them once.

1. **Make two lists.**
   - **To attach**: `attachments` from `get_form`, the 첨부서류 · 구비서류 part of `instructions`, and what `fill.guide` or an
     article it names says. Only what these sources say; do not add documents from memory. Keep the conditions they give ("감면을
     신청하는 경우", "대리인이 신청하는 경우").
   - **To fill from**: documents that hold the facts the fields ask for. `fill.guide` names them when the operator wrote it (which
     document fills which field). Otherwise judge from the field `help` texts which document the person is likely to have (a contract,
     a receipt, a certificate) and say this list is a suggestion.
2. **Tell the person both lists in one message**, before the questions: what each document is for, and that a document on the attach
   list goes to the office with the form. Name where to get an official certificate (정부24, 대법원 인터넷등기소, 위택스, 홈택스
   and the like) only when the form, the guide or the article names it; otherwise say the issuing office should be checked.
3. **Ask the person to share the documents they have**: the path of a file on this computer (PDF, image, .hwpx, .docx, text), or the
   text pasted into the chat. Never ask them to upload a document to a website or another service.
4. **Read each document in place and take only the values the form needs.** Then show what you took, field by field, with the
   document and the place in it each value came from, and ask the person to confirm or correct it before you fill. Do not repeat
   resident registration numbers or account numbers in chat: write that you will copy them as they appear in the document.
5. **If documents disagree** with each other or with what the person said (two amounts, two dates), ask; do not pick one.
6. **If a document is missing or unreadable** (a blurred scan, a page cut off), ask for the fact directly instead, and keep the
   document on the attach list if it must be attached anyway.
7. If you had to convert a document to read it (for example a PDF to text), delete the converted file afterwards.

## 3. Fill

Write the values as `references/values.md` describes, with the `sha256` and `ext` values from `get_form`. Give the values to the
engine without leaving a file behind:

- In a POSIX shell (bash, zsh, Git Bash) pass them on standard input with `--values -` and a quoted here-document, so no values file
  exists at all:

```
python3 ${CLAUDE_SKILL_DIR}/scripts/fill_form.py fill --template <files.template.sha256>.<files.template.ext> --map <fill.map.sha256>.json --values - --out <name>.<ext> <<'JSON'
{"schema": 1, "fields": {…}}
JSON
```

- In any other shell (PowerShell, cmd) write the values file in a temporary location and add `--delete-values yes`: the engine deletes
  the file when it ends, also when the fill fails. Do not pipe the values in PowerShell: it can turn Korean text into `?`, and the
  engine then refuses (`values-encoding`).

```
python3 ${CLAUDE_SKILL_DIR}/scripts/fill_form.py fill --template <files.template.sha256>.<files.template.ext> --map <fill.map.sha256>.json --values <temp>/values.json --delete-values yes --out <name>.<ext>
```

If a values file is left for any reason (the engine reports `values-not-deleted`, or you stopped before running it), delete it
yourself before you go on. Do not print the values, a values file or the command with the values in it back into the chat.

Leave out `--map` in `cells` mode. Save the output where the person can open it, usually the current working directory, with no
personal names in the file name. For a Markdown template (`files.template.ext` is `md`) give `--out <name>.hwpx`, `--out <name>.docx`
or `--out <name>.md`, as the person chose.

The engine downloads only the public form file and field map by their hash; nothing from the values is sent. It prints
`{"output", "filled", "warnings", "checks"}`. Exit code 1: a value does not fit the form (the error names the field, not the
value); fix the values and run again, never edit the form file by hand. 2: the form file could not be downloaded (check the
connection to https://mcp.agentledude.com). 3: the engine is too old; update this skill (or the plugin it came with).

- A warning with code `overflow` means the text may not fit its cell in 한글: shorten it if the form allows, otherwise tell the person.
- A warning with code `blank` (Markdown templates) names a field left empty, printed as a line to fill by hand.

`checks` lists the relations between cells that this form's field map declares (a total equals the sum of its parts). It is empty
when the map declares none, and there are none in `cells` mode.

- `failed` (exit code 1, code `check-failed`, nothing is written): the amounts you gave do not add up. Go back to the figures and
  where each came from, and recompute. Never change a number only to make the check pass.
- `skipped`: the check did not run (a cell it needs is blank or is not a number). Tell the person which one and why.
- `passed`: those cells agree with each other. It does not say an amount is right; the receiving office decides that.

If something changes after the form is filled (a fact, a date, an amount, a document that disagrees), do not patch the filled file:
correct the values, redo whatever was computed from them, and fill again.
