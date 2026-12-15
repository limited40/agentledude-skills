# aGentleDude 스킬

> Agent skills and MCP connections for AI agents. Free, no sign-up, no payment. Install with Claude Code (`/plugin`) or `npx skills`.

AI 에이전트를 위한 스킬 모음입니다(aGentleDude, https://agentledude.com). 플러그인 하나(`agentledude`)에 모든 스킬과 MCP 연결(통합 주소 `https://mcp.agentledude.com/mcp` 하나)이 함께 들어 있습니다.
앱별 설정 안내는 https://agentledude.com/start 에 있습니다. 모두 무료이고 가입 ·
결제가 없습니다. 이 저장소는 원본에서 자동으로 만듭니다. 손으로 고치지 마세요.

## 설치

**Claude Code**: 마켓플레이스를 한 번 더하고 플러그인 하나를 설치합니다. 모든 스킬과 MCP 연결(통합 주소 하나로 법령 · 판례 · 서식, 학습 지도, 날짜 · 공통 코드의 도구 모두)이 함께 들어옵니다.

```text
/plugin marketplace add limited40/agentledude-skills
/plugin install agentledude@agentledude
```

Claude Code 2.1.275 이상은 한 줄로도 됩니다: `/plugin install agentledude --marketplace limited40/agentledude-skills`(터미널에서는 `claude plugin install agentledude --marketplace limited40/agentledude-skills`).

**다른 에이전트**(Codex, Gemini CLI 등): [`skills`](https://github.com/vercel-labs/skills) CLI로 스킬을 설치합니다.
이 경우 MCP는 통합 주소 `https://mcp.agentledude.com/mcp` 하나를 따로 연결합니다(아래 "MCP 서버"). 앱마다의 방법은 https://agentledude.com/start 에 있습니다.

```bash
npx skills add limited40/agentledude-skills                               # 고르기
npx skills add limited40/agentledude-skills --skill korean-law-grounding   # 하나만
```

**PromptScript**: `prs skills add github.com/limited40/agentledude-skills/plugins/agentledude/skills/<스킬>@<버전>`. 에이전트별로 컴파일한 파일은
`compiled/agentledude/`에 있습니다. `compiled/`에서 직접 복사할 때는 스킬 폴더(`skills/<스킬>/`)만 가져가세요. `CLAUDE.md`, `AGENTS.md`,
`copilot-instructions.md`, `.cursor/rules/`는 프로젝트 전체 지침 파일이라 그대로 복사하면 내 파일을 덮어씁니다.

**채팅 앱**(Claude 앱, ChatGPT, Gemini 앱): 통합 주소 `https://mcp.agentledude.com/mcp`를 커스텀 커넥터(앱마다 이름이 다릅니다)로 연결합니다. Skills over MCP를 지원하는
계정은 커넥터만으로 일부 스킬(스크립트가 없는 것)을 함께 받습니다. 앱마다의 방법은 https://agentledude.com/start 에 있습니다.

**예전 묶음(`law` · `forms` · `learn`)을 설치했다면**: 세 묶음은 플러그인 `agentledude` 하나로 합쳤고, 스킬 저장소도 이 저장소로 옮겼습니다
(스킬 이름은 그대로입니다). 마켓플레이스를 이 저장소로 한 번 더하면 같은 이름(`agentledude`)의
마켓플레이스가 이 저장소를 가리키고, 예전 묶음은 새 이름으로 이어집니다. 플러그인이 보이지 않으면 설치합니다.

```text
/plugin marketplace add limited40/agentledude-skills
/plugin install agentledude@agentledude
```

## MCP 서버

모든 도구를 쓰려면 이 주소 하나만 연결합니다(플러그인도 이 주소를 잇습니다).

- `agentledude` (Korean law, forms, learning map, dates and codes): `https://mcp.agentledude.com/mcp` — 가입 없이. Every aGentleDude tool in one connection: Korean statutes, precedents and official forms, the Korean curriculum learning map, and Korean holidays, business days and common codes. Read-only except reports and a signed-in student's learning record.

도구를 일부만 쓰고 싶을 때는 도구 묶음마다의 주소로 연결합니다.

- `agentledude-law` (Korean statutes, precedents and official forms): `https://mcp.agentledude.com/mcp/law` — 가입 없이. Look up Korean statutes in force on a date and court precedents with their sources, verify citations in a text, and find official forms to fill on your computer. Read-only.
- `agentledude-korea` (Korean holidays, business days and common codes): `https://mcp.agentledude.com/mcp/korea` — 가입 없이. Korean public holidays (substitute, temporary and election days included), business-day arithmetic, and lookups for legal-dong, industry, bank, SWIFT BIC, currency and country codes. Answers come from tables, not memory. Read-only.
- `agentledude-learn` (Learning map: Korean national curriculum (2022)): `https://mcp.agentledude.com/mcp/learn` — 가입 없이. About 3,300 achievement standards of the Korean national curriculum (2022, official notice text) with their commentary and considerations, and about 2,300 concepts with prerequisite links and their basis, from grade 5 to 12 without arts and PE. Answers what to know first and the order to learn from a map instead of memory. For concepts with a prepared lesson page (three levels of text, items and figures), it returns the summary, page link and items directly. When helping a student study, record their answers on closed items and fixed rules compute a stage per concept and the next choices; a signed-in student keeps that record on their account.

## 에이전트별 설치

| 스킬 | Claude Code | 채팅 앱(Claude 앱 · ChatGPT · Gemini 앱) | Codex · Gemini CLI | PromptScript |
|---|---|---|---|---|
| `civil-situations` | 플러그인 설치(MCP 함께 연결) | 커스텀 커넥터(통합 주소)로 도구만 | `npx skills add`, MCP는 통합 주소로 따로 연결 | `prs skills add`, `compiled/` |
| `criminal-situations` | 플러그인 설치(MCP 함께 연결) | 커스텀 커넥터(통합 주소)로 도구만 | `npx skills add`, MCP는 통합 주소로 따로 연결 | `prs skills add`, `compiled/` |
| `housing-situations` | 플러그인 설치(MCP 함께 연결) | 커스텀 커넥터(통합 주소)로 도구만 | `npx skills add`, MCP는 통합 주소로 따로 연결 | `prs skills add`, `compiled/` |
| `korean-law-grounding` | 플러그인 설치(MCP 함께 연결) | 커스텀 커넥터(통합 주소). Skills over MCP를 지원하면 스킬도 | `npx skills add`, MCP는 통합 주소로 따로 연결 | `prs skills add`, `compiled/` |
| `korean-study-coach` | 플러그인 설치(MCP 함께 연결) | 커스텀 커넥터(통합 주소). Skills over MCP를 지원하면 스킬도 | `npx skills add`, MCP는 통합 주소로 따로 연결 | `prs skills add`, `compiled/` |
| `labor-situations` | 플러그인 설치(MCP 함께 연결) | 커스텀 커넥터(통합 주소)로 도구만 | `npx skills add`, MCP는 통합 주소로 따로 연결 | `prs skills add`, `compiled/` |
| `official-form-fill` | 플러그인 설치(MCP 함께 연결) | 커스텀 커넥터(통합 주소)로 도구만 | `npx skills add`, MCP는 통합 주소로 따로 연결 | `prs skills add`, `compiled/` |

## 스킬

### `agentledude` (aGentleDude)

aGentleDude agent skills in one plugin, with its MCP servers: Korean statutes and court precedents with checked citations; Korean official forms (법정 서식) filled on the official template as 한글 (.hwpx) or Word (.docx), with one skill per field that walks a whole matter (housing, work, civil, criminal); and study help for Korean students on the 2022 national curriculum map. Free, no sign-up, no payment. Personal details for forms never leave your computer. Results are information and drafts, not legal or tax advice or an assessment.

#### 법령 · 판례 (MCP: `agentledude-law`)

- `korean-law-grounding`: Answer from Korean law with sources: confirm the articles in force on the reference date, read the precedents you rely on, and verify every citation before finishing. Use when someone asks what Korean law or a court says, wants an answer or a document grounded in statutes or precedents, or asks to check citations: 법적으로 어떻게 돼, 이 조문 찾아 줘, 관련 판례, 법령 근거, 법 개정 내용, 인용한 조문이 맞는지 확인. Results are information, not legal advice.

#### 상황 · 서식 (MCP: `agentledude-law`)

- `civil-situations`: Walk a person through a Korean civil matter (민사 · 돈 · 소송) step by step: getting lent money back (빌려준 돈: 차용증, 내용증명, 지급명령, 소액사건) and answering a civil complaint they were served (소장을 받았을 때: 답변서). The steps, the forms in order and the statutes to check come from the aGentleDude law MCP (search_situations, get_situation); every rule and deadline comes from the statute text, and the forms are filled on the person's computer as 한글 (.hwpx), Word (.docx) or text. Use when someone asks about 빌려준 돈, 돈을 안 갚아요, 차용증, 대여금 반환, 지급명령 신청, 소액사건, 소장을 받았어요, 소장 부본, 답변서 양식 or 답변서 작성.
- `criminal-situations`: Walk a person through a Korean criminal matter (형사 · 고소 · 합의) step by step: filing a criminal complaint (고소장, also a full draft for an attorney to review from transcripts and evidence), objecting to a police non-referral decision (불송치 결정 이의신청) and settling a case (합의서, 처벌불원서, 탄원서). The steps, the forms in order and the statutes and precedents to check come from the aGentleDude law MCP (search_situations, get_situation); every rule and time limit comes from the statute text, and the documents are made on the person's computer as 한글 (.hwpx), Word (.docx) or text. Use when someone asks about 고소장, 고소장 작성, 형사고소, 고소장 초안, 사기 고소, 불송치, 불송치 결정 이의신청, 합의서, 처벌불원서 or 탄원서.
- `housing-situations`: Walk a person through a Korean housing matter (주택 · 임대차 · 부동산 세금) step by step: getting a lease deposit back (전세보증금 · 임대차보증금 반환: 내용증명, 임차권등기명령, 지급명령) and filing the acquisition tax on a house bought, given or acquired through a pre-sale right (주택 취득세 신고, 감면, 생애최초, 납부). The steps, the forms in order and the statutes to check come from the aGentleDude law MCP (search_situations, get_situation); every rule and deadline comes from the statute text, and the forms are filled on the person's computer as 한글 (.hwpx), Word (.docx) or text. Use when someone asks about 전세보증금 반환, 보증금을 못 받았어요, 집주인이 보증금을 안 줘요, 임차권등기명령, 보증금 내용증명, 보증금 지급명령, 취득세 신고, 주택 취득세, 취득세 계산, 취득세 감면 or 취득세 신고서.
- `labor-situations`: Walk a worker through a Korean work matter (노동 · 임금 · 해고) step by step: unpaid wages, severance or overtime (임금체불: 진정서, 간이대지급금) and an unfair dismissal (부당해고 구제신청 to the labor relations commission). The steps, the forms in order and the statutes to check come from the aGentleDude law MCP (search_situations, get_situation); every rule, limit and deadline comes from the statute text, and the forms are filled on the person's computer as 한글 (.hwpx), Word (.docx) or text. Use when someone asks about 임금체불, 월급을 못 받았어요, 퇴직금을 안 줘요, 체불임금 진정, 노동청 진정서, 대지급금 신청, 부당해고, 해고당했어요, 해고 통지서 or 부당해고 구제신청.
- `official-form-fill`: Fill a Korean form (법정 서식: the 별지 forms attached to statutes such as 신청서, 신고서, 확인서, forms published by agencies and courts, and writing templates) on the person's computer as a 한글 (.hwpx) or Word (.docx) file: find the form with the aGentleDude law MCP (search_forms), prepare the edition in force with get_form, tell the person which supporting documents (증빙서류) to attach and which ones hold the facts, read the documents they share on their computer, ask for the rest, and fill it with the bundled engine. Use when someone asks to fill in, write or prepare a Korean government form, 서식 작성, 신청서 작성, 신고서 작성, 첨부 서류, 증빙서류, or names a 별지 서식.

#### 학습 (MCP: `agentledude-learn`)

- `korean-study-coach`: Study coach for Korean students (초5~6 · 중 · 고) on the 2022 national curriculum: finds what to review first on the concept map, opens the prepared lesson and its practice items, gives hints instead of answers, explains 성취기준 in plain words, and picks up where the student left off when signed in. Use when a student (or a parent or teacher for them) wants to study, review or practice a school subject such as 수학, 과학, 사회, 국어 or 영어, or asks for homework help, even for a single problem: 공부하고 싶어, 뭐부터 다시 공부해야 해, 이해가 안 돼, 헷갈려, 숙제 도와줘, 이 문제 풀어 줘, 확인 문제 내 줘, 개념 설명해 줘, 시험 대비, 성취기준 뜻, 지난번에 하던 거 이어서 하자.

## 받은 파일 확인

릴리스마다 `manifest.json`(버전, 원본 commit, 파일마다 SHA-256)과 `SHA256SUMS`가 붙습니다. 내려받은 zip은
`sha256sum -c SHA256SUMS`로 확인합니다. 스킬의 스크립트는 네트워크에 닿거나 다른 프로그램을 띄우지 않도록 배포 전에 검사합니다. 검사는
글자 맞춤이라 완전하지 않으니, 스크립트는 직접 읽어 보고 쓰세요.

## 한도와 로그인

MCP 도구 호출은 가입 없이 IP당 1분에 60번, 하루 1,000번까지입니다. 로그인하면 1분에 600번, 하루 10,000번입니다(하루는 한국 시간 자정에 다시 열립니다). 한도는 주소가 아니라
IP · 계정마다 셉니다. 에이전트를 로그인용 주소 `https://mcp.agentledude.com/mcp/auth`로 연결하면 aGentleDude 로그인 화면이 열리고, 로그인해서 연결을 승인하면 됩니다(OAuth). 자세한 내용: https://agentledude.com/servers

검색어는 서비스를 고치려고 가려서 90일 동안 남깁니다(번호 모양을 가리고 IP · 계정과 잇지 않음). 남기지 않으려면 연결 주소 끝에 `?zdr=1`을 붙이세요: https://agentledude.com/settings

## 잘못된 부분 신고

스킬의 안내나 서식, 도구의 응답이 틀렸으면 사이트의 각 스킬 · 서식 페이지에 있는 "잘못된 부분 신고"로 알려 주세요(https://agentledude.com/skills). 에이전트에게
"이거 신고해 줘"라고 하면 MCP 도구 `report_issue`로 보냅니다(틀린 부분만 보내고 개인정보는 넣지 않습니다). 이 저장소의 이슈는 받지 않습니다.

결과는 정보 제공이며 법적 판단이 아닙니다.
