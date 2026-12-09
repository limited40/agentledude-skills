#!/usr/bin/env python3
"""aGentleDude 서식 채우기 엔진: 공식 서식(.hwpx, .docx)에 값을 채우고, 서식의 모양은 그대로 둔다(docs/adr/0021).
공식 서식이 없는 서식은 Markdown 원본(.md)으로 오고, 채우면 .md나 .docx를 만든다(엔진 2, docs/adr/0022 2026-11-18 덧붙임). .hwpx는 엔진 5부터.
엔진 3(docs/adr/0021 2026-11-22 덧붙임): 값을 표준 입력으로 받거나 값 파일을 엔진이 지우고, 지도의 칸 관계 검사(checks)를 채우기 전에 하고,
곱셈 검산(multiply)을 한다.
엔진 4(docs/adr/0021 2026-12-04 덧붙임): docx의 표 안의 표도 hwpx처럼 문서 순서로 센다. 표 안에 표가 있는 docx의 지도는 엔진 4를 요구한다.
엔진 5(docs/adr/0022 2026-12-10 덧붙임): Markdown 원본을 한글 문서(.hwpx)로도 그린다. Word(.docx)와 같은 블록을 같은 모양으로 그린다.

Commands:
  python3 fill_form.py version
      {"engine": 5, "mapSchemas": [1], "valuesSchemas": [1]}
  python3 fill_form.py fill --template <sha256>.<hwpx|docx|md> [--map <sha256>.json] --values <values.json|-> --out <file>
      a .md template needs --map and writes --out <file>.hwpx (한글), <file>.docx (Word) or <file>.md (text)
      --values -              reads the values (UTF-8 JSON) from standard input, so no values file is written
      --delete-values yes     deletes the values file when the command ends, also when it fails
      {"output": "<file>", "filled": <n>, "warnings": [{"field", "code", "message"}], "checks": [{"id", "result", "message"}]}
      checks are the map's cell relations (a total equals the sum of its parts); result is passed | skipped | failed.
      A failed check ends with exit code 1 (code "check-failed") and nothing is written.
  python3 fill_form.py multiply --base <amount> --rate <rate> [--unit <n>]
      {"base", "rate", "exact", "unit", "down", "halfUp"}: base x rate in exact decimal arithmetic, cut to a multiple of unit
      (down) or rounded to it (halfUp). The engine knows no rate and no rounding rule: the caller reads the rate, the unit and which of the two applies from the rule itself.
  python3 fill_form.py cells --template <sha256>.<hwpx|docx|md>
      {"format": "hwpx", "tables": [{"table", "cells": [{"row", "col", "text", "boxes", "oneLine"}]}]}
      {"format": "md", "placeholders": [{"field", "column"}]}

--template and --map take the sha256 and extension that get_form returned. The engine looks for that file in its cache
(%LOCALAPPDATA%\\agentledude-forms or ~/.cache/agentledude-forms) and otherwise downloads it once from
https://mcp.agentledude.com/forms/<sha256>.<ext>, checking the hash. A path to an existing local file also works (for testing).
Only the hash and extension are sent; the values never leave this computer.

Values file (schema 1): {"schema": 1, "fields": {"<field id>": <value>}, "cells": [{"table", "row", "col", "op", "value"|"label"+"marker"}]}
  fields  need a field map (--map); the map's "fields" say what each id takes
  cells   address a cell directly (forms without a map, or cells the map does not cover);
          op is set | append | prepend | check (check marks the box next to "label"; "marker": "before" means the box comes first)

Exit codes: 0 ok (warnings in the JSON), 1 the values or map do not fit the form (fix and run again),
2 download or hash failure, 3 this engine is too old for the map or values (update the forms plugin).
Errors are also printed to stderr as one JSON line {"code", "message"}.

The engine reads and writes local files. Its only network access is fetch_by_hash (GET of a public form file by hash).
"""

import decimal
import hashlib
import json
import math
import os
import re
import sys
import zipfile
from xml.etree import ElementTree as ET

ENGINE = 5
CHECKS_ENGINE = 3  # 지도의 checks는 엔진 3부터 본다. 옛 엔진은 모르는 키라 그냥 지나친다.
NESTED_ENGINE = 4  # docx의 표 안의 표는 엔진 4부터 센다. 옛 엔진은 본문 바로 아래 표만 세어 표 번호가 달라진다.
MAP_SCHEMAS = [1]
VALUES_SCHEMAS = [1]
FORMS_BASE = "https://mcp.agentledude.com/forms"
FORMATS = ("hwpx", "docx")
TEMPLATES = FORMATS + ("md",)

XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
MARK = r"\[\s*\]|□"


class EngineError(Exception):
    """종료 코드와 함께 끝나는 오류: 1 값 · 지도가 서식에 맞지 않음, 2 받기 · 해시, 3 엔진이 오래됨."""

    def __init__(self, exit_code, code, message):
        super().__init__(message)
        self.exit_code = exit_code
        self.code = code


class ValuesError(EngineError):
    def __init__(self, message, code="values"):
        super().__init__(1, code, message)


# ---- 형식별 어댑터: 표 찾기, 칸 찾기, 칸의 글자 노드, 글 넣기, 칸 크기 ----

class Docx:
    W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
    parts = ["word/document.xml"]
    root_tag = r"<w:document\b[^>]*>"

    def tables(self, roots):
        """본문의 모든 표를 문서 순서로(표 안의 표는 그 바깥 표 바로 뒤에): hwpx와 같은 번호다. 엔진 3까지는 본문 바로 아래 표만 셌다.
        mc:Fallback(같은 글상자를 옛 Word용으로 한 번 더 적은 것) 안은 세지 않는다."""
        found = []

        def walk(el):
            for child in el:
                if child.tag == self.MC + "Fallback":
                    continue
                if child.tag == self.W + "tbl":
                    found.append(child)
                walk(child)

        walk(roots[0].find(self.W + "body"))
        return found

    def nested(self, roots):
        """표 안(또는 글상자 안)에 든 표가 있는가: 엔진 3까지는 그 표를 세지 않았다."""
        return len(self.tables(roots)) != len(roots[0].find(self.W + "body").findall(self.W + "tbl"))

    def cells(self, table):
        for r, tr in enumerate(table.findall(self.W + "tr")):
            col = 0
            for tc in tr.findall(self.W + "tc"):
                pr = tc.find(self.W + "tcPr")
                span = pr.find(self.W + "gridSpan") if pr is not None else None
                vmerge = pr.find(self.W + "vMerge") if pr is not None else None
                continued = vmerge is not None and vmerge.get(self.W + "val") in (None, "continue")
                yield r, col, tc, continued
                col += int(span.get(self.W + "val")) if span is not None else 1

    def texts(self, tc):
        # 칸 안의 글만(칸 안에 든 다른 표의 글은 제외, hwpx와 같다)
        return [t for t in own_nodes(tc) if t.tag == self.W + "t"]

    def paragraphs(self, tc):
        return tc.findall(self.W + "p")

    def runs(self, p):
        return p.findall(self.W + "r")

    def props_of(self, p):
        runs = self.runs(p)
        if runs and runs[0].find(self.W + "rPr") is not None:
            return runs[0].find(self.W + "rPr")
        ppr = p.find(self.W + "pPr")
        return ppr.find(self.W + "rPr") if ppr is not None else None

    def new_run(self, text, like_run=None, p=None):
        r = ET.Element(self.W + "r")
        props = like_run.find(self.W + "rPr") if like_run is not None else (self.props_of(p) if p is not None else None)
        if props is not None:
            r.append(ET.fromstring(ET.tostring(props)))
        for i, line in enumerate(str(text).split("\n")):
            if i:
                ET.SubElement(r, self.W + "br")
            t = ET.SubElement(r, self.W + "t")
            t.text = line
            t.set(XML_SPACE, "preserve")
        return r

    def is_run_content(self, child):
        return child.tag != self.W + "pPr"

    def __init__(self):
        self.unfit = set()  # 글자를 가장 작게 줄여도 한 줄에 들지 않는 칸

    def touched(self, p):
        pass

    def geometry(self, tc, table):
        """칸의 쓸 수 있는 너비 · 높이와 글자 크기(1em), 단위는 트윕. Word는 줄 높이를 늘리므로 높이는 없다."""
        pr = tc.find(self.W + "tcPr")
        width = pr.find(self.W + "tcW") if pr is not None else None
        room = None
        if width is not None and width.get(self.W + "type") in (None, "dxa"):
            mar = pr.find(self.W + "tcMar")
            margin = 230 if mar is None else sum(
                int(m.get(self.W + "w")) for side in ("left", "start", "right", "end")
                if (m := mar.find(self.W + side)) is not None)
            room = int(width.get(self.W + "w")) - margin
        size = None
        for el in tc.iter(self.W + "sz"):
            size = int(el.get(self.W + "val"))
            break
        em = (size or 20) * 10
        return {"width": room, "height": None, "em": em, "line": em * 1.2, "shrunk_min": id(tc) in self.unfit}

    def line_count(self, tc, table):
        return None  # Word는 줄 높이를 늘린다: 줄 수로 넘침을 보지 않는다

    def fit_one_line(self, tc, text):
        """칸 너비에 한 줄로 들어가도록 글자 크기를 줄인다(글자 폭은 어림한다)."""
        if "\n" in text:
            return
        pr = tc.find(self.W + "tcPr")
        width = pr.find(self.W + "tcW") if pr is not None else None
        if width is None or width.get(self.W + "type") not in (None, "dxa"):
            return
        margin = 0
        mar = pr.find(self.W + "tcMar")
        for side in ("left", "start", "right", "end"):
            m = mar.find(self.W + side) if mar is not None else None
            margin += int(m.get(self.W + "w")) if m is not None else 0
        if mar is None:
            margin = 230  # Word의 기본 칸 여백(양쪽 약 0.08인치)
        room = (int(width.get(self.W + "w")) - margin) * 0.9  # 어림이 모자라지 않게 여유를 둔다
        for run in tc.iter(self.W + "r"):
            rpr = run.find(self.W + "rPr")
            if rpr is None:
                rpr = ET.Element(self.W + "rPr")
                run.insert(0, rpr)
            sz = rpr.find(self.W + "sz")
            half_points = int(sz.get(self.W + "val")) if sz is not None else 20
            need = em_width(text) * half_points * 10  # 반 포인트 × 10 = 트윕
            if need <= room:
                continue
            if half_points * room / need < 12:
                self.unfit.add(id(tc))
            smaller = str(max(12, int(half_points * room / need)))
            for tag in ("sz", "szCs"):
                el = rpr.find(self.W + tag)
                if el is None:
                    el = ET.SubElement(rpr, self.W + tag)
                el.set(self.W + "val", smaller)


