<!-- from: .github/skills/korean-legal-situations/references/docx-format.md -->

# .docx 만들기

`scripts/make_docx.py`는 문서 JSON을 받아 .docx를 쓴다(Python 3 표준 라이브러리만, 네트워크 · 다른 프로그램 실행 없음).

```
python3 scripts/make_docx.py draft.json 고소장_초안_20261112.docx
```

## 문서 JSON

```json
{
  "font": "Batang",
  "size": 12,
  "lineSpacing": 1.7,
  "pageNumbers": true,
  "blocks": [
    {"type": "paragraph", "text": "[긴급] 공소시효 만료 임박: …", "box": true, "bold": true},
    {"type": "paragraph", "text": "사    건    업무상횡령\n고 소 인    ○○○", "align": "left"},
    {"type": "spacer", "lines": 6},
    {"type": "heading", "text": "고  소  장", "size": 24},
    {"type": "pagebreak"},
    {"type": "heading", "text": "고소사실", "size": 16},
    {"type": "heading", "text": "1. 고소사실의 요지", "size": 14, "align": "left"},
    {"type": "paragraph", "text": "피고소인은 …", "box": true},
    {"type": "paragraph", "runs": [{"text": "가. 당사자 관계", "bold": true, "underline": true, "size": 13}], "align": "left"},
    {"type": "paragraph", "text": "고소인은 …", "indent": true},
    {"type": "table", "header": ["순번", "증거번호", "내용"], "rows": [["1", "증 제1호증", "입금 내역"]], "widths": [12, 25, 63]}
  ]
}
```

블록: `heading`(굵게, 기본 14pt, 가운데), `paragraph`(기본 양쪽 정렬; `indent`, `box`, `bold`, `underline`, `size`, `color`, `runs`),
`table`(`header`, `rows`, `widths` 비율), `pagebreak`, `spacer`(`lines`). 글 안의 `\n`은 줄바꿈이다.

## 서식

- A4, 여백 위 25 · 아래 20 · 좌우 25mm, 바탕체 12pt, 줄간격 1.7 (스크립트 기본값)
- 표지 제목 "고  소  장" 22~24pt, 본문 첫머리 "고  소  장" 18pt
- 대제목(고소취지, 고소사실) 16pt 가운데, 중제목(1. 고소사실의 요지) 14pt 왼쪽, 소제목(가., 나.) 13pt 굵게 밑줄, 세부(1), 2)) 12pt 굵게
- 본문은 `indent: true`(첫 줄 들여쓰기), 고소사실의 요지는 `box: true`
- 입증방법은 3열 표(순번 | 증거번호 | 내용)
- 페이지 번호는 아래 가운데 "현재/전체"(스크립트가 넣는다)
- 마지막 유의사항 페이지는 `pagebreak` 뒤에 둔다

같은 블록을 두 번 넣지 않는다. 다 만든 뒤 JSON을 다시 읽어 중복과 증거 번호를 확인한다.
