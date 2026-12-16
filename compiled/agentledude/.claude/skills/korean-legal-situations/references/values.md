<!-- from: .claude/skills/korean-legal-situations/references/values.md -->

# Values file (값 파일, schema 1)

One JSON object. Pass it to the engine on standard input (`--values -`) so that no file is written, or write it to a temporary
location and run the engine with `--delete-values yes`, which deletes the file when the engine ends, also when the fill fails.

```json
{
  "schema": 1,
  "fields": { "<field id>": "<value>" },
  "cells": [ { "table": 0, "row": 5, "col": 6, "op": "append", "value": "..." } ]
}
```

Use `fields` when `get_form` returned `fill.mode = "fields"`, and `cells` when it returned `"cells"`. You may add `cells` for a
cell the field map does not cover.

## fields (with a field map)

Each field's `kind` in `fill.fields` says what value it takes:

| kind | value | example |
|---|---|---|
| `set`, `append`, `prepend` | text | `"acquirer_name": "홍길동"` |
| `replace` | text that goes into the blank of the printed phrase | `"heavy_exclusion_item": "3"` |
| `check` | one of `options`, or a list of them | `"filing_timing": "within"` |
| `rows` | a list of objects, keys from `columns` (at most `maxRows`) | `"household": [{"relation": "본인", "name": "홍길동", "included": "in"}]` |
| `grid` | an object of rows, each an object of columns | `"taxes": {"acquisition": {"base": "700,000,000", "rate": "1.67%"}}` |

In `rows`, a column whose value in `columns` is a list is a check box: give one of those values.

## cells (without a field map)

Each item addresses one cell from `fill.tables`:

| op | what it does | keys |
|---|---|---|
| `set` | replaces the cell's text (use for blank cells) | `value` |
| `append` | adds the value after the label in the cell ("성명(법인명)" → "성명(법인명)  홍길동") | `value` |
| `prepend` | adds the value before the cell's text ("(서명 또는 인)" → "홍길동  (서명 또는 인)") | `value` |
| `check` | marks a box: `[ ]` → `[√]`, `□` → `■` | `label`, `marker` |

For `check`, take `label` from the cell's `boxes`: if the box comes before its words (`□ 여`), use the box's `after` text as `label`
with `"marker": "before"`; if it comes after (`특수관계인이 아닌 경우 [ ]`), use its `before` text with `"marker": "after"`.

## Writing values

- Amounts: whole won with commas ("550,000,000"). Rates with "%". Dates as the form prints them ("2026. 11. 13." or "2026년 11월 13일").
- Keep values within the cell: a cell with `lines: 1` takes one line of about `chars` Korean characters.
- `\n` in a value starts a new line inside the cell.
- Leave a field out rather than writing a guess. Fields you leave out stay as the form prints them.

## Checks and arithmetic

- A field map may declare relations between cells (`checks`: a total equals the sum of its parts, less what is subtracted). The
  engine checks them before it writes anything and lists each one in its output as `passed`, `skipped` or `failed`. Amounts are
  read as numbers after removing commas and `원`; a blank cell counts as nothing.
- `python3 fill_form.py multiply --base 700,000,000 --rate 1.67% --unit 10` multiplies in exact decimal arithmetic and prints the
  exact product, the product cut down to a multiple of `unit` (`down`) and rounded to it (`halfUp`). The engine knows no rate and no
  rounding rule: take the rate, the unit and which of the two applies from the statute, every time.