class Hwpx:
    HP = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"
    root_tag = r"<hs:sec\b[^>]*>"

    def __init__(self, names):
        self.parts = sorted((n for n in names if re.fullmatch(r"Contents/section\d+\.xml", n)), key=lambda n: int(re.search(r"\d+", n).group()))
        self.char_heights = {}  # 글자 모양 id -> 글자 크기(HWPUNIT, 1pt = 100)
        self.line_spacing = {}  # 문단 모양 id -> ("PERCENT", 퍼센트) | ("FIXED", HWPUNIT)

    def load_header(self, xml):
        for tag in re.findall(r"<hh:charPr\b[^>]*>", xml):
            ident, height = re.search(r'\bid="(\d+)"', tag), re.search(r'\bheight="(\d+)"', tag)
            if ident and height:
                self.char_heights[ident.group(1)] = int(height.group(1))
        for block in re.findall(r"<hh:paraPr\b.*?</hh:paraPr>", xml, re.S):
            ident = re.search(r'\bid="(\d+)"', block)
            spacing = re.search(r'<hh:lineSpacing\b[^>]*type="(\w+)"[^>]*value="(\d+)"', block)
            if ident and spacing:
                self.line_spacing[ident.group(1)] = (spacing.group(1), int(spacing.group(2)))

    def geometry(self, tc, table):
        """칸의 쓸 수 있는 너비 · 높이와 글자 크기(1em), 단위는 HWPUNIT. 한글은 서식을 열 때 칸 높이를 늘리지 않는다."""
        size = tc.find(self.HP + "cellSz")
        if tc.get("hasMargin") == "1":
            margin = tc.find(self.HP + "cellMargin")
        else:
            margin = table.find(self.HP + "inMargin")

        def side(name):
            return int(margin.get(name, 0)) if margin is not None else 0

        width = int(size.get("width", 0)) - side("left") - side("right") if size is not None else None
        height = int(size.get("height", 0)) - side("top") - side("bottom") if size is not None else None
        em = None
        for p in self.paragraphs(tc):
            for run in self.runs(p):
                em = self.char_heights.get(run.get("charPrIDRef"))
                if em and any((t.text or "").strip() for t in run.iter(self.HP + "t")):
                    break
            if em:
                break
        em = em or 1000
        paragraphs = self.paragraphs(tc)
        kind, value = self.line_spacing.get(paragraphs[0].get("paraPrIDRef") if paragraphs else None, ("PERCENT", 160))
        line = value if kind == "FIXED" else em * (value if kind == "PERCENT" else 160) / 100
        sub = tc.find(self.HP + "subList")
        return {"width": width, "height": height, "em": em, "line": line,
                "squeezed": sub is not None and sub.get("lineWrap") == "SQUEEZE"}

    def tables(self, roots):
        return [t for root in roots for t in root.iter(self.HP + "tbl")]

    def cells(self, table):
        for tr in table.findall(self.HP + "tr"):
            for tc in tr.findall(self.HP + "tc"):
                addr = tc.find(self.HP + "cellAddr")
                yield int(addr.get("rowAddr")), int(addr.get("colAddr")), tc, False

    def texts(self, tc):
        # 칸 안의 글만(칸 안에 든 다른 표의 글은 제외)
        out = []
        for p in self.paragraphs(tc):
            for run in self.runs(p):
                out.extend(run.findall(self.HP + "t"))
        return out

    def paragraphs(self, tc):
        sub = tc.find(self.HP + "subList")
        return sub.findall(self.HP + "p") if sub is not None else []

    def runs(self, p):
        return p.findall(self.HP + "run")

    def props_of(self, p):
        runs = self.runs(p)
        return runs[0].get("charPrIDRef") if runs else None

    def new_run(self, text, like_run=None, p=None):
        r = ET.Element(self.HP + "run")
        ref = like_run.get("charPrIDRef") if like_run is not None else (self.props_of(p) if p is not None else None)
        r.set("charPrIDRef", ref or "0")
        t = ET.SubElement(r, self.HP + "t")
        lines = str(text).split("\n")
        t.text = lines[0]
        for line in lines[1:]:
            br = ET.SubElement(t, self.HP + "lineBreak")
            br.tail = line
        return r

    def is_run_content(self, child):
        return child.tag == self.HP + "run"

    def touched(self, p):
        # 줄 배치 캐시를 지워 한글이 다시 배치하게 한다
        for seg in p.findall(self.HP + "linesegarray"):
            p.remove(seg)

    def _lines(self, p):
        """문단의 줄(명시적 줄바꿈 기준)마다 [폭(HWPUNIT), 첫 글자 크기, 끝 글자 크기]. 런마다 글자 크기가 다를 수 있다."""
        lines = [[0.0, None, None]]

        def add(text, em):
            if text:
                line = lines[-1]
                line[0] += em_width(text) * em
                line[1] = line[1] or em
                line[2] = em

        for run in self.runs(p):
            em = self.char_heights.get(run.get("charPrIDRef"), 1000)
            for t in run.findall(self.HP + "t"):
                add(t.text, em)
                for child in t:
                    if child.tag == self.HP + "lineBreak":
                        lines.append([0.0, None, None])
                    add(child.tail, em)
        return lines

    def _line_height(self, p, em):
        kind, value = self.line_spacing.get(p.get("paraPrIDRef"), ("PERCENT", 160))
        return value if kind == "FIXED" else em * (value if kind == "PERCENT" else 160) / 100

    def line_count(self, tc, table):
        """칸의 글이 차지할 줄 수(어림): 명시적 줄마다 칸 너비로 나눈 줄 수의 합."""
        g = self.geometry(tc, table)
        if not g["width"]:
            return None
        return sum(max(1, math.ceil(width / g["width"])) for p in self.paragraphs(tc) for width, _, _ in self._lines(p))

    def widest(self, tc):
        return max((w for p in self.paragraphs(tc) for w, _, _ in self._lines(p)), default=0.0)

    def fit_one_line(self, tc, text):
        # 칸 속성 "한 줄로 입력": 자간을 줄여 한 줄을 유지한다
        sub = tc.find(self.HP + "subList")
        if sub is not None and "\n" not in text:
            sub.set("lineWrap", "SQUEEZE")


def em_width(text):
    """글자 폭 어림(글자 크기 1 = 1). 한글 · 한자 1, 숫자 · 로마자 0.6, 쉼표 · 마침표 · 공백 0.35."""
    total = 0.0
    for ch in text:
        if ord(ch) >= 0x1100:
            total += 1.0
        elif ch in ",. ":
            total += 0.35
        elif ch in "%":
            total += 0.85
        else:
            total += 0.6
    return total


# ---- 형식과 상관없는 채우기 ----

class Form:
    def __init__(self, fmt, roots):
        self.f = fmt
        self.tables = fmt.tables(roots)
        # 표마다 어느 부분(XML 파일)에 있는지. 고친 부분만 다시 쓴다(고치지 않은 부분은 바이트 그대로 둔다).
        self.part_of = {id(t): i for i, root in enumerate(roots) for t in fmt.tables([root])}
        self.dirty = set()
        self.watch = []  # 이번 필드가 채운 (칸, 표)
        self.before = {}  # 칸 -> (원래 글 길이, 원래 줄 수): 넘침은 원래보다 늘어난 칸만 본다

    def cell(self, table, row, col):
        if table >= len(self.tables):
            raise ValuesError(f"no table {table} (the form has {len(self.tables)})")
        for r, c, tc, continued in self.f.cells(self.tables[table]):
            if r == row and c == col and not continued:
                self.dirty.add(self.part_of[id(self.tables[table])])
                self.watch.append((tc, self.tables[table]))
                if id(tc) not in self.before:
                    self.before[id(tc)] = (len(self.text_of(tc)), self.f.line_count(tc, self.tables[table]))
                return tc
        raise ValuesError(f"no cell at table {table}, row {row}, col {col}")

    def chars(self, tc):
        """칸 글자마다 (노드, 'text'|'tail', 위치). hwpx는 줄바꿈 뒤 글이 자식의 tail에 있다."""
        out = []
        for t in self.f.texts(tc):
            for i, _ in enumerate(t.text or ""):
                out.append((t, "text", i))
            for child in t:
                for i, _ in enumerate(child.tail or ""):
                    out.append((child, "tail", i))
        return out

    def text_of(self, tc):
        return "".join(getattr(node, attr)[i] for node, attr, i in self.chars(tc))

    def replace_span(self, tc, start, end, new):
        cs = self.chars(tc)
        if start >= len(cs):
            raise ValuesError("replace position outside the cell text")
        first = cs[start]
        drop = {}
        for node, attr, i in cs[start:end]:
            drop.setdefault((node, attr), set()).add(i)
        for (node, attr), indexes in drop.items():
            s = getattr(node, attr) or ""
            if (node, attr) == (first[0], first[1]):
                s = s[:first[2]] + new + "".join(ch for i, ch in enumerate(s) if i > first[2] and i not in indexes)
            else:
                s = "".join(ch for i, ch in enumerate(s) if i not in indexes)
            setattr(node, attr, s)
            if attr == "text" and node.tag.endswith("}t") and isinstance(self.f, Docx):
                node.set(XML_SPACE, "preserve")
        for p in self.f.paragraphs(tc):
            self.f.touched(p)

    def set_text(self, tc, value):
        paragraphs = self.f.paragraphs(tc)
        parent = list(tc.iter())
        first = paragraphs[0]
        container = next(el for el in parent if first in list(el))
        for p in paragraphs[1:]:
            container.remove(p)
        runs = self.f.runs(first)
        like = runs[0] if runs else None
        for child in list(first):
            if self.f.is_run_content(child):
                first.remove(child)
        new = self.f.new_run(value, like, first)
        index = next((i for i, child in enumerate(list(first)) if not self.f.is_run_content(child) and isinstance(self.f, Hwpx) and child.tag.endswith("linesegarray")), len(first))
        first.insert(index, new)
        self.f.touched(first)

    def has_text(self, run):
        return any((t.text or "").strip() for t in run.iter() if t.tag.endswith("}t"))

    def append_text(self, tc, value):
        paragraphs = [p for p in self.f.paragraphs(tc) if any(self.has_text(run) for run in self.f.runs(p))]
        last = (paragraphs or self.f.paragraphs(tc))[-1]
        runs = self.f.runs(last)
        # 글자 모양은 글이 있는 마지막 런을 따른다(빈 런은 모양이 다를 수 있다)
        like = next((run for run in reversed(runs) if self.has_text(run)), runs[-1] if runs else None)
        new = self.f.new_run("  " + str(value), like, last)
        position = list(last).index(runs[-1]) + 1 if runs else len(last)
        last.insert(position, new)
        self.f.touched(last)

    def prepend_text(self, tc, value):
        first = self.f.paragraphs(tc)[0]
        runs = self.f.runs(first)
        like = next((run for run in runs if self.has_text(run)), runs[0] if runs else None)
        new = self.f.new_run(str(value) + "  ", like, first)
        position = list(first).index(runs[0]) if runs else len(first)
        first.insert(position, new)
        self.f.touched(first)

    def check(self, tc, label, marker):
        text = self.text_of(tc)
        if label is None:
            m = re.search(MARK, text)
            span = m.span() if m else None
        elif marker == "after":
            m = re.search(re.escape(label) + r"\s*(" + MARK + ")", text)
            span = m.span(1) if m else None
        else:
            m = re.search("(" + MARK + r")\s*" + re.escape(label), text)
            span = m.span(1) if m else None
        if not span:
            raise ValuesError(f"no box for {label!r} in that cell (see the cell's boxes with the cells command)")
        box = text[span[0]:span[1]]
        self.replace_span(tc, span[0], span[1], "[√]" if box.startswith("[") else "■")

    def put(self, tc, value, spec, column):
        self.set_text(tc, value)
        one_line = spec.get("oneLine")
        if one_line is True or (isinstance(one_line, list) and column in one_line):
            self.f.fit_one_line(tc, str(value))

    def fill(self, spec, value, name):
        kind = spec["kind"]
        if kind in ("set", "append", "prepend", "replace"):
            tc = self.cell(spec["table"], spec["row"], spec["col"])
            if kind == "set":
                self.set_text(tc, value)
                if spec.get("oneLine"):
                    self.f.fit_one_line(tc, str(value))
            elif kind == "append":
                self.append_text(tc, value)
            elif kind == "prepend":
                self.prepend_text(tc, value)
            else:
                text = self.text_of(tc)
                at = text.find(spec["find"])
                if at < 0:
                    raise ValuesError(f"{name}: {spec['find']!r} not found")
                self.replace_span(tc, at, at + len(spec["find"]), spec["template"].replace("{value}", str(value)))
        elif kind == "check":
            for v in value if isinstance(value, list) else [value]:
                if v not in spec["options"]:
                    raise ValuesError(f"{name}: unknown option (choose from {sorted(spec['options'])})")
                o = spec["options"][v]
                self.check(self.cell(o["table"], o["row"], o["col"]), o.get("label"), o.get("marker", "before"))
        elif kind == "rows":
            if len(value) > len(spec["rows"]):
                raise ValuesError(f"{name}: {len(value)} rows given, the form has {len(spec['rows'])} (use an attached sheet for the rest)")
            for row, item in zip(spec["rows"], value):
                for key, v in item.items():
                    if key not in spec["columns"]:
                        raise ValuesError(f"{name}: unknown column {key!r}")
                    col = spec["columns"][key]
                    if isinstance(col, dict):
                        if v not in col["check"]:
                            raise ValuesError(f"{name}.{key}: unknown option (choose from {sorted(col['check'])})")
                        self.check(self.cell(spec["table"], row, col["col"]), col["check"][v], col.get("marker", "before"))
                    elif v not in (None, ""):
                        self.put(self.cell(spec["table"], row, col), v, spec, key)
        elif kind == "grid":
            for row_key, columns in value.items():
                if row_key not in spec["rows"]:
                    raise ValuesError(f"{name}: unknown row {row_key!r}")
                for col_key, v in columns.items():
                    if col_key not in spec["columns"]:
                        raise ValuesError(f"{name}: unknown column {col_key!r}")
                    if v not in (None, ""):
                        self.put(self.cell(spec["table"], spec["rows"][row_key], spec["columns"][col_key]), v, spec, col_key)
        else:
            raise ValuesError(f"{name}: unknown kind {kind!r}")


# ---- Markdown 원본 서식(파일 없는 서식, 엔진 2) ----
# 공식 서식이 없는 서식(사직서, 내용증명 등)은 hwpx · docx 대신 Markdown 원본(form.md)과 지도(format "md")로 낸다. 값 자리는 중괄호 두 겹 안의 필드 이름(예: 여는 중괄호 둘 + name + 닫는 중괄호 둘),
# 반복 행은 필드 이름 뒤에 .열 이름을 붙인 자리가 든 줄 하나(표의 한 행이나 목록 한 줄)이고 항목마다 되풀이한다. 줄 끝의 {.right} · {.center}는 맞춤이다.
# 채우면 채운 Markdown(.md)이나 그것을 그린 Word 문서(.docx) · 한글 문서(.hwpx)를 쓴다. 둘 다 이 엔진이 직접 만드는 최소 꾸러미다(WordprocessingML, OWPML).

PLACEHOLDER = re.compile(r"\{\{\s*([a-z][a-z0-9_]*)(?:\.([a-z][a-z0-9_]*))?\s*\}\}")
ALIGN = re.compile(r"\s*\{\.(right|center)\}\s*$")
BLANK = "＿＿＿＿＿＿"
MD_KINDS = ("set", "check", "rows")
MD_DRAWN = ("docx", "hwpx")  # Markdown 원본을 그려 내는 문서 형식. hwpx는 엔진 5부터


def md_placeholders(text):
    """원본의 값 자리를 나온 차례로(같은 자리는 한 번): [{"field", "column"}]."""
    seen, out = set(), []
    for m in PLACEHOLDER.finditer(text):
        key = (m.group(1), m.group(2))
        if key not in seen:
            seen.add(key)
            out.append({"field": m.group(1), "column": m.group(2)})
    return out


def slot(name):
    """값 자리 하나의 글(오류 문구용)."""
    return "{" * 2 + name + "}" * 2


def md_map_errors(text, fields):
    """지도와 원본이 맞는가: 원본의 자리마다 지도에 필드가 있고, 지도의 필드마다 원본에 자리가 있고, 종류에 맞는 자리인가."""
    errors = []
    used = {}
    for p in md_placeholders(text):
        used.setdefault(p["field"], set()).add(p["column"])
    for name, columns in used.items():
        spec = fields.get(name)
        if spec is None:
            errors.append(f"{slot(name)} in form.md has no field in the map")
            continue
        kind = spec.get("kind")
        if kind not in MD_KINDS:
            errors.append(f"{name}: kind {kind!r} is not used with form.md (set, check, rows)")
        elif kind == "rows":
            if None in columns:
                errors.append(f"{name}: a rows field is written {slot(name + '.<column>')} in form.md")
            for column in sorted(c for c in columns if c is not None):
                if column not in (spec.get("columns") or {}):
                    errors.append(f"{name}.{column}: no such column in the map")
        elif any(c is not None for c in columns):
            errors.append(f"{name}: only a rows field takes a column ({slot(name + '.…')})")
        elif kind == "check" and not isinstance(spec.get("options"), dict):
            errors.append(f"{name}: a check field needs options")
    for name in fields:
        if name not in used:
            errors.append(f"{name}: the map field has no place in form.md")
    for line in text.split("\n"):
        rows = {m.group(1) for m in PLACEHOLDER.finditer(line) if m.group(2)}
        if len(rows) > 1:
            errors.append(f"one line repeats two rows fields ({', '.join(sorted(rows))})")
    return errors


def md_escape(value, in_table, escape=True):
    """값을 Markdown 글자로. escape면 서식 문자가 서식으로 읽히지 않게 앞에 \\를 붙인다(docx로 그릴 때. .md로 낼 때는 값을 그대로 둔다).
    표 안에서는 줄바꿈을 <br>로, |는 늘 \\|로(표 칸이 나뉘지 않게)."""
    s = str(value).replace("\r\n", "\n")
    if escape:
        s = re.sub(r"([\\*_`])", r"\\\1", s)
    if in_table:
        s = s.replace("|", "\\|")
    lines = s.split("\n")
    if escape:
        lines = [re.sub(r"^(\s*)([#>+\-])", r"\1\\\2", line) for line in lines]
    return "<br>".join(lines) if in_table else "\n".join(lines)


class MarkdownForm:
    def __init__(self, text):
        self.text = text.replace("\r\n", "\n")

    @staticmethod
    def option_text(name, spec, value):
        options = spec.get("options") or {}
        if value not in options:
            raise ValuesError(f"{name}: unknown option (choose from {sorted(options)})")
        o = options[value]
        return o.get("text", value) if isinstance(o, dict) else str(o)

    def cell_value(self, name, spec, column, value):
        col = (spec.get("columns") or {}).get(column)
        if isinstance(col, dict) and "check" in col:
            if value not in col["check"]:
                raise ValuesError(f"{name}.{column}: unknown option (choose from {sorted(col['check'])})")
            o = col["check"][value]
            return o.get("text", value) if isinstance(o, dict) else str(o)
        return value

    def fill(self, fields, given, escape=True):
        """값을 넣은 Markdown과 빈 자리(필드 이름 목록). escape는 md_escape의 것이다."""
        for name, value in given.items():
            spec = fields[name]
            if spec.get("kind") == "rows" and value not in (None, "", []):
                if not isinstance(value, list) or not all(isinstance(v, dict) for v in value):
                    raise ValuesError(f"{name}: a rows field takes a list of objects")
                limit = spec.get("max")
                if isinstance(limit, int) and len(value) > limit:
                    raise ValuesError(f"{name}: {len(value)} rows given, the form takes {limit}")
                for item in value:
                    for key in item:
                        if key not in (spec.get("columns") or {}):
                            raise ValuesError(f"{name}: unknown column {key!r}")
        blank = []

        def put(m, item, in_table):
            name, column = m.group(1), m.group(2)
            spec = fields.get(name) or {}
            if column is not None:
                value = (item or {}).get(column)
                if value not in (None, ""):
                    value = self.cell_value(name, spec, column, value)
            else:
                value = given.get(name)
                if spec.get("kind") == "check" and value not in (None, "", []):
                    texts = [self.option_text(name, spec, v) for v in (value if isinstance(value, list) else [value])]
                    # 글이 빈 선택지("넣지 않음")를 고르면 그 자리는 비운다(빈칸 밑줄도, blank 경고도 없다).
                    if not any(texts):
                        return ""
                    value = ", ".join(t for t in texts if t)
            if value in (None, "", [], {}):
                if name not in blank:
                    blank.append(name)
                return BLANK
            return md_escape(value, in_table, escape)

        out = []
        for line in self.text.split("\n"):
            in_table = line.lstrip().startswith("|")
            rows = [m.group(1) for m in PLACEHOLDER.finditer(line) if m.group(2)]
            if rows:
                items = given.get(rows[0]) or [None]
                for item in items:
                    out.append(PLACEHOLDER.sub(lambda m, item=item: put(m, item, in_table), line))
            else:
                out.append(PLACEHOLDER.sub(lambda m: put(m, None, in_table), line))
        return "\n".join(out), blank


def md_plain(text):
    """채운 Markdown에서 맞춤 표시({.right})를 뺀다(.md로 낼 때)."""
    return "\n".join(ALIGN.sub("", line) for line in text.split("\n"))


# Markdown을 Word 문서로. 제목(# ~ ###), 문단(줄마다 줄바꿈), 목록(-, 1.), 표(| … |), 구분선(---), 굵게(**…**), 맞춤({.right} · {.center})만 다룬다.

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
PAGE_WIDTH = 9638  # A4(11906) − 좌우 여백(1134 × 2), twip


def _xml(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _inline(text):
    """글 한 줄을 런 목록 XML로: **굵게**, \\ 이스케이프, <br>."""
    runs, bold, buf, i = [], False, "", 0

    def flush():
        nonlocal buf
        if buf:
            props = "<w:rPr><w:b/></w:rPr>" if bold else ""
            runs.append(f'<w:r>{props}<w:t xml:space="preserve">{_xml(buf)}</w:t></w:r>')
            buf = ""

    while i < len(text):
        if text.startswith("\\", i) and i + 1 < len(text):
            buf += text[i + 1]
            i += 2
        elif text.startswith("**", i):
            flush()
            bold = not bold
            i += 2
        elif text.startswith("<br>", i):
            flush()
            runs.append("<w:r><w:br/></w:r>")
            i += 4
        else:
            buf += text[i]
            i += 1
    flush()
    return "".join(runs)


def _paragraph(lines, style=None, align=None, indent=False):
    props = ""
    if style:
        props += f'<w:pStyle w:val="{style}"/>'
    if indent:
        props += '<w:ind w:left="400" w:hanging="300"/>'
    if align:
        props += f'<w:jc w:val="{"right" if align == "right" else "center"}"/>'
    body = '<w:r><w:br/></w:r>'.join(_inline(line) for line in lines)
    return f"<w:p>{'<w:pPr>' + props + '</w:pPr>' if props else ''}{body}</w:p>"


def _split_row(line):
    s = line.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") and not s.endswith("\\|") else s
    cells, buf, i = [], "", 0
    while i < len(s):
        if s.startswith("\\|", i):
            buf += "\\|"
            i += 2
        elif s[i] == "|":
            cells.append(buf.strip())
            buf = ""
            i += 1
        else:
            buf += s[i]
            i += 1
    cells.append(buf.strip())
    return cells


def _table(rows, header):
    columns = max(len(r) for r in rows)
    width = PAGE_WIDTH // columns
    border = "".join(f'<w:{side} w:val="single" w:sz="4" w:space="0" w:color="000000"/>' for side in ("top", "left", "bottom", "right", "insideH", "insideV"))
    out = [f'<w:tbl><w:tblPr><w:tblW w:w="{PAGE_WIDTH}" w:type="dxa"/><w:tblBorders>{border}</w:tblBorders>'
           '<w:tblCellMar><w:left w:w="100" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>']
    out += [f'<w:gridCol w:w="{width}"/>' for _ in range(columns)]
    out.append("</w:tblGrid>")
    for r, cells in enumerate(rows):
        out.append("<w:tr>")
        for c in range(columns):
            text = cells[c] if c < len(cells) else ""
            if r == 0 and header:
                text = f"**{text}**" if text else text
            out.append(f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/></w:tcPr>{_paragraph([text])}</w:tc>')
        out.append("</w:tr>")
    out.append("</w:tbl>")
    return "".join(out)



def md_blocks(text):
    """Markdown 블록을 차례로: ("heading", 단계, 글, 맞춤) · ("rule",) · ("table", 행들, 머리 행) · ("item", 글, 맞춤) · ("para", 줄들, 맞춤).
    docx와 hwpx가 같은 블록을 그린다."""
    lines = text.split("\n")
    out, para, para_align, i = [], [], None, 0

    def flush():
        nonlocal para, para_align
        if para:
            out.append(("para", para, para_align))
        para, para_align = [], None

    while i < len(lines):
        raw = lines[i]
        m = ALIGN.search(raw)
        align = m.group(1) if m else None
        line = ALIGN.sub("", raw)
        stripped = line.strip()
        if not stripped:
            flush()
            i += 1
            continue
        heading = re.match(r"^(#{1,3})\s+(.*)$", stripped)
        if heading:
            flush()
            out.append(("heading", len(heading.group(1)), heading.group(2), align))
            i += 1
            continue
        if re.match(r"^(-{3,}|\*{3,}|_{3,})$", stripped):
            flush()
            out.append(("rule",))
            i += 1
            continue
        if stripped.startswith("|"):
            flush()
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i])
                i += 1
            rows = [_split_row(b) for b in block]
            header = len(rows) > 1 and all(re.match(r"^:?-{2,}:?$", c.strip()) for c in rows[1] if c.strip())
            if header:
                rows = [rows[0]] + rows[2:]
            out.append(("table", rows, header))
            continue
        item = re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$", line)
        if item:
            flush()
            mark = "•" if item.group(2) in "-*+" else item.group(2)
            out.append(("item", f"{mark} {item.group(3)}", align))
            i += 1
            continue
        if para and align != para_align:
            flush()
        para_align = align
        para.append(stripped)
        i += 1
    flush()
    return out


def md_to_docx_body(text):
    """Markdown 블록을 본문 XML로."""
    out = []
    for block in md_blocks(text):
        kind = block[0]
        if kind == "heading":
            out.append(_paragraph([block[2]], style=f"Heading{block[1]}", align=block[3]))
        elif kind == "rule":
            out.append("<w:p/>")
        elif kind == "table":
            out.append(_table(block[1], block[2]))
            out.append("<w:p/>")
        elif kind == "item":
            out.append(_paragraph([block[1]], align=block[2], indent=True))
        else:
            out.append(_paragraph(block[1], align=block[2]))
    return "".join(out)


DOCX_STYLES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    f'<w:styles xmlns:w="{W_NS}">'
    '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Malgun Gothic" w:hAnsi="Malgun Gothic" w:eastAsia="맑은 고딕" w:cs="Malgun Gothic"/>'
    '<w:sz w:val="22"/><w:szCs w:val="22"/><w:lang w:val="ko-KR" w:eastAsia="ko-KR"/></w:rPr></w:rPrDefault>'
    '<w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="300" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
    '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
    '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/>'
    '<w:pPr><w:jc w:val="center"/><w:spacing w:before="240" w:after="360"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:sz w:val="36"/><w:szCs w:val="36"/></w:rPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/>'
    '<w:pPr><w:spacing w:before="240" w:after="120"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:b/><w:sz w:val="26"/><w:szCs w:val="26"/></w:rPr></w:style>'
    '<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/>'
    '<w:pPr><w:spacing w:before="160" w:after="80"/><w:outlineLvl w:val="2"/></w:pPr><w:rPr><w:b/><w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr></w:style>'
    "</w:styles>"
)

DOCX_PARTS = {
    "[Content_Types].xml": (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        "</Types>"
    ),
    "_rels/.rels": (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        "</Relationships>"
    ),
    "word/_rels/document.xml.rels": (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        "</Relationships>"
    ),
    "word/styles.xml": DOCX_STYLES,
}


def md_to_docx(text, output):
    """채운 Markdown을 Word 문서로 쓴다. 같은 글이면 같은 바이트다(zip 시각을 고정한다)."""
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:document xmlns:w="{W_NS}"><w:body>{md_to_docx_body(text)}'
        '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1418" w:right="1134" w:bottom="1418" w:left="1134" w:header="851" w:footer="992" w:gutter="0"/></w:sectPr>'
        "</w:body></w:document>"
    )
    parts = dict(DOCX_PARTS)
    parts["word/document.xml"] = document
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as dst:
        for name in ("[Content_Types].xml", "_rels/.rels", "word/document.xml", "word/_rels/document.xml.rels", "word/styles.xml"):
            dst.writestr(zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0)), parts[name].encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)


# Markdown을 한글 문서(.hwpx, OWPML)로. docx와 같은 블록(md_blocks)을 그린다(엔진 5). 한글이 저장한 파일을 줄여 만든 최소 꾸러미이고,
# 줄 배치(linesegarray)는 쓰지 않는다: 한글이 열 때 다시 계산한다. 단위는 HWPUNIT(1pt = 100).

HWPML = {
    "ha": "http://www.hancom.co.kr/hwpml/2011/app",
    "hp": "http://www.hancom.co.kr/hwpml/2011/paragraph",
    "hs": "http://www.hancom.co.kr/hwpml/2011/section",
    "hc": "http://www.hancom.co.kr/hwpml/2011/core",
    "hh": "http://www.hancom.co.kr/hwpml/2011/head",
}
HWPX_NS = " ".join(f'xmlns:{k}="{v}"' for k, v in HWPML.items())
HWPX_PAGE = {"width": 59528, "height": 84188, "left": 5669, "right": 5669, "top": 7087, "bottom": 7087}  # A4, 여백은 docx와 같다
HWPX_TEXT_WIDTH = HWPX_PAGE["width"] - HWPX_PAGE["left"] - HWPX_PAGE["right"]
HWPX_LANGS = ("HANGUL", "LATIN", "HANJA", "JAPANESE", "OTHER", "SYMBOL", "USER")
# 글자 모양: 0 본문, 1 굵게, 2 제목 1, 3 제목 2, 4 제목 3. (높이, 굵게)
HWPX_CHARS = ((1100, False), (1100, True), (1800, True), (1300, True), (1100, True))
HWPX_HEADING_CHAR = {1: 2, 2: 3, 3: 4}
# 문단 모양은 (맞춤, 왼쪽 여백, 첫 줄, 위, 아래)이고 쓰인 차례로 번호를 붙인다. 0은 본문.
HWPX_ALIGN = {None: "JUSTIFY", "right": "RIGHT", "center": "CENTER"}
HWPX_HEADING_PARA = {1: ("center", 0, 0, 1200, 1800), 2: (None, 0, 0, 1200, 600), 3: (None, 0, 0, 800, 400)}


class HwpxBody:
    def __init__(self):
        self.paras = [(None, 0, 0, 0, 600)]

    def para_id(self, align=None, left=0, indent=0, prev=0, after=600):
        key = (align, left, indent, prev, after)
        if key not in self.paras:
            self.paras.append(key)
        return self.paras.index(key)

    @staticmethod
    def runs(text, char=0):
        """글 한 줄을 런으로: **굵게**(본문 글자일 때), \\ 이스케이프, <br>."""
        out, bold, buf, i = [], False, "", 0

        def flush():
            nonlocal buf
            if buf:
                c = 1 if bold and char == 0 else char
                out.append(f'<hp:run charPrIDRef="{c}"><hp:t>{_xml(buf)}</hp:t></hp:run>')
                buf = ""

        while i < len(text):
            if text.startswith("\\", i) and i + 1 < len(text):
                buf += text[i + 1]
                i += 2
            elif text.startswith("**", i):
                flush()
                bold = not bold
                i += 2
            elif text.startswith("<br>", i):
                flush()
                out.append(f'<hp:run charPrIDRef="{char}"><hp:t><hp:lineBreak/></hp:t></hp:run>')
                i += 4
            else:
                buf += text[i]
                i += 1
        flush()
        return "".join(out)

    def paragraph(self, lines, para=0, char=0):
        breaks = f'<hp:run charPrIDRef="{char}"><hp:t><hp:lineBreak/></hp:t></hp:run>'
        body = breaks.join(self.runs(line, char) for line in lines) or f'<hp:run charPrIDRef="{char}"/>'
        return f'<hp:p id="0" paraPrIDRef="{para}" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0">{body}</hp:p>'

    def table(self, rows, header):
        columns = max(len(r) for r in rows)
        width = HWPX_TEXT_WIDTH // columns
        height = 1000
        cell_para = self.para_id(after=0)
        out = [f'<hp:tbl id="0" zOrder="0" numberingType="TABLE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" lock="0" dropcapstyle="None" '
               f'pageBreak="CELL" repeatHeader="{1 if header else 0}" rowCnt="{len(rows)}" colCnt="{columns}" cellSpacing="0" borderFillIDRef="3" noAdjust="0">'
               f'<hp:sz width="{width * columns}" widthRelTo="ABSOLUTE" height="{height * len(rows)}" heightRelTo="ABSOLUTE" protect="0"/>'
               '<hp:pos treatAsChar="1" affectLSpacing="0" flowWithText="1" allowOverlap="0" holdAnchorAndSO="0" vertRelTo="PARA" horzRelTo="COLUMN" '
               'vertAlign="TOP" horzAlign="LEFT" vertOffset="0" horzOffset="0"/>'
               '<hp:outMargin left="0" right="0" top="0" bottom="0"/><hp:inMargin left="510" right="510" top="141" bottom="141"/>']
        for r, cells in enumerate(rows):
            out.append("<hp:tr>")
            for c in range(columns):
                text = cells[c] if c < len(cells) else ""
                char = 1 if r == 0 and header else 0
                out.append(f'<hp:tc name="" header="{1 if r == 0 and header else 0}" hasMargin="0" protect="0" editable="0" dirty="0" borderFillIDRef="3">'
                           '<hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" vertAlign="CENTER" linkListIDRef="0" linkListNextIDRef="0" '
                           'textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">'
                           f'{self.paragraph([text], cell_para, char)}</hp:subList>'
                           f'<hp:cellAddr colAddr="{c}" rowAddr="{r}"/><hp:cellSpan colSpan="1" rowSpan="1"/>'
                           f'<hp:cellSz width="{width}" height="{height}"/><hp:cellMargin left="510" right="510" top="141" bottom="141"/></hp:tc>')
            out.append("</hp:tr>")
        out.append("</hp:tbl>")
        return f'<hp:p id="0" paraPrIDRef="{cell_para}" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0"><hp:run charPrIDRef="0">{"".join(out)}<hp:t/></hp:run></hp:p>'

    def render(self, text):
        out = []
        for block in md_blocks(text):
            kind = block[0]
            if kind == "heading":
                align, left, indent, prev, after = HWPX_HEADING_PARA[block[1]]
                para = self.para_id(block[3] or align, left, indent, prev, after)
                out.append(self.paragraph([block[2]], para, HWPX_HEADING_CHAR[block[1]]))
            elif kind == "rule":
                out.append(self.paragraph([]))
            elif kind == "table":
                out.append(self.table(block[1], block[2]))
                out.append(self.paragraph([]))
            elif kind == "item":
                out.append(self.paragraph([block[1]], self.para_id(block[2], 1500, -1500)))
            else:
                out.append(self.paragraph(block[1], self.para_id(block[2])))
        if not out:
            out.append(self.paragraph([]))
        # 구역 설정(쪽 크기 · 여백)은 첫 문단의 첫 런에 둔다.
        p = HWPX_PAGE
        sec = ('<hp:run charPrIDRef="0"><hp:secPr id="" textDirection="HORIZONTAL" spaceColumns="1134" tabStop="8000" tabStopVal="4000" tabStopUnit="HWPUNIT" '
               'outlineShapeIDRef="0" memoShapeIDRef="0" textVerticalWidthHead="0" masterPageCnt="0">'
               '<hp:grid lineGrid="0" charGrid="0" wonggojiFormat="0"/><hp:startNum pageStartsOn="BOTH" page="0" pic="0" tbl="0" equation="0"/>'
               '<hp:visibility hideFirstHeader="0" hideFirstFooter="0" hideFirstMasterPage="0" border="SHOW_ALL" fill="SHOW_ALL" hideFirstPageNum="0" '
               'hideFirstEmptyLine="0" showLineNumber="0"/><hp:lineNumberShape restartType="0" countBy="0" distance="0" startNumber="0"/>'
               f'<hp:pagePr landscape="WIDELY" width="{p["width"]}" height="{p["height"]}" gutterType="LEFT_ONLY">'
               f'<hp:margin header="0" footer="0" gutter="0" left="{p["left"]}" right="{p["right"]}" top="{p["top"]}" bottom="{p["bottom"]}"/></hp:pagePr>'
               '<hp:footNotePr><hp:autoNumFormat type="DIGIT" userChar="" prefixChar="" suffixChar=")" supscript="0"/>'
               '<hp:noteLine length="-1" type="SOLID" width="0.12 mm" color="#000000"/><hp:noteSpacing betweenNotes="283" belowLine="567" aboveLine="850"/>'
               '<hp:numbering type="CONTINUOUS" newNum="1"/><hp:placement place="EACH_COLUMN" beneathText="0"/></hp:footNotePr>'
               '<hp:endNotePr><hp:autoNumFormat type="DIGIT" userChar="" prefixChar="" suffixChar=")" supscript="0"/>'
               '<hp:noteLine length="14692344" type="SOLID" width="0.12 mm" color="#000000"/><hp:noteSpacing betweenNotes="0" belowLine="567" aboveLine="850"/>'
               '<hp:numbering type="CONTINUOUS" newNum="1"/><hp:placement place="END_OF_DOCUMENT" beneathText="0"/></hp:endNotePr>'
               '<hp:pageBorderFill type="BOTH" borderFillIDRef="1" textBorder="PAPER" headerInside="0" footerInside="0" fillArea="PAPER">'
               '<hp:offset left="1417" right="1417" top="1417" bottom="1417"/></hp:pageBorderFill></hp:secPr>'
               '<hp:ctrl><hp:colPr id="" type="NEWSPAPER" layout="LEFT" colCount="1" sameSz="1" sameGap="0"/></hp:ctrl></hp:run>')
        first = out[0]
        cut = first.index(">") + 1
        out[0] = first[:cut] + sec + first[cut:]
        return "".join(out)

    def header(self):
        font = ('<hh:font id="0" face="맑은 고딕" type="TTF" isEmbedded="0"><hh:typeInfo familyType="FCAT_GOTHIC" weight="5" proportion="3" contrast="2" '
                'strokeVariation="0" armStyle="0" letterform="2" midline="0" xHeight="4"/></hh:font>')
        faces = "".join(f'<hh:fontface lang="{lang}" fontCnt="1">{font}</hh:fontface>' for lang in HWPX_LANGS)
        langs = lambda v: " ".join(f'{lang.lower()}="{v}"' for lang in HWPX_LANGS)

        def border_fill(id_, kind):
            sides = "".join(f'<hh:{side} type="{kind}" width="0.12 mm" color="#000000"/>' for side in ("leftBorder", "rightBorder", "topBorder", "bottomBorder"))
            return (f'<hh:borderFill id="{id_}" threeD="0" shadow="0" centerLine="NONE" breakCellSeparateLine="0">'
                    '<hh:slash type="NONE" Crooked="0" isCounter="0"/><hh:backSlash type="NONE" Crooked="0" isCounter="0"/>'
                    f'{sides}<hh:diagonal type="SOLID" width="0.1 mm" color="#000000"/></hh:borderFill>')

        chars = "".join(
            f'<hh:charPr id="{i}" height="{h}" textColor="#000000" shadeColor="none" useFontSpace="0" useKerning="0" symMark="NONE" borderFillIDRef="2">'
            f'<hh:fontRef {langs(0)}/><hh:ratio {langs(100)}/><hh:spacing {langs(0)}/><hh:relSz {langs(100)}/><hh:offset {langs(0)}/>'
            f'{"<hh:bold/>" if bold else ""}<hh:underline type="NONE" shape="SOLID" color="#000000"/><hh:strikeout shape="NONE" color="#000000"/>'
            '<hh:outline type="NONE"/><hh:shadow type="NONE" color="#B2B2B2" offsetX="10" offsetY="10"/></hh:charPr>'
            for i, (h, bold) in enumerate(HWPX_CHARS))
        paras = "".join(
            f'<hh:paraPr id="{i}" tabPrIDRef="0" condense="0" fontLineHeight="0" snapToGrid="1" suppressLineNumbers="0" checked="0">'
            f'<hh:align horizontal="{HWPX_ALIGN[align]}" vertical="BASELINE"/><hh:heading type="NONE" idRef="0" level="0"/>'
            '<hh:breakSetting breakLatinWord="KEEP_WORD" breakNonLatinWord="KEEP_WORD" widowOrphan="0" keepWithNext="0" keepLines="0" pageBreakBefore="0" lineWrap="BREAK"/>'
            '<hh:autoSpacing eAsianEng="0" eAsianNum="0"/>'
            f'<hh:margin><hc:intent value="{indent}" unit="HWPUNIT"/><hc:left value="{left}" unit="HWPUNIT"/><hc:right value="0" unit="HWPUNIT"/>'
            f'<hc:prev value="{prev}" unit="HWPUNIT"/><hc:next value="{after}" unit="HWPUNIT"/></hh:margin>'
            '<hh:lineSpacing type="PERCENT" value="160" unit="HWPUNIT"/>'
            '<hh:border borderFillIDRef="1" offsetLeft="0" offsetRight="0" offsetTop="0" offsetBottom="0" connect="0" ignoreMargin="0"/></hh:paraPr>'
            for i, (align, left, indent, prev, after) in enumerate(self.paras))
        return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                f'<hh:head {HWPX_NS} version="1.4" secCnt="1"><hh:beginNum page="1" footnote="1" endnote="1" pic="1" tbl="1" equation="1"/>'
                f'<hh:refList><hh:fontfaces itemCnt="{len(HWPX_LANGS)}">{faces}</hh:fontfaces>'
                f'<hh:borderFills itemCnt="3">{border_fill(1, "NONE")}{border_fill(2, "NONE")}{border_fill(3, "SOLID")}</hh:borderFills>'
                f'<hh:charProperties itemCnt="{len(HWPX_CHARS)}">{chars}</hh:charProperties>'
                '<hh:tabProperties itemCnt="1"><hh:tabPr id="0" autoTabLeft="0" autoTabRight="0"/></hh:tabProperties>'
                f'<hh:paraProperties itemCnt="{len(self.paras)}">{paras}</hh:paraProperties>'
                '<hh:styles itemCnt="1"><hh:style id="0" type="PARA" name="바탕글" engName="Normal" paraPrIDRef="0" charPrIDRef="0" nextStyleIDRef="0" '
                'langID="1042" lockForm="0"/></hh:styles></hh:refList>'
                '<hh:compatibleDocument targetProgram="HWP201X"><hh:layoutCompatibility/></hh:compatibleDocument>'
                '<hh:docOption><hh:linkinfo path="" pageInherit="0" footnoteInherit="0"/></hh:docOption></hh:head>')


HWPX_PARTS = {
    "mimetype": "application/hwp+zip",
    "version.xml": ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><hv:HCFVersion xmlns:hv="http://www.hancom.co.kr/hwpml/2011/version" '
                    'tagetApplication="WORDPROCESSOR" major="5" minor="0" micro="5" buildNumber="0" os="1" xmlVersion="1.4" '
                    'application="aGentleDude forms engine" appVersion="5"/>'),
    "META-INF/container.xml": ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><ocf:container xmlns:ocf="urn:oasis:names:tc:opendocument:xmlns:container" '
                               'xmlns:hpf="http://www.hancom.co.kr/schema/2011/hpf"><ocf:rootfiles><ocf:rootfile full-path="Contents/content.hpf" '
                               'media-type="application/hwpml-package+xml"/></ocf:rootfiles></ocf:container>'),
    "META-INF/manifest.xml": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><odf:manifest xmlns:odf="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0"/>',
    "Contents/content.hpf": ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><opf:package xmlns:opf="http://www.idpf.org/2007/opf/" '
                             'xmlns:dc="http://purl.org/dc/elements/1.1/" version="" unique-identifier="" id=""><opf:metadata><opf:title/>'
                             '<opf:language>ko</opf:language></opf:metadata><opf:manifest>'
                             '<opf:item id="header" href="Contents/header.xml" media-type="application/xml"/>'
                             '<opf:item id="section0" href="Contents/section0.xml" media-type="application/xml"/>'
                             '<opf:item id="settings" href="settings.xml" media-type="application/xml"/></opf:manifest>'
                             '<opf:spine><opf:itemref idref="header" linear="yes"/><opf:itemref idref="section0" linear="yes"/></opf:spine></opf:package>'),
    "settings.xml": ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><ha:HWPApplicationSetting xmlns:ha="http://www.hancom.co.kr/hwpml/2011/app" '
                     'xmlns:config="urn:oasis:names:tc:opendocument:xmlns:config:1.0"><ha:CaretPosition listIDRef="0" paraIDRef="0" pos="0"/></ha:HWPApplicationSetting>'),
}
HWPX_ORDER = ("mimetype", "version.xml", "META-INF/container.xml", "META-INF/manifest.xml", "Contents/content.hpf", "Contents/header.xml",
              "Contents/section0.xml", "settings.xml")


def md_to_hwpx(text, output):
    """채운 Markdown을 한글 문서(.hwpx)로 쓴다. 같은 글이면 같은 바이트다(zip 시각을 고정한다). mimetype은 맨 앞에 압축 없이 둔다."""
    body = HwpxBody()
    section = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
               f'<hs:sec {HWPX_NS}>{body.render(text)}</hs:sec>')
    parts = dict(HWPX_PARTS)
    parts["Contents/section0.xml"] = section
    parts["Contents/header.xml"] = body.header()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as dst:
        for name in HWPX_ORDER:
            kind = zipfile.ZIP_STORED if name == "mimetype" else zipfile.ZIP_DEFLATED
            dst.writestr(zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0)), parts[name].encode("utf-8"), compress_type=kind)


def read_markdown(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except UnicodeDecodeError as error:
        raise ValuesError(f"{path} is not UTF-8 text") from error


def fill_markdown(template, fields, given, output):
    """Markdown 원본을 채워 .md, .docx나 .hwpx로 쓴다. 경고는 빈 자리(blank)다."""
    text = read_markdown(template)
    errors = md_map_errors(text, fields)
    if errors:
        raise ValuesError("the field map does not fit form.md: " + "; ".join(errors), "map-invalid")
    ext = output.lower().rsplit(".", 1)[-1]
    filled, blank = MarkdownForm(text).fill(fields, given, escape=ext in MD_DRAWN)
    if ext == "docx":
        md_to_docx(filled, output)
    elif ext == "hwpx":
        md_to_hwpx(filled, output)
    else:
        with open(output, "w", encoding="utf-8", newline="\n") as f:
            f.write(md_plain(filled))
    return [{"field": name, "code": "blank", "message": f"{name} is empty; it is left as a blank to fill by hand"} for name in blank]


# ---- 칸 목록과 넘침 ----

def own_nodes(el):
    """el과 그 아래 노드를 문서 순서로. 안에 든 표(그 표의 칸은 따로 센다)는 건너뛴다."""
    yield el
    for child in el:
        if child.tag.endswith("}tbl"):
            continue
        yield from own_nodes(child)


def paragraph_texts(form, tc):
    """칸의 문단마다 글(문단 안 줄바꿈은 \\n). 칸 안에 든 표의 글은 넣지 않는다(그 표의 칸으로 따로 나온다)."""
    out = []
    for p in form.f.paragraphs(tc):
        parts = []
        for run in form.f.runs(p):
            for t in own_nodes(run):
                if t.tag.endswith("}t"):
                    parts.append(t.text or "")
                    for child in t:
                        parts.append(("\n" if child.tag.endswith("lineBreak") else "") + (child.tail or ""))
                elif t.tag.endswith("}br"):
                    parts.append("\n")
        out.append("".join(parts))
    return out


def boxes_of(text):
    """칸 글의 표시 자리([ ], □)와 그 앞뒤 글. check의 label과 marker로 쓴다."""
    boxes = []
    marks = list(re.finditer(MARK, text))
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        after = re.split(r"\s{2,}|\n|/|\]", text[m.end():end].strip())[0].strip(" ()")
        start = marks[i - 1].end() if i > 0 else 0
        before = re.split(r"\s{2,}|\n|\(", text[start:m.start()].rstrip())[-1].strip(" )")
        boxes.append({"mark": m.group(0), "after": after[:30], "before": before[-30:]})
    return boxes


# 한글 화면에서 본 것에 맞춘 여유: 칸 안쪽 높이의 1.1배까지는 보인다(그 위로는 다음 칸에 겹친다)
HEIGHT_SLACK = 1.1


def cell_listing(form):
    """칸 목록: 칸 주소, 글, 표시 자리, 들어가는 줄 수(lines)와 한 줄에 드는 한글 글자 수(chars, 어림)."""
    tables = []
    for ti, table in enumerate(form.tables):
        cells = []
        for r, c, tc, continued in form.f.cells(table):
            if continued:
                continue
            text = "\n".join(paragraph_texts(form, tc)).strip()
            g = form.f.geometry(tc, table)
            lines = max(1, round(g["height"] * HEIGHT_SLACK / g["line"])) if g["height"] and g["line"] else None
            chars = int(g["width"] / g["em"]) if g["width"] and g["em"] else None
            cells.append({"row": r, "col": c, "text": text, "boxes": boxes_of(text),
                          "lines": lines, "chars": chars, "oneLine": lines == 1})
        tables.append({"table": ti, "cells": cells})
    return tables


def overflow(form, tc, table):
    """채운 칸의 글이 칸을 넘칠 것 같은가(어림). 한글은 서식을 열 때 칸 높이를 늘리지 않는다(Word는 늘린다).
    글이 원래보다 길어진 칸만 본다. 원래 서식의 글이 차지하던 줄 수와 칸 높이에 드는 줄 수 가운데 큰 것보다 줄이 많아지면 넘친다고 본다
    (글 폭 어림의 오차가 원래 글과 채운 글에 똑같이 들어가므로 서로 지워진다)."""
    original_length, original_lines = form.before.get(id(tc), (0, None))
    if len(form.text_of(tc)) <= original_length:
        return False
    g = form.f.geometry(tc, table)
    if not g["width"] or not g["height"] or not g["line"]:
        return False
    if g.get("squeezed"):
        # 한 줄로 입력: 자간을 줄여 들어가는 정도를 넘어 두 배를 넘으면 경고한다
        return form.f.widest(tc) > g["width"] * 2
    lines = form.f.line_count(tc, table)
    if lines is None:
        return False
    capacity = max(1, round(g["height"] * HEIGHT_SLACK / g["line"]), original_lines or 1)
    # 한글은 행 높이를 조금 늘리기도 한다(같은 행의 다른 칸에 따라 다르다): 한 줄 넘는 것은 두고, 두 줄 이상 넘을 때만 경고한다
    return lines > capacity + 1


# ---- 파일 받기(유일한 네트워크 접근) ----

def cache_dir():
    configured = os.environ.get("AGENTLEDUDE_FORMS_CACHE")
    if configured:
        return configured
    if os.name == "nt" and os.environ.get("LOCALAPPDATA"):
        return os.path.join(os.environ["LOCALAPPDATA"], "agentledude-forms")
    return os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache"), "agentledude-forms")


def forms_base():
    base = os.environ.get("AGENTLEDUDE_FORMS_BASE", FORMS_BASE).rstrip("/")
    if not re.match(r"^(https://|http://localhost[:/]|http://127\.0\.0\.1[:/])", base + "/"):
        raise EngineError(2, "base", "AGENTLEDUDE_FORMS_BASE must be https:// or http://localhost")
    return base


def fetch_by_hash(sha256, ext):
    """공개 서식 파일 하나를 해시 이름으로 받는다. 요청에는 해시와 확장자만 실린다. 해시가 맞지 않으면 버린다."""
    import urllib.request

    url = f"{forms_base()}/{sha256}.{ext}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": f"agentledude-forms-engine/{ENGINE}"}), timeout=60) as response:
            data = response.read()
    except Exception as error:  # noqa: BLE001 - 받기 실패는 모두 종료 코드 2
        raise EngineError(2, "download", f"could not download {sha256}.{ext}: {error}") from error
    if hashlib.sha256(data).hexdigest() != sha256:
        raise EngineError(2, "hash", f"downloaded {sha256}.{ext} does not match its hash")
    return data


HASH_NAME = re.compile(r"^([0-9a-f]{64})\.(hwpx|docx|md|json)$")


def resolve(argument, kinds):
    """--template · --map 값을 로컬 파일 경로와 해시로 바꾼다: 있는 파일이면 그 파일, 아니면 캐시, 없으면 받는다."""
    if os.path.isfile(argument):
        with open(argument, "rb") as f:
            data = f.read()
        digest = hashlib.sha256(data).hexdigest()
        named = HASH_NAME.match(os.path.basename(argument).lower())
        if named and named.group(1) != digest:
            raise EngineError(2, "hash", f"{argument} does not match the hash in its name")
        ext = argument.rsplit(".", 1)[-1].lower()
        if ext not in kinds:
            raise ValuesError(f"{argument}: expected .{' or .'.join(kinds)}")
        return argument, digest
    named = HASH_NAME.match(argument.strip().lower())
    if not named or named.group(2) not in kinds:
        raise ValuesError(f"{argument!r} is neither a file nor <sha256>.{'|'.join(kinds)}")
    digest, ext = named.groups()
    folder = cache_dir()
    path = os.path.join(folder, f"{digest}.{ext}")
    if os.path.isfile(path):
        with open(path, "rb") as f:
            if hashlib.sha256(f.read()).hexdigest() == digest:
                return path, digest
    data = fetch_by_hash(digest, ext)
    os.makedirs(folder, exist_ok=True)
    temporary = path + ".part"
    with open(temporary, "wb") as f:
        f.write(data)
    os.replace(temporary, path)
    return path, digest


# ---- 열기와 쓰기 ----

def register_namespaces(xml):
    for prefix, uri in re.findall(r'xmlns:(\w+)="([^"]+)"', xml[:20000]):
        ET.register_namespace(prefix, uri)


def open_form(path):
    src = zipfile.ZipFile(path)
    names = src.namelist()
    if path.lower().endswith(".docx"):
        fmt = Docx()
    elif path.lower().endswith(".hwpx"):
        fmt = Hwpx(names)
        if "Contents/header.xml" in names:
            fmt.load_header(src.read("Contents/header.xml").decode("utf-8"))
    else:
        raise ValuesError("the template must be .docx or .hwpx (save a .hwp as .hwpx in 한글 first)")
    xmls = {name: src.read(name).decode("utf-8") for name in fmt.parts}
    for xml in xmls.values():
        register_namespaces(xml)
    roots = [ET.fromstring(xmls[name]) for name in fmt.parts]
    return src, fmt, xmls, roots


def write_form(src, fmt, xmls, roots, form, output):
    out = {}
    for index, (name, root) in enumerate(zip(fmt.parts, roots)):
        if index not in form.dirty:
            continue
        body = ET.tostring(root, encoding="unicode")
        # 원래 머리(XML 선언, 루트 태그의 모든 이름공간 선언)를 그대로 둔다: 선언 없는 접두사를 오류로 보는 프로그램이 있다.
        original = xmls[name]
        declaration = re.match(r"<\?xml[^>]*\?>\s*", original)
        root_tag = re.search(fmt.root_tag, original).group(0)
        body = re.sub(fmt.root_tag, lambda _: root_tag, body, count=1)
        out[name] = ((declaration.group(0) if declaration else "") + body).encode("utf-8")
    with zipfile.ZipFile(output, "w") as dst:
        for item in src.infolist():
            dst.writestr(item, out.get(item.filename, src.read(item.filename)), compress_type=item.compress_type)


# ---- 명령 ----

def load_json(path, what):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as error:
        raise ValuesError(f"cannot read the {what} {path}: {error}") from error


def load_values(path):
    """값 파일, 또는 "-"면 표준 입력(파일을 만들지 않는다). 표준 입력은 바이트로 읽어 UTF-8로만 푼다: Windows의 글자 표준 입력은
    로캘 코드 페이지라 한글이 깨진다."""
    if path != "-":
        return load_json(path, "values file")
    try:
        values = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError) as error:
        raise ValuesError(f"cannot read the values from standard input (UTF-8 JSON): {error}") from error
    # Windows PowerShell 5.1은 파이프로 넘기는 한글을 ?로 바꾼다. 그대로 채우면 서식에 ?가 들어가므로 막는다.
    if lost_text(values):
        raise ValuesError("the values lost their Korean text on the way in (?? where letters were): this shell cannot pipe UTF-8. "
                          "Write a values file instead and pass --delete-values yes", "values-encoding")
    return values


def lost_text(value):
    if isinstance(value, dict):
        return any(lost_text(v) for v in value.values())
    if isinstance(value, list):
        return any(lost_text(v) for v in value)
    return isinstance(value, str) and "??" in value


def discard_values(args):
    """--delete-values yes: 값 파일을 지운다(채우기가 실패해도). 지우지 못하면 그 사실을 돌려준다."""
    path = args.get("values")
    if args.get("delete-values") != "yes" or not path or path == "-":
        return None
    try:
        os.remove(path)
    except FileNotFoundError:
        return None
    except OSError as error:
        return {"field": "", "code": "values-not-deleted", "message": f"the values file could not be deleted ({type(error).__name__}); delete it by hand"}
    return None


# ---- 칸 관계 검사(엔진 3): 지도의 checks ----
# 서식이 스스로 정한 셈(합계 = 부분의 합, 합계 = 산출 - 감면 + 가산)만 지도에 적는다. 비율 · 한도 · 끝수 규칙 같은 바깥 규칙의 숫자는 지도에도 엔진에도 두지 않는다.
#   {"id": "taxes_computed", "sum": ["taxes.acquisition.computed", "taxes.education.computed"], "minus": [...], "equals": "taxes.total.computed", "help": "..."}
# 칸 가리키기: "필드"(글 필드), "필드.열"(rows: 그 열의 합), "필드.행.열"(grid).

CHECK_KEYS = {"id", "sum", "minus", "equals", "help"}
TEXT_KINDS = ("set", "append", "prepend", "replace")


def ref_error(fields, ref):
    """가리키는 칸이 지도에 있으면 None, 없으면 까닭."""
    if not isinstance(ref, str) or not ref:
        return "a cell reference is a string (field, field.column or field.row.column)"
    parts = ref.split(".")
    spec = fields.get(parts[0])
    if not isinstance(spec, dict):
        return f"{ref}: no field {parts[0]!r}"
    kind = spec.get("kind")
    if kind in TEXT_KINDS:
        return None if len(parts) == 1 else f"{ref}: a {kind} field has no rows or columns"
    if kind == "rows":
        if len(parts) != 2:
            return f"{ref}: a rows field is written field.column"
        col = (spec.get("columns") or {}).get(parts[1], KeyError)
        if col is KeyError:
            return f"{ref}: no column {parts[1]!r}"
        return f"{ref}: a check-box column is not a number" if isinstance(col, dict) else None
    if kind == "grid":
        if len(parts) != 3:
            return f"{ref}: a grid field is written field.row.column"
        if parts[1] not in (spec.get("rows") or {}):
            return f"{ref}: no row {parts[1]!r}"
        return None if parts[2] in (spec.get("columns") or {}) else f"{ref}: no column {parts[2]!r}"
    return f"{ref}: a {kind} field is not a number"


def checks_errors(field_map):
    """지도의 checks가 쓸 수 있는 모양인가(검사 서비스와 꾸러미 검사가 본다). 채울 때는 보지 않는다."""
    checks = field_map.get("checks")
    if checks is None:
        return []
    if not isinstance(checks, list):
        return ["checks must be a list"]
    errors = []
    if checks and (field_map.get("requires") or {}).get("engine", 1) < CHECKS_ENGINE:
        errors.append(f"a map with checks must require engine {CHECKS_ENGINE} or later (requires.engine): older engines skip the checks")
    fields = field_map.get("fields") or {}
    seen = set()
    for i, check in enumerate(checks):
        name = f"checks[{i}]"
        if not isinstance(check, dict):
            errors.append(f"{name}: must be an object")
            continue
        cid = check.get("id")
        if not isinstance(cid, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", cid):
            errors.append(f"{name}: needs an id (lowercase letters, digits and _)")
        elif cid in seen:
            errors.append(f"{name}: the id {cid!r} is used twice")
        else:
            seen.add(cid)
            name = f"checks[{cid}]"
        unknown = sorted(set(check) - CHECK_KEYS)
        if unknown:
            errors.append(f"{name}: unknown keys {unknown} (use {sorted(CHECK_KEYS)})")
        terms = check.get("sum")
        minus = check.get("minus", [])
        if not isinstance(terms, list) or not terms or not isinstance(minus, list):
            errors.append(f"{name}: sum is a list of cells with at least one, minus is a list")
            continue
        for ref in [*terms, *minus, check.get("equals")]:
            problem = ref_error(fields, ref)
            if problem:
                errors.append(f"{name}: {problem}")
    return errors


def number_of(value):
    """금액 글자("12,859,000", "12,859,000원", 12859000)를 Decimal로. 숫자가 아니면 None."""
    if isinstance(value, bool):
        return None
    text = re.sub(r"[,\s원]", "", str(value))
    if not re.fullmatch(r"[-+]?\d+(\.\d+)?", text):
        return None
    return decimal.Decimal(text)


def ref_values(given, ref):
    """가리키는 칸에 준 값들(빈 것은 뺀다)."""
    parts = ref.split(".")
    value = given.get(parts[0])
    if len(parts) == 2:
        values = [item.get(parts[1]) for item in value if isinstance(item, dict)] if isinstance(value, list) else []
    elif len(parts) == 3:
        row = value.get(parts[1]) if isinstance(value, dict) else None
        values = [row.get(parts[2])] if isinstance(row, dict) else []
    else:
        values = [value]
    return [v for v in values if v not in (None, "", [], {})]


def amount(number):
    return f"{number:,f}"


def run_checks(checks, given):
    """checks를 준 값으로 본다: [{"id", "result": passed | skipped | failed, "message"}].
    건너뛰는 것은 합계 칸이 비었거나, 부분이 모두 비었거나, 숫자가 아닌 글이 든 때뿐이고 까닭을 적는다(조용히 지나가면 검사한 것으로 읽힌다)."""
    results = []
    for check in checks or []:
        cid, target = check["id"], check["equals"]

        def done(result, message):
            results.append({"id": cid, "result": result, "message": message})

        expected = ref_values(given, target)
        parts = [(ref, sign, v) for sign, refs in ((1, check["sum"]), (-1, check.get("minus", []))) for ref in refs for v in ref_values(given, ref)]
        if not expected:
            done("skipped", f"{target} is blank")
            continue
        if not parts:
            done("skipped", "none of the cells it adds up is filled")
            continue
        words = [ref for ref, v in [(target, expected[0])] + [(ref, v) for ref, _, v in parts] if number_of(v) is None]
        if words:
            done("skipped", f"not a number: {', '.join(sorted(set(words)))}")
            continue
        total = sum((sign * number_of(v) for _, sign, v in parts), decimal.Decimal(0))
        formula = " + ".join(check["sum"]) + "".join(f" - {ref}" for ref in check.get("minus", []))
        if total == number_of(expected[0]):
            done("passed", f"{target} = {formula}")
        else:
            done("failed", f"{formula} = {amount(total)}, but {target} is {amount(number_of(expected[0]))}")
    return results


def command_multiply(args):
    """금액 x 비율 같은 곱셈의 검산. 규칙의 숫자는 모른다: 비율 · 끝수 단위 · 버림인지 반올림인지는 부르는 쪽이 그 규칙에서 읽어 정한다."""
    base, rate_text = number_of(args.get("base", "")), str(args.get("rate", "")).strip()
    percent = rate_text.endswith("%")
    rate = number_of(rate_text[:-1] if percent else rate_text)
    unit = number_of(args.get("unit", "1"))
    if base is None or rate is None:
        raise ValuesError("multiply needs --base <amount> and --rate <rate> (a rate like 1.67% or 0.0167)")
    if unit is None or unit <= 0 or unit != unit.to_integral_value():
        raise ValuesError("--unit is a positive whole number (the amount is cut or rounded to a multiple of it)")
    with decimal.localcontext() as context:
        context.prec = 60
        exact = base * rate / 100 if percent else base * rate
        down = (exact / unit).to_integral_value(rounding=decimal.ROUND_DOWN) * unit
        half_up = (exact / unit).to_integral_value(rounding=decimal.ROUND_HALF_UP) * unit
    return {"base": amount(base), "rate": rate_text, "exact": amount(exact.normalize() if exact != exact.to_integral_value() else exact.to_integral_value()),
            "unit": int(unit), "down": amount(down), "halfUp": amount(half_up)}


def nested_errors(template_path, field_map):
    """표 안의 표가 있는 docx의 지도는 엔진 4 이상을 요구해야 한다(검사 서비스와 꾸러미 검사가 본다). 옛 엔진은 그 표를 세지 않아
    다른 칸에 쓰거나 칸이 없다고 멈춘다. requires가 맞으면 옛 엔진은 engine-too-old로 멈추고 플러그인을 고치라고 알린다."""
    if not template_path.lower().endswith(".docx"):
        return []
    src, fmt, _, roots = open_form(template_path)
    src.close()
    if fmt.nested(roots) and (field_map.get("requires") or {}).get("engine", 1) < NESTED_ENGINE:
        return [f"the .docx has tables inside tables: its map must require engine {NESTED_ENGINE} or later (requires.engine); older engines count those tables differently"]
    return []


def check_map(field_map, template_hash, ext):
    schema = field_map.get("schema", 1)
    required = (field_map.get("requires") or {}).get("engine", 1)
    if schema not in MAP_SCHEMAS or required > ENGINE:
        raise EngineError(3, "engine-too-old",
                          f"this map needs engine {required} (schema {schema}); this engine is {ENGINE}. Update the forms plugin.")
    template = field_map.get("template")
    pinned = template.get("sha256") if isinstance(template, dict) else None
    if not pinned:
        raise ValuesError("the field map has no template hash (template.sha256); it is not a schema 1 map", "map-invalid")
    if pinned != template_hash:
        raise ValuesError("the field map belongs to another edition of the form (template hash differs)", "map-template-mismatch")
    if field_map.get("format") not in (None, ext):
        raise ValuesError(f"the field map is for .{field_map.get('format')}, the template is .{ext}", "map-format-mismatch")
    return field_map.get("fields") or {}


CELL_OPS = ("set", "append", "prepend", "check")


def fill_cells(form, ops):
    touched = []
    for i, op in enumerate(ops):
        name = f"cells[{i}]"
        try:
            table, row, col, kind = int(op["table"]), int(op["row"]), int(op["col"]), op["op"]
        except (KeyError, TypeError, ValueError) as error:
            raise ValuesError(f"{name}: needs table, row, col and op") from error
        if kind not in CELL_OPS:
            raise ValuesError(f"{name}: op must be one of {', '.join(CELL_OPS)}")
        tc = form.cell(table, row, col)
        if kind == "check":
            form.check(tc, op.get("label"), op.get("marker", "before"))
        else:
            value = op.get("value")
            if value in (None, ""):
                continue
            {"set": form.set_text, "append": form.append_text, "prepend": form.prepend_text}[kind](tc, str(value))
        touched.append((name, tc, form.tables[table]))
    return touched


def command_fill(args):
    """채우기. --delete-values yes면 끝날 때(실패해도) 값 파일을 지운다."""
    try:
        result = fill(args)
    except BaseException:
        discard_values(args)
        raise
    left = discard_values(args)
    if left:
        result["warnings"].append(left)
    return result


def fill(args):
    if not args.get("template") or not args.get("values") or not args.get("out"):
        raise ValuesError("fill needs --template, --values and --out")
    if args.get("delete-values") not in (None, "yes"):
        raise ValuesError("--delete-values takes yes")
    template, template_hash = resolve(args["template"], TEMPLATES)
    ext = template.rsplit(".", 1)[-1].lower()
    outputs = ("md",) + MD_DRAWN if ext == "md" else (ext,)
    if not any(args["out"].lower().endswith("." + o) for o in outputs):
        raise ValuesError(f"the output must end with .{' or .'.join(outputs)}")
    values = load_values(args["values"])
    if not isinstance(values, dict):
        raise ValuesError("the values must be a JSON object")
    if values.get("schema", 1) not in VALUES_SCHEMAS:
        raise EngineError(3, "engine-too-old", f"values schema {values.get('schema')} needs a newer engine. Update the forms plugin.")
    unknown_keys = sorted(set(values) - {"schema", "fields", "cells"})
    if unknown_keys:
        raise ValuesError(f"unknown keys in the values file: {unknown_keys} (use \"fields\" and \"cells\")")
    fields, map_checks = {}, []
    if args.get("map"):
        map_path, _ = resolve(args["map"], ("json",))
        field_map = load_json(map_path, "field map")
        fields = check_map(field_map, template_hash, ext)
        problems = checks_errors(field_map)
        if problems:
            raise ValuesError("the field map's checks are not valid: " + "; ".join(problems), "map-invalid")
        map_checks = field_map.get("checks") or []
    given = values.get("fields") or {}
    if given and not args.get("map"):
        raise ValuesError("\"fields\" needs a field map (--map); without one, use \"cells\"")
    unknown = sorted(set(given) - set(fields))
    if unknown:
        raise ValuesError(f"unknown field ids: {unknown}")
    # 칸 관계 검사는 쓰기 전에 한다: 맞지 않으면 아무것도 쓰지 않는다.
    checks = run_checks(map_checks, given)
    failed = [c for c in checks if c["result"] == "failed"]
    if failed:
        raise ValuesError("the amounts do not add up: " + "; ".join(f"{c['id']}: {c['message']}" for c in failed), "check-failed")
    if ext == "md":
        if not args.get("map"):
            raise ValuesError("a .md template needs its field map (--map)")
        if values.get("cells"):
            raise ValuesError("\"cells\" does not apply to a .md template; use \"fields\"")
        warnings = fill_markdown(template, fields, given, args["out"])
        return {"output": args["out"], "filled": sum(1 for v in given.values() if v not in (None, "", [], {})), "warnings": warnings,
                "checks": checks}
    src, fmt, xmls, roots = open_form(template)
    form = Form(fmt, roots)
    filled = 0
    touched = []
    for name, value in given.items():
        if value in (None, "", [], {}):
            continue
        form.watch = []
        form.fill(fields[name], value, name)
        touched += [(name, tc, table) for tc, table in form.watch]
        filled += 1
    cell_ops = values.get("cells") or []
    touched += fill_cells(form, cell_ops)
    filled += len(cell_ops)
    warnings = []
    seen = set()
    for name, tc, table in touched:
        if id(tc) in seen:
            continue
        seen.add(id(tc))
        if overflow(form, tc, table):
            # 칸의 글(넣은 값)은 싣지 않는다: 필드 이름으로 충분하고, 값은 주소나 번호일 수 있다.
            warnings.append({"field": name, "code": "overflow",
                             "message": f"the text of {name} may not fit its cell; shorten it or split it"})
    write_form(src, fmt, xmls, roots, form, args["out"])
    return {"output": args["out"], "filled": filled, "warnings": warnings, "checks": checks}


def command_cells(args):
    if not args.get("template"):
        raise ValuesError("cells needs --template")
    template, _ = resolve(args["template"], TEMPLATES)
    if template.lower().endswith(".md"):
        return {"format": "md", "placeholders": md_placeholders(read_markdown(template))}
    _, fmt, _, roots = open_form(template)
    return {"format": template.rsplit(".", 1)[-1].lower(), "tables": cell_listing(Form(fmt, roots))}


def parse(argv):
    if not argv:
        raise ValuesError("usage: fill_form.py version | fill --template … [--map …] --values … --out … | cells --template … | multiply --base … --rate … [--unit …]")
    command, rest, args = argv[0], argv[1:], {}
    while rest:
        key = rest.pop(0)
        if not key.startswith("--") or not rest:
            raise ValuesError(f"unexpected argument {key!r}")
        args[key[2:]] = rest.pop(0)
    return command, args


def main(argv):
    try:
        command, args = parse(argv)
        if command == "version":
            result = {"engine": ENGINE, "mapSchemas": MAP_SCHEMAS, "valuesSchemas": VALUES_SCHEMAS}
        elif command == "fill":
            result = command_fill(args)
        elif command == "cells":
            result = command_cells(args)
        elif command == "multiply":
            result = command_multiply(args)
        else:
            raise ValuesError(f"unknown command {command!r} (version, fill, cells, multiply)")
    except EngineError as error:
        print(json.dumps({"code": error.code, "message": str(error)}, ensure_ascii=False), file=sys.stderr)
        return error.exit_code
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
