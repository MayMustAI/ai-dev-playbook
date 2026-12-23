# MayMust AI Dev Playbook 매뉴얼

이 문서는 플레이북을 설치하고, 매일의 작업에서 스킬을 쓰고, 문제가 생겼을 때 스스로 해결하는 방법을 정리합니다. 저장소 개요와 스킬 목록은 [README](../README.md)에 있습니다.

- **대상**: 플레이북을 쓰는 팀원, 릴리즈를 맡는 관리자, 스킬을 고치는 개발자
- **기준 버전**: maymust 0.16.0

## 목차

1. [설치](#1-설치)
2. [업데이트](#2-업데이트)
3. [세션마다 적용되는 공통 지침](#3-세션마다-적용되는-공통-지침)
4. [일하는 흐름](#4-일하는-흐름)
5. [스킬 레퍼런스](#5-스킬-레퍼런스)
6. [자동 훅](#6-자동-훅)
7. [릴리즈 (관리자)](#7-릴리즈-관리자)
8. [문제 해결](#8-문제-해결)
9. [플레이북 개발](#9-플레이북-개발)

## 1. 설치

### 배포 채널

변경은 작업 PR로 `dev`에 먼저 머지되고, `dev` → `main` 릴리즈 PR이 머지된 뒤에 팀원에게 배포됩니다. 그래서 설치할 때 **`main` 브랜치를 지정**합니다. 브랜치를 지정하지 않으면 기본 브랜치인 `dev`의 릴리즈 전 변경을 받습니다.

### 작동 환경

| 환경 | 작동 | 호출 |
| --- | --- | --- |
| Claude Code CLI | ✅ | `/maymust:commit` 같은 슬래시 명령 |
| Claude Desktop Code 탭 | ✅ | CLI와 같음 |
| Claude Desktop Chat 탭 | ❌ | 슬래시 명령이 거부됨 |
| Claude Desktop Remote 세션 | ❌ | 플러그인이 로드되지 않음 |
| Codex | ✅ | `$maymust:commit` 같은 플러그인 스킬 |

Chat 탭과 Remote 세션에서 동작하지 않는 이유는, 스킬이 `Bash`·`Edit`·`Read` 같은 파일시스템·셸 도구를 쓰는데 두 환경이 이 도구를 허용하지 않기 때문입니다. 공개 플러그인(`independent-review`, `resource-status-sheets`)은 Codex 전용입니다.

필요한 도구는 다음과 같습니다.

- 세션 시작 훅: Python 3
- 커밋·PR·머지 스킬: `git`, GitHub CLI(`gh`)
- `codex-review`: Codex CLI와 로그인(`codex login status`)
- `why`의 Linear·Notion·Slack 조사: 해당 MCP 연결과 인증
- 공개 플러그인: [5장](#공개-codex-플러그인)의 필요 조건

### Claude Code (CLI · Desktop Code 탭)

```bash
claude plugin marketplace add 'MayMustAI/ai-dev-playbook#main'
claude plugin install maymust@maymust-ai-dev-playbook
```

터미널에서 실행하면 Desktop Code 탭에도 적용됩니다. 두 환경이 같은 플러그인 저장소(`~/.claude/plugins`)를 쓰기 때문입니다. 설치한 뒤 새 세션을 시작합니다. Desktop의 Plugins UI(`+` → **Plugins** → **Manage plugins**)로도 추가할 수 있지만, 브랜치가 확실히 지정되도록 터미널 명령을 권장합니다.

### Codex

```bash
codex plugin marketplace add MayMustAI/ai-dev-playbook --ref main
codex plugin add maymust@maymust-ai-dev-playbook
```

Codex는 설치만으로 훅을 신뢰하지 않습니다. 새 세션의 `/hooks`에서 maymust 훅을 검토·신뢰한 뒤 다시 새 세션을 시작해야 공통 지침이 적용됩니다. 공개 플러그인(`independent-review`, `resource-status-sheets`)이 필요하면 같은 마켓플레이스에서 `codex plugin add <이름>@maymust-ai-dev-playbook`으로 추가합니다.

### 설치 확인

- **Claude**: `claude plugin list`에서 `maymust@maymust-ai-dev-playbook`의 Version과 Status를 확인합니다.
- **Codex**: `codex plugin list -m maymust-ai-dev-playbook`에서 `installed, enabled`와 버전을 확인합니다.

### 추적 브랜치 확인과 `main` 전환

예전 안내대로 브랜치 없이 마켓플레이스를 추가했다면 `dev`를 추적하고 있을 수 있습니다.

- **Claude**: `claude plugin marketplace list`의 Source가 `MayMustAI/ai-dev-playbook@main`이어야 합니다. `@main`이 없으면 마켓플레이스를 다시 추가합니다. 마켓플레이스를 제거하면 거기서 설치한 플러그인도 함께 제거되므로 재설치까지 진행합니다.

  ```bash
  claude plugin marketplace remove maymust-ai-dev-playbook
  claude plugin marketplace add 'MayMustAI/ai-dev-playbook#main'
  claude plugin install maymust@maymust-ai-dev-playbook
  ```

- **Codex**: `~/.codex/config.toml`의 `[marketplaces.maymust-ai-dev-playbook]`에서 `source_type`을 확인합니다.
  - `source_type = "git"`이면 `ref = "main"`이어야 합니다. 없거나 다른 값이면 `ref = "main"`으로 고친 뒤 [업데이트](#2-업데이트) 명령을 실행합니다.
  - `source_type = "local"`이면(예전 안내의 로컬 경로 설치) `ref`가 적용되지 않습니다. 이 상태에서 `ref`를 넣고 갱신하면 "not configured as a Git marketplace" 오류가 납니다. Git 소스로 다시 등록합니다. 로컬 소스는 [플레이북 개발](#9-플레이북-개발)에만 씁니다.

    ```bash
    codex plugin marketplace remove maymust-ai-dev-playbook
    codex plugin marketplace add MayMustAI/ai-dev-playbook --ref main
    codex plugin add maymust@maymust-ai-dev-playbook
    ```

## 2. 업데이트

새 버전은 `main`에 릴리즈된 뒤에 받을 수 있습니다. 릴리즈 후 각 PC에서 다음을 실행하고 새 세션을 시작합니다.

**Claude Code (CLI · Desktop Code 탭)**

```bash
claude plugin marketplace update maymust-ai-dev-playbook
claude plugin update maymust@maymust-ai-dev-playbook
```

`marketplace update`는 마켓플레이스 사본만 갱신합니다. 설치된 플러그인 버전은 `plugin update`까지 실행해야 올라갑니다.

**Codex**

```bash
codex plugin marketplace upgrade maymust-ai-dev-playbook
codex plugin add maymust@maymust-ai-dev-playbook
```

훅 정의(`hooks/codex-hooks.json`)가 바뀐 버전이면 새 세션의 `/hooks`에서 다시 검토·신뢰합니다.

## 3. 세션마다 적용되는 공통 지침

세션 시작 훅이 새 세션, 재개, 초기화, 컨텍스트 압축 직후마다 [team-defaults](../plugins/maymust/skills/team-defaults/SKILL.md)의 짧은 공통 지침을 컨텍스트에 넣습니다. 각 지침의 원문 스킬은 필요한 단계에서만 읽습니다.

| 영역 | 지침 | 원문 스킬 |
| --- | --- | --- |
| 응답 | 결과부터 간결하게 답하되, 판단에 필요한 수치·조건·한계는 유지 | `attention-kind` |
| 구현 | 가정을 밝히고, 가장 단순한 해법으로, 요청 범위만 바꾸고, 검증 가능한 성공 기준을 정함 | `karpathy-guidelines` |
| 제품 명세 | 제품을 만들거나 기능을 바꿀 때 기존 계약을 확인하고 같은 변경에 관련 명세를 반영 | `spec-flow` |
| 완료 | 완료·통과를 주장하거나 커밋·푸시·PR을 만들기 전에 마지막 변경 이후의 실제 검증 결과를 확인 | `verification-before-completion` |
| 성능 수치 | 측정한 수치를 보고하거나 결정에 쓰기 전에 7개 질문으로 점검 | `benchmark-checklist` |

팀에 맞춘 적용 원칙도 함께 들어 있습니다. 사용자의 언어·형식·선택한 스타일을 우선하고, 특정 진단을 가정하지 않으며, 간결함 때문에 승인된 작업을 덜 하지 않습니다. 검증 결과는 마지막 관련 변경 이후의 증거를 쓰고, 바뀐 것이 없으면 상태 보고마다 같은 검사를 반복하지 않습니다.

이 지침은 모델의 행동을 유도할 뿐 강제하지 않습니다. 강제는 CI와 머지 게이트가 맡습니다. 훅을 쓸 수 없는 환경에서는 `/maymust:team-defaults`를 직접 호출합니다.

### 응답 스타일 바꾸기

기본 응답 방식은 Attention-kind입니다. 다른 방식이 필요하면 아래 스킬을 직접 호출합니다. 네 스킬 모두 명시적으로 호출할 때만 동작하고, 서로 섞어 쓰지 않습니다.

| 호출 | 용도 |
| --- | --- |
| `/maymust:attention-kind` | 기본 방식을 명시적으로 다시 적용 |
| `/maymust:spartan` | 군더더기 없이 가장 짧게. 경고와 수치는 유지 |
| `/maymust:rundown` | TL;DR, 상태 체크리스트, 번호 선택지로 된 상태 보고 |
| `/maymust:tldr` | 붙여 넣은 문서·스레드·기록을 요약 (응답 스타일이 아니라 한 번의 변환) |

Claude에서는 같은 이름의 output style(Attention-kind, Spartan, Rundown)도 고를 수 있습니다.

## 4. 일하는 흐름

```
1. git switch -c <branch>      ← 작업 브랜치 생성 (base: origin/dev)
   /maymust:how · /maymust:why ← (필요할 때) 코드 동작과 설계 이유 조사
   (작업 진행)
   /maymust:commit [wip]       ← 중간 커밋 (방향을 바꾼 판단은 본문에 이유를)
   /maymust:benchmark-checklist ← (성능 수치를 다룰 때) 측정 검증
   ...
2. /maymust:blast-radius       ← (영향이 넓은 변경) 영향 범위 점검과 안전 근거 증명
3. /maymust:pull-request       ← 설계 판단은 근거와 함께, 검증 상태는 솔직하게 기록하여 PR 생성; 미완료 UI 증거는 draft
4. /maymust:self-review        ← (/clear 후 권장) PR의 의도와 구현 리뷰
5. /maymust:codex-review <PR>  ← 독립 리뷰·수정 루프, 현재 head에 통과 마커 생성
6. (동료 리뷰 — 사람)
7. /maymust:merge              ← 현재 head 리뷰 마커 + 팀 게이트 확인 후 squash(통합 PR은 merge commit) + 정리
8. (릴리즈) dev → main PR      ← /maymust:pull-request(base main) → /maymust:merge(merge commit, dev 보존) → 팀원 업데이트
```

### 4.1 브랜치

- `dev`에서 작업 브랜치를 만듭니다. 일반 작업은 `feature/<slug>`, QA에서 발견한 버그를 고치거나 기능을 추가하는 작업은 각각 `qa/fix/<slug>`, `qa/feat/<slug>`를 사용할 수 있습니다.
- `dev`나 `main`에서 직접 커밋하려 하면 확인 창이 뜹니다. 긴급 hotfix처럼 의도한 경우가 아니면 작업 브랜치를 씁니다.

### 4.2 조사

- 코드가 어떻게 동작하는지 알아야 하면 `/maymust:how <질문>`을 씁니다.
- 코드가 왜 이렇게 만들어졌는지 알아야 하면 `/maymust:why <질문>`을 씁니다. 도입 및 후속 커밋·PR 기록을 먼저 읽고, 부족한 부분은 다른 출처로 보완합니다.
- 두 스킬은 서브에이전트를 여러 개 띄울 수 있어서 명시적으로 호출할 때만 동작합니다.

### 4.3 구현과 커밋

제품을 만들거나 동작·권한·API를 바꾸면 [제품 명세 관리](#410-제품-저장소에-명세-남기기)에 따라 기존 기준을 먼저 읽고 구현 후 변경된 조건과 검증 방법을 대조합니다.

- 요청 범위 안에서 최소한으로 바꿉니다. 관련 없는 dead code나 주석은 고치지 않고 언급만 합니다.
- 중간 저장은 `/maymust:commit wip`, 리뷰받을 단위는 `/maymust:commit`(meaningful)으로 커밋합니다.
- 방향을 바꾸거나 되돌린 판단은 커밋 본문에 이유를 적어 두고, PR을 만들 때 `## Design decisions`에 근거와 함께 옮깁니다.

### 4.4 검증

- 완료를 주장하기 전에 마지막 변경 이후의 테스트·빌드·실행 결과를 직접 확인합니다. 하지 않은 검증은 "미실시"로 적습니다.
- 성능 수치를 보고하거나 그 수치로 결정하려면 `/maymust:benchmark-checklist`를 먼저 거칩니다.

### 4.5 PR

1. 공용 함수, 데이터 형식, 설정, 여러 모듈을 바꾸는 변경이면 `/maymust:blast-radius`로 영향 범위를 점검합니다.
2. `/maymust:pull-request`로 `dev` 대상 PR을 만듭니다. 제품 동작이 바뀌면 [명세와 테스트 영향](#49-기능명세와-테스트-설계)도 대화에서 확인합니다. 5단계 루프 체크박스에는 실제로 한 것만 `[x]`로 표시합니다.

### 4.6 리뷰

1. `/maymust:self-review`: 같은 세션의 편향을 줄이려면 `/clear` 후 또는 새 세션에서 실행합니다.
2. `/maymust:codex-review <PR 번호>`: 통과하면 리뷰한 head에 묶인 마커가 PR 코멘트로 남습니다.
3. 동료 리뷰를 받습니다.

### 4.7 머지

`/maymust:merge`가 게이트를 확인하고 최종 제목·본문 미리보기를 보여 줍니다. 승인하면 squash로 머지하고, `dev`를 동기화하고, 작업 브랜치를 정리합니다. 릴리즈는 [7장](#7-릴리즈-관리자)을 따릅니다.

### 4.8 QA 카드 등록과 갱신

[제품별 연결 목록](../plugins/maymust/skills/qa-create/references/projects.md)에 따라 한 곳에서만 처리합니다. 제품이 모호하면 한 번 확인합니다. [새 제품 연결과 지원 범위](qa-product-routing.md)를 참고하세요.

#### HelpDev 로컬 시범 운영

사용자가 허용한 로컬 환경에서 합성 데이터로만 테스트합니다. Codex와 Claude Code의 공통 스킬이 `helpdev`라는 이름의 MCP 서버를 사용합니다. 서버는 플러그인에 포함되지 않습니다. 로컬 도구 설정에서 다음과 같이 stdio 실행 정보를 지정합니다. 경로는 Must Helpdesk 작업 사본의 절대 경로로, 포트는 실행 중인 로컬 API 포트로 바꿉니다. 인증 정보나 개인별 설정은 저장소에 넣지 않습니다.

| 항목 | 값 |
| --- | --- |
| 서버 이름 | `helpdev` |
| 실행 명령 | `node` |
| 인자 두 개 | `["<Must Helpdesk 절대 경로>/apps/api/scripts/helpdev-mcp.mjs", "http://127.0.0.1:4704"]` |

1. **연결** — 본인의 HelpDev 계정과 기기를 확인하고 AI가 표시한 6자리 코드를 5분 안에 직접 입력합니다. 승인 화면에서 프로덕트 하나를 선택합니다. 기본값은 Must Helpdesk(`helpdesk`)입니다. 다른 제품에 연결하려면 새 승인이 필요합니다. 조회와 QA 카드·기능명세 검토 제안은 승인한 제품에서만 가능합니다. Fractos Blue 등 기존 Notion 제품의 기록 위치는 그대로입니다. ‘내 AI 연결’에서 기기별 활동을 확인하고 개별 또는 전체 연결을 해제할 수 있습니다.
2. **조사** — “필터를 풀었는데 목록이 비어 있어. 이거 이상한데?”라고 하면 `qa-create`가 제보, 직접 확인한 사실, 관련 사양과 유사 사례를 정리합니다. 이때는 카드나 검토 링크를 만들지 않습니다.
3. **검토** — “QA에 등록해 줘” 또는 “12번 카드의 재현 방법만 고쳐 줘”라고 하면 [HelpDev 절차](../plugins/maymust/skills/qa-create/references/helpdev.md)에 따라 중복과 변경 범위를 확인합니다. 현재 모든 활성 HelpDev 사용자가 프로덕트별로 새 제안과 제안자의 이름·이메일을 볼 수 있습니다. 제안자는 연결을 승인한 계정입니다. 검토자는 웹에서 내용을 확인한 후 직접 저장하거나 새 등록 제안을 기존 QA와 비교해 합칠 수 있습니다. 실제 처리자는 QA 이력에 남습니다. 제안자만 취소할 수 있으며 취소해도 QA는 바뀌지 않습니다.
4. **다시 열기** — ‘AI 제안 검토’(`/helpdev/mcp/reviews`) 또는 프로덕트의 검토 탭에서 제안자와 신규·수정 유형별로 대기 제안을 확인합니다. ‘내가 할 일’에는 내 제안만 모든 프로덕트에서 모아 보여 줍니다. 공유 기능 도입 전의 개인 제안은 본인에게만 보입니다. 연결을 끊거나 서버를 다시 시작해도 HelpDev에 다시 로그인하면 기존 검토 링크를 사용할 수 있습니다. 확정하거나 취소한 제안은 대기 목록에서 빠집니다. 원본 QA가 바뀌거나 삭제된 수정 제안은 ‘원본 변경·삭제’ 탭에서 따로 확인합니다.
5. **결과** — “저장됐는지 확인해 줘”라고 하면 제안을 만든 MCP 연결이 유효할 때만 AI가 처리 결과를 조회하고 저장된 카드의 번호와 링크를 알려줍니다. 연결이 끝났다면 기존 검토 링크를 직접 열어 확인하세요. HelpDev QA 카드의 상태 동기화와 PR·머지 자동 갱신은 지원하지 않습니다.

##### HelpDev MCP 연결 계획

현재는 로컬에서만 사용합니다. `stdio`와 `Streamable HTTP`는 [MCP 메시지를 전달하는 두 방식](https://modelcontextprotocol.io/specification/latest/basic/transports)입니다.

| 환경 | AI 앱에서 HelpDev에 연결하는 방법 |
| --- | --- |
| 로컬 · 현재 | Codex나 Claude Code가 내 PC에서 MCP 서버를 실행하고 `stdio`로 통신합니다. 이 서버가 로컬 HelpDev API를 호출합니다. |
| 스테이징 · 예정 | 팀 공용 MCP 서버에 HTTPS로 접속하는 `Streamable HTTP`로 전환합니다. 개인별 로그인·승인, 프로덕트별 조회 범위와 접근 회수를 테스트합니다. |
| 운영 · 예정 | 스테이징 검증 후 운영 전용 주소와 인증·데이터를 분리하고, 허용한 사용자와 프로덕트부터 단계적으로 엽니다. |

현재 로컬 API 주소를 원격에 공개하지 않습니다. 전환 후에도 HelpDev는 요청마다 사용자·프로덕트·허용 작업을 확인하며, AI가 제안한 QA는 사람이 웹에서 확정합니다.

#### Fractos Blue · Notion

각 단계의 입력 필드와 기록 예시는 [Notion QA 카드 입력 체크리스트](../plugins/maymust/skills/qa-sync/references/notion-workflow.md)를 참고합니다. 새 제품의 QA DB가 준비되면 [Notion 제품 추가 절차](qa-product-routing.md#새-제품을-notion에-연결할-때)를 따릅니다. 기존 카드에서 상태·버전·이력을 갱신하는 아래 단계는 [기존 카드 갱신 보호](../plugins/maymust/skills/qa-sync/references/notion-workflow.md#기존-카드-갱신-보호)를 따릅니다. 안전한 쓰기 경로가 없으면 QA 담당자에게 변경안을 전달합니다.

- **등록** — “이 상황 확인하고 QA 카드 템플릿으로 등록해줘”라고 하면 `qa-create`가 [제품별 연결 목록](../plugins/maymust/skills/qa-create/references/projects.md)에서 대상 QA DB를 확인하고 기존 카드와 중복되는지 확인합니다. 제품이나 DB가 모호할 때만 필요한 정보를 묻습니다. [qa-create](../plugins/maymust/skills/qa-create/SKILL.md)
- **작업 착수** — “이 QA 건 작업 시작해줘”라고 하면 `qa-sync`가 카드를 확인해 `수정 필요`를 `수정 중`으로 바꿉니다. 진행 이력에는 착수일, 확인된 수정자와 브랜치를 남깁니다.
- **QA 작업 표시** — QA에서 찾은 버그를 고치면 `qa/fix/workspace-name-reuse`, QA에서 제안된 기능을 추가하면 `qa/feat/volume-upload-progress`처럼 시작합니다. 기존 브랜치에서 이어가거나 변경 성격이 문서·테스트 등이라면 커밋 본문 끝에 `QA: true`를 적습니다. 커밋·PR 제목의 타입은 실제 변경에 맞춰 정합니다.
- **PR 작성** — `qa/fix/` 또는 `qa/feat/` 브랜치, 이 PR의 `QA: true` 커밋, 사용자의 직접 연결 요청 중 하나가 있을 때만 QA DB에서 카드를 찾습니다. 카드를 확인하면 PR 본문에 링크하고, 후보를 구분하기 어려울 때만 확인합니다. 승인된 카드에는 수정 PR이 열린 뒤 생성일·링크·변경 요약을 남깁니다. 현재 이슈를 해결하는 PR이 열렸고 카드가 `수정 필요` 상태라면 이때 `수정 중`으로 바꿉니다.
- **머지** — PR에 연결된 카드가 있으면 머지 미리보기에 QA 갱신 내용을 함께 표시합니다. 승인 뒤 실제 머지를 확인하면 머지일·대상 브랜치·PR 링크를 기록합니다. 카드의 현재 대응에 필요한 수정이 모두 머지된 경우에만 `수정 필요`나 `수정 중`을 `재검증 대기`로 바꿉니다. 재발 전 PR은 이력만 기록합니다.
- **승인 대기** — 수정자나 AI가 Alpha에서 카드의 통과 기준 전체를 확인하면 `재검증 대기`를 `승인 대기`로 바꿉니다. 사전 재검증자와 실행 버전·결과를 진행 이력에 남깁니다.
- **완료** — QA 담당자가 최종 확인하고 통과를 전달하면 AI가 QA 실행 버전을 `검증 버전`에 기록하고 `완료`로 바꿉니다. 버그를 수정한 카드에는 해당 수정이 포함된 릴리스를 `수정 버전`으로 함께 기록합니다. 버그가 발견되지 않은 기능·회귀 검증 카드는 확인된 기능 도입 버전을 발견·수정 버전에 동일하게 기록하고, 도입 근거는 진행 이력에 남깁니다. 최초 QA 진행자·실제 수정자·최종 재검증자도 각각 해당 단계의 진행 이력에 남깁니다.
- **수동 머지나 나중에 확인한 반영 버전** — “이 PR 관련 QA 카드 업데이트해줘”라고 하면 `qa-sync`로 이어서 처리할 수 있습니다. PR의 카드 링크를 먼저 확인하고, 링크가 없으면 PR과 QA 카드의 내용을 대조합니다. [qa-sync](../plugins/maymust/skills/qa-sync/SKILL.md)

### 4.9 기능명세와 테스트 설계

구현한 기능이 팀이 정한 대로 동작하는지 검토할 때 [`qa-design`](../plugins/maymust/skills/qa-design/SKILL.md)을 사용합니다. 제품 저장소에서 자연어로 요청하거나 Codex에서 `$maymust:qa-design`, Claude Code에서 `/maymust:qa-design`으로 시작하세요. 대화 초안과 로컬 변경 점검에는 별도 설치나 MCP 연결이 필요 없습니다.

| 요청 예시 | 받는 내용 |
| --- | --- |
| “이 저장소의 전체 기능을 사용 순서대로 정리해 줘.” | 제품 목적과 역할, 업무별 세부 기능, 관련 화면·API·예약 작업, 아직 확인하지 못한 범위 |
| “로그인부터 핵심 업무까지 명세와 테스트를 설계해 줘.” | 기능별 인수 조건, 시나리오(TS), 케이스(TC)와 빠진 검증 항목 |
| “이 제품의 로그인 기능명세를 정리해 줘.” | 기능 범위, 세부 기능별 대상·동작·예외와 번호가 있는 인수 조건 |
| “기존 로그인 명세와 이번 변경을 비교해 줘.” | 원문과 구현의 차이, 수정안, 다시 확인할 조건과 테스트 |
| “권한 회수 시나리오의 테스트 케이스만 써 줘.” | 필요한 준비, 조작 순서, 확인할 결과와 미확인 사항 |
| “자동 배정 명세부터 케이스까지 만들고 빠진 조건을 찾아줘.” | 네 단계의 설계와 조건별로 연결된 케이스, 빠진 검증 항목 |
| “이 명세와 케이스를 HelpDev에 검토 요청해 줘.” | 사람이 변경 전후를 비교하고 저장할 수 있는 검토 링크 |
| “이번 릴리스에서 완료된 개발 요청을 다시 검증하려면?” | 확인된 개발 요청·QA와 해당 개정의 케이스, 검증 준비가 더 필요한 항목 |

[제품 전체 분석](../plugins/maymust/skills/qa-design/references/product-analysis.md)은 처음 접속한 사람이 핵심 업무를 마칠 때까지 순서대로 살펴봅니다. 상위 기능(Functional Spec) 아래에 목표와 결과가 하나인 세부 기능(Feature Spec)을 둡니다. 예를 들어 기술지원 아래에 접수·배정·답변을 구분하고, 메뉴 접힘 상태 저장은 해당 화면에서 확인할 항목으로 둡니다. 화면 없이 실행되는 API나 예약 작업도 독립적인 업무 목표가 있으면 포함합니다. 목록만 요청하면 여기서 마칩니다.

예를 들어 명세에는 로그인 후 홈으로 이동한다고 적혀 있고 코드에서는 작업공간을 먼저 선택한다면, 두 근거를 나란히 보여 줍니다. 팀이 이미 결정한 변경인지 확인하고 기존 조건 번호를 유지한 수정안과 영향받는 케이스를 제시합니다. 초안이 나와도 테스트가 실행되거나 QA 카드가 등록되지는 않습니다.

#### HelpDev 명세 검토

[제품별 연결 범위](qa-product-routing.md)에 따라 승인된 로컬 합성 제품 하나에서만 명세 목록과 상세를 대조합니다. 연결이 없으면 자료로 가능한 부분을 정리합니다. 연결을 요청할 때는 [로컬 시범 운영](#helpdev-로컬-시범-운영)의 승인 절차를 따릅니다.

HelpDev 등록·수정이나 검토 요청을 명시하면 [검토 절차](../plugins/maymust/skills/qa-design/references/spec-review.md)에 따라 명세 전체 또는 시나리오·케이스 한 건의 검토 링크를 받습니다. 수정은 조회한 명세 개정에 연결합니다. 사람이 웹에서 직접 저장하고 제안자만 취소할 수 있습니다. 저장 여부를 물으면 원래 연결에서 확인한 명세 코드와 저장 개정을 알려 줍니다.

#### 코드 변경과 재검증

제품 동작·권한·화면 흐름·API 등이 바뀌는 PR은 `pull-request`에서 브랜치 전체 변경을 읽을 때 [변경 영향](../plugins/maymust/skills/qa-design/references/impact.md)을 점검합니다. 따로 “이 변경으로 빠진 명세와 다시 볼 테스트를 찾아줘”라고 요청해도 됩니다. 대조한 범위에서 빠진 명세, 근거가 부족한 연결, 재검증 후보를 대화에 표시합니다. 자동 점검으로 MCP 연결을 시작하거나 QA 카드를 검색하지 않습니다. 명세 누락이나 조회 실패로 PR을 막지 않으며 기존 카드·머지 절차는 유지합니다. 브랜치에서 실제로 수정한 명세는 다른 변경과 함께 PR 본문에 적습니다.

개발 백로그에서 완료된 요청(`DONE`)은 연결된 QA의 재현 조건과 명세를 바탕으로 재검증 후보를 묶습니다. 릴리스는 사람이 지정한 제품 버전과 저장 당시의 명세 개정을 기준으로 합니다. 백로그와 릴리스는 제공받았거나 이미 확인한 자료를 사용합니다. 스킬은 릴리스나 테스트 결과를 저장하지 않습니다.

### 4.10 제품 저장소에 명세 남기기

[spec-flow](../plugins/maymust/skills/spec-flow/SKILL.md)는 제품의 Git 저장소에서 명세를 관리합니다. Codex는 `$maymust:spec-flow`, Claude Code는 `/maymust:spec-flow`로 호출합니다. 기존 제품은 해당 제품의 문서 구조와 ID를 따릅니다. 새 제품과 전환을 요청받은 제품은 [제품 문서 표준 v2](../plugins/maymust/skills/spec-flow/references/product-docs.md)로 시작합니다.

[지원 포털 예제](../plugins/maymust/skills/spec-flow/assets/example-v2/docs/README.md)에서 제품 소개와 구조를 읽고 [로그인](../plugins/maymust/skills/spec-flow/assets/example-v2/docs/features/auth/AUTH-0500.md)을 열어 보세요. 기능 파일 첫머리의 ID로 [API 작업](../plugins/maymust/skills/spec-flow/assets/example-v2/docs/api/auth.md), [코드 위치와 의존성](../plugins/maymust/skills/spec-flow/assets/example-v2/docs/modules/auth.md), 정책·설계 결정·버전 이력을 찾습니다. 같은 기능 코드의 [테스트 설계](../plugins/maymust/skills/spec-flow/assets/example-v2/docs/tests/auth/AUTH-0500.md)에는 재현 순서와 기대 결과가 있습니다.

| 요청 예시 | 동작 |
| --- | --- |
| “이 제품에 처음으로 명세를 만들어 줘. 로그인부터 시작하자.” | 저장소의 기준 문서를 찾고, 없으면 해당 제품의 `docs/README.md`와 `docs/features/index.md`에서 시작해 실제 로그인 기능과 관련 문서를 연결합니다. 합의한 동작과 코드에서만 발견한 동작을 구분합니다. |
| “인증 후 작업공간을 선택하도록 변경해 줘.” | 제품 개발 중 기존 조건을 먼저 확인합니다. 합의된 변경에 맞춰 해당 조건과 관련 API·시나리오·케이스를 같은 작업에서 갱신하고 검증합니다. |
| “현재 브랜치에서 명세가 빠진 곳만 알려 줘.” | 파일을 바꾸지 않고 조건별 차이, 미확인 근거와 다시 볼 테스트를 알려 줍니다. |

제품 루트에서 `python3 -B "$SKILL/scripts/check_specs.py" docs`로 문서 연결을 확인합니다. `SKILL`은 설치된 `spec-flow` 디렉터리의 절대 경로입니다. 끝에 `--related API-AUTH-001` 또는 `--related MODULE-AUTH`를 붙이면 변경 시 확인할 기능 ID가 나옵니다. [이전 양식](../plugins/maymust/skills/spec-flow/assets/example/index.md)은 `docs/specs`를 지정합니다. 실제 역할별 접근과 제품 동작은 별도로 검증합니다.

공통 지침을 불러온 세션에서는 매번 스킬 이름을 말하지 않아도 제품 동작을 바꾸는 작업에서 명세를 확인합니다. 명세 조회와 갱신은 AI가 작업할 때 수행합니다. 별도 동기화 서비스나 파일 감시기는 없습니다. 문서만 요청하면 구현을 고치지 않습니다. 내부 정리만 했다면 명세를 그대로 둡니다.

제품 저장소에는 기대 동작과 검증 방법을 남깁니다. 실행 결과와 QA 이력은 해당 제품의 검증 도구에서 관리합니다. 로컬 문서 관리에는 MCP가 필요 없습니다. HelpDev에 제안을 보내는 절차는 [4.9](#49-기능명세와-테스트-설계)에서 별도로 다룹니다. PR을 요청하면 해당 제품의 변경 내역과 검증 근거를 넘기고 담당자가 병합을 결정합니다.

## 5. 스킬 레퍼런스

Claude에서는 `/maymust:<스킬>`, Codex에서는 `$maymust:<스킬>`로 호출합니다.

### 작업 흐름 스킬

#### `commit`

- **언제**: 스테이지된 변경을 팀 규약으로 커밋할 때
- **호출**: `/maymust:commit`(모드 제안), `/maymust:commit meaningful`, `/maymust:commit wip`
- **하는 일**: diff를 읽고 `<type>(<scope>): <한글 설명>` 제목과 한글 본문(왜·어떻게·검증)을 제안한 뒤, 확인을 받아 커밋합니다. meaningful 본문에는 검증 섹션이 필수이고, 하지 않은 검증은 미실시로 적습니다.
- **주의**: `dev`·`main`에서는 경고 후 명시적인 확답이 있어야 진행합니다. `git add .` 자동 실행, `--no-verify`, `Co-Authored-By`, `(#N)` 수동 추가는 금지입니다.

#### `pull-request`

- **호출**: `/maymust:pull-request`
- **하는 일**: base(기본 `dev`) 대비 브랜치 전체 변경을 읽고, 규모(소형·중형·대형)에 맞는 본문을 만듭니다. 섹션은 Why, What changed, Design decisions, Review focus, Screenshots, Out of scope / Follow-up, Self-verification입니다.
- **근거 규칙**: Design decisions의 판단마다 근거(커밋 SHA, PR 번호, `file:line`, 실행한 명령과 결과)를 같은 줄에 붙이고, 없으면 `근거 없음`이라고 씁니다. 리뷰 중 뒤집힌 판단은 지우지 않고 `정정:` 줄로 남깁니다.
- **5단계 루프**: 직접 테스트, 셀프 리뷰, 다른 LLM 리뷰, 피드백 선별, Playwright. 하지 않은 단계는 `[ ] 미수행: <이유>`로 적습니다.
- **주의**: `main` 대상은 릴리즈 PR만 허용합니다. UI 변경을 스크린샷 없이 ready로 올리지 않습니다. 영향이 넓은 변경은 blast-radius 결과를, 성능 수치는 benchmark-checklist로 검증한 대표 수치 하나를 넣습니다.

#### `self-review`

- **호출**: `/maymust:self-review [PR 번호]`
- **하는 일**: PR 본문의 Why, Design decisions, Out of scope를 의도로 보고 diff와 맞는지 확인합니다. 렌즈는 의도 일치, 엣지 케이스, 잔재, 복잡도, 네이밍, 테스트, 보안·데이터입니다.
- **테스트 판정**: 동작을 깨뜨리면 실패하고, 내부 구현만 바꾸면 통과하는 테스트인지 봅니다.
- **주의**: 작성한 세션에서 바로 실행하면 편향 경고가 붙습니다.

#### `codex-review`

- **호출**: `/maymust:codex-review <PR 번호|URL>`, 옵션 `--once`, `--max <1|2>`, `--uncommitted`, `--base <ref>`, `--commit <sha>`
- **하는 일**: 새 `codex exec -s read-only` 세션이 리뷰어가 됩니다. 현재 세션은 리뷰어가 낸 blocker·must-fix를 재현한 뒤 `fix`(재현됨, 비시험 코드 30줄 이하 수정)·`rebut`(반증 첨부)·`defer`(이 diff가 만든 결함이 아니거나 사람이 고칠 수 있는 드문 경우)·`ask`(작은 수정이 없는 보안·데이터 지적, 사용자 결정)로 분류하고 `fix`만 고칩니다. R1은 전체 변경을, R2부터는 직전에 리뷰한 상태 이후의 변경만 리뷰하며, 최대 3라운드입니다.
- **통과**: 분류 뒤 열린 blocker·must-fix가 0이면 통과입니다. `rebut`·`defer`는 작성자가 아닌 쪽(사용자)이 확인해야 닫힙니다. PR 모드에서는 분류표와, 리뷰한 head SHA에 묶인 `loop-review:pass` 마커를 한 PR 코멘트로 남깁니다. 3라운드 뒤에도 열린 지적이 있으면 마커 없이 남은 지적과 분류·근거를 보고합니다. 이후 새 커밋이 생기면 마커는 무효가 됩니다.
- **전제**: Codex 로그인이 필요합니다. 수정을 커밋하는 루프(PR 모드, `--base`, `--commit`, 인자 없이 실행해 브랜치 범위가 선택된 경우)는 깨끗한 작업 트리와 보호 브랜치(`main`, `master`, `dev`, `develop`, 원격 기본 브랜치)가 아닌 작업 브랜치가 필요하고, PR 모드에서는 현재 브랜치와 HEAD가 PR head와 같아야 합니다. 아직 커밋하지 않은 변경은 `--uncommitted`로 리뷰하며(미추적 파일 포함, 수정은 작업 트리에 남김), `--once`는 수정·커밋 없이 한 번만 리뷰합니다.
- **주의**: `--once`와 PR이 아닌 범위의 통과는 머지 증거가 아닙니다. 자동 머지는 하지 않습니다.

#### `merge-loop-review-gate`

- **언제**: "머지해줘" 같은 요청에서 머지 절차보다 먼저 적용됩니다.
- **하는 일**: 현재 PR head의 통과 마커를 확인합니다. 마커가 없으면 codex-review 루프를 진행하고, 3라운드 뒤에도 열린 지적이 남으면 머지를 막습니다.
- **통합 PR 면제**: 장기 브랜치끼리 합치는 PR에 새 코드(어느 장기 브랜치에도 없는 커밋)가 없으면 `eligible`로 판정하고, 사용자 승인을 받아 리뷰를 면제합니다. 면제하면 근거를 담은 기록 코멘트를 남깁니다.

#### `merge`

- **호출**: `/maymust:merge [PR 번호]`
- **머지 방식**: 작업 PR은 squash로 머지하고 head 브랜치를 지웁니다. 장기 브랜치끼리의 통합 PR은 merge commit으로 머지하고, head가 장기 브랜치면 보존합니다.
- **게이트**: 리뷰 마커(또는 통합 PR 면제), OPEN·draft 아님, 작성자 일치(경고), 충돌 없음, 리뷰 승인(경고), CI 통과, base 방향, 제목 규칙
- **제목 규칙**: `<type>(<scope>): <명사형 요약> (#<PR 번호>)`. 요약에 한글이 있어야 하고, `추가`·`수정`·`병합` 같은 동작 명사로 끝나야 합니다.
- **본문**: Self-verification과 Screenshots 절을 지우고 나머지를 커밋 본문으로 씁니다.
- **실행**: 미리보기를 보여 주고 승인을 받은 뒤 `--match-head-commit`으로 실행합니다. 이후 base를 동기화하고 로컬 작업 브랜치를 정리합니다.
- **금지**: `--rebase`, 통합 PR의 squash, 장기 브랜치 삭제, 명시적 요청이 없는 `--admin`

### 분석 스킬 (pstack에서 이식)

#### `blast-radius`

- **언제**: PR 전에 변경이 diff 밖에서 무엇을 깨뜨릴 수 있는지 점검할 때, 작은 diff를 믿기 어려울 때
- **호출**: `/maymust:blast-radius [PR 번호|커밋]`
- **핵심**: 호출자 목록이 아니라 변경이 안전하다는 근거가 되는 사실 하나를 찾아 실행으로 증명합니다. 확신 단계는 주장, 위치, 불가능 증명, 실행, 재현 순서로 높아집니다.
- **결과**: 무엇이 바뀌었나, 안전 근거, 위험, 확인했지만 문제없음, 머지 전 확인. 안전 근거와 위험은 PR의 Design decisions와 Review focus로 옮깁니다.
- **주의**: 증명용 스크립트는 저장소 밖에 둡니다. 계속 남길 가치가 있을 때만 테스트로 옮깁니다.

#### `benchmark-checklist`

- **언제**: 속도 향상, 회귀, 처리량, 지연 같은 수치를 보고하거나 그 수치로 결정할 때
- **7개 질문**: 왜 두 배가 아닌가(한계 요인), 튜닝했나, 물리적 한계를 넘었나, 오류가 났나, 재현되나(번갈아 5회 이상, 중앙값과 범위), 중요한가(전체 경로 대비 비중), 작업이 실제로 일어났나
- **보고**: 판정을 먼저 쓰고 단위, 실행 횟수, 범위, 한계 요인을 함께 적습니다. 조건을 채우지 못하면 "판단 불가"로 적습니다.

#### `how`

- **호출**: `/maymust:how <질문>` (명시 호출 전용)
- **하는 일**: 하나의 읽기 전용 서브에이전트가 탐색과 설명을 한 번에 수행합니다. 해당 기능이 없는 호스트에서는 현재 세션에서 같은 작업을 수행합니다.
- **결과**: 처음 맡는 시니어 엔지니어가 작업을 시작할 수 있는 수준의 아키텍처 설명. 기존 다중 탐색자·별도 종합자 및 두 참조 프롬프트는 upstream을 따라 제거했습니다.

#### `why`

- **호출**: `/maymust:why <질문>` (명시 호출 전용)
- **하는 일**: 대상의 도입 커밋·PR 논의와 이후 변경 기록을 먼저 읽고, 기록이 부족하면 접근 가능한 다른 출처를 조사합니다.
- **결과**: 작성자가 남긴 근거를 인용하고 자신의 추론과 기록이 답하지 못하는 점을 구분합니다. 이전의 강제 다중 출처·고정 신뢰도 등급·상세 참조 템플릿은 유지하지 않습니다.

### 발표 자료 스킬

#### `glance-test`

- **언제**: 발표 전에 슬라이드가 3초 안에 핵심 메시지 하나를 전하는지 점검할 때. 낸시 두아르테(Nancy Duarte)가 알린 글랜스 테스트 기준을 씁니다.
- **호출**: `/maymust:glance-test <덱 파일> [화면 크기]` (명시 호출 전용). 크기를 주지 않으면 1600×900을 씁니다. 의도한 메시지나 발표자 노트가 있으면 함께 줍니다.
- **하는 일**: 장마다 발표 크기 이미지를 만들고(HTML은 스킬의 `scripts/render_html.py`, PDF는 `pdftoppm`이나 Chrome PDF 뷰어, PPTX는 PowerPoint에서 PDF로 내보낸 뒤 PDF와 같게 처리), 덱 내용을 모르는 검토자가 PASS·BORDERLINE·FAIL로 판독합니다. 3초 뒤 남는 메시지를 의도와 비교하고, 보이는 글자 수·시각 단위 수·가장 작은 글자 크기를 근거로 덧붙입니다.
- **결과**: 판정별 장 수와 본보기 장, 실패 장 표(3초 뒤 남는 것, 원인, 고칠 방향), 원인별로 묶은 경계 장, 고칠 때 지킬 것, 세부 자료를 옮길 곳
- **주의**: 점검할 때는 덱을 고치지 않고 고칠 범위(전부 / 제목과 군더더기만 / 실패 장만)를 묻습니다. 고친 뒤에는 바뀐 장만 다시 판독해 수정 전후 판정을 보여 줍니다. HTML 렌더링에는 macOS·Linux에서 Python 3과 Chrome이 필요합니다. Claude Code와 Codex는 PPTX를 직접 보지 못하고, Codex는 PDF도 직접 보지 못해서 이미지로 바꿔야 합니다. PowerPoint로 내보낼 때는 출력 폴더에 대한 "파일 액세스 부여" 창이 뜰 수 있습니다. LibreOffice로 변환하면 덱의 글꼴이 없을 때 글자가 빠질 수 있어서, PowerPoint나 Keynote가 없을 때만 씁니다.

### 공통 지침 스킬

- `team-defaults`: 세션 시작 훅이 주입하는 공통 지침입니다. 훅이 없는 환경에서 직접 호출합니다.
- `karpathy-guidelines`, `verification-before-completion`: 공통 지침의 원문입니다. 필요한 단계에서 모델이 읽습니다.
- `attention-kind`, `spartan`, `rundown`, `tldr`: [응답 스타일 바꾸기](#응답-스타일-바꾸기)를 참고합니다.

### 공개 Codex 플러그인

| 스킬 | 용도 | 필요 조건 |
| --- | --- | --- |
| `independent-review:claude-review` (`$claude-review`) | Codex 세션에서 별도 Claude Code 백그라운드 세션으로 PR을 읽기 전용 리뷰하고, 검증된 blocker·must-fix만 최소 수정 | `claude`(로그인), `gh`, `git`, `jq` |
| `independent-review:loop-review` (`$loop-review`) | `codex-review`와 같은 codex 리뷰·수정 루프의 범용판 | `codex`(로그인), `gh`, `git` |
| `resource-status-sheets` (`$resource-status-sheets`) | DailyUpdates CSV와 Google Sheets 템플릿으로 팀원별 월별 현황표 생성 | Python 3, Google Drive·Sheets 커넥터 |

공개 플러그인은 사내 경로, 저장소 규칙, Google Drive URL을 포함하지 않고, 사용자의 현재 저장소 컨벤션과 실행 시 입력을 기준으로 동작합니다.

`resource-status-sheets`의 동작 세부 사항은 다음과 같습니다.

- 행 생성기는 고객사 추론을 기본으로 끄고, `--customer-hint`가 있을 때만 명백한 고객명을 채웁니다.
- 템플릿·폴더 URL, 휴일, CSV 헤더, 근무지 매핑은 실행할 때 입력합니다.
- 반차의 `Note`·`TodaySummary`는 당일에, `TomorrowPlan`은 다음 영업일에 적용하며, 근무지 이동과는 독립적입니다.
- XLSX로 내보낼 때는 빈 근무시간 수식, 줄바꿈, 행 높이를 검증합니다.

## 6. 자동 훅

| 훅 | 시점 | 동작 |
| --- | --- | --- |
| SessionStart | 새 세션, 재개, 초기화, 압축 직후 | `team-defaults` 공통 지침을 컨텍스트에 주입 |
| PreToolUse(branch-guard) | 셸 명령 실행 전 | `git commit`이 실제로 실행될 폴더가 `dev`·`main` 브랜치면 사용자 확인을 요청 |

- Claude는 `hooks/hooks.json`, Codex는 `hooks/codex-hooks.json`을 읽고, 두 설정이 같은 스크립트를 실행합니다.
- Codex에서는 `/hooks`에서 신뢰해야 훅이 동작하고, 훅 정의가 바뀌면 다시 검토해야 합니다.
- branch-guard는 셸의 현재 폴더가 아니라 커밋이 실제로 실행될 폴더(실효 폴더)의 브랜치로 판정합니다. 실효 폴더는 Codex의 `tool_input.workdir`(없으면 훅 입력의 `cwd`)에서 시작해, 명령 안의 `cd <경로>`와 `git -C <경로>`를 차례로 반영한 폴더입니다. 그래서 메인 체크아웃(`dev`)에 머무는 셸에서 `cd <워크트리> && git commit`이나 `git -C <워크트리> commit`을 실행하면 워크트리의 브랜치로 판정합니다. 명령 하나에 커밋이 여럿이면 하나라도 `dev`·`main`일 때 확인을 요청합니다.
- detached HEAD 상태인 폴더, git 저장소가 아닌 폴더, 변수나 명령 치환이 들어가서 확인할 수 없는 경로(`cd "$DIR"` 등)의 커밋은 통과시킵니다.
- **알려진 한계**: `--git-dir`·`--work-tree`로 저장소를 직접 지정한 커밋과 git alias(`git ci` 등)로 실행한 커밋은 판정하지 않고 통과시킵니다. 명령은 Python `shlex`로 나누기 때문에 따옴표·주석·`$(...)`의 경계와 리다이렉션의 위치를 셸만큼 정확히 구분하지 못합니다. 그래서 따옴표나 주석 안의 `;` 뒤에 `cd`가 오는 명령, 그리고 명령 이름 앞이나 `git`과 `commit` 사이나 닫는 괄호 바로 뒤(`(cd <경로>)>/dev/null`)에 리다이렉션이 있는 명령은 판정이 틀릴 수 있습니다. `"$(cat <<'EOF' ...)"` 안에 `"`가 홀수 개 있는 명령처럼 따옴표 짝이 맞지 않게 보이는 명령은 통과시킵니다. 또 `claude -p` 같은 비대화형 실행에서는 확인 요청이 거부로 처리됩니다.

## 7. 릴리즈 (관리자)

1. **버전 갱신**: 작업 PR에서 `.claude-plugin/marketplace.json`, `plugins/maymust/.claude-plugin/plugin.json`, `plugins/maymust/.codex-plugin/plugin.json`의 version을 함께 올립니다. 세 값이 같은지는 테스트가 검사합니다. 두 런타임 모두 버전별로 설치본을 구분하므로, 버전을 올리지 않으면 팀원이 새 버전을 받지 못합니다.
2. **릴리즈 PR**: 작업 PR이 `dev`에 머지된 상태에서 `/maymust:pull-request`로 base `main`, head `dev`인 PR을 만듭니다. 제목은 `chore(release): maymust <버전> dev 변경을 main 에 병합` 형식입니다.
3. **머지**: `/maymust:merge`가 통합 PR로 판정해 merge commit으로 머지하고 `dev`를 보존합니다. `main`에 새로 들어가는 코드가 이미 리뷰된 커밋뿐이면 리뷰 면제(`eligible`)를 승인하고 기록 코멘트를 남깁니다. 머지 전에 저장소의 merge queue와 head 브랜치 자동 삭제 설정이 꺼져 있는지도 확인합니다.
4. **안내**: 팀원에게 [업데이트](#2-업데이트) 명령을 안내합니다.

예: 0.8.0은 작업 PR #8을 `dev`에 squash 머지한 뒤, 릴리즈 PR #9로 `main`에 merge commit 머지해 배포했습니다.

공개 Codex 플러그인(`independent-review`, `resource-status-sheets`)의 버전은 각각의 `.codex-plugin/plugin.json`에서 SemVer로 따로 관리합니다.

## 8. 문제 해결

### 업데이트가 반영되지 않는다

1. 새 버전이 `main`에 릴리즈되었는지 확인합니다. `dev`에만 있는 변경은 받을 수 없습니다.
2. Claude에서 `marketplace update` 다음에 `claude plugin update maymust@maymust-ai-dev-playbook`까지 실행했는지 확인합니다.
3. 새 세션을 시작했는지 확인합니다. 갱신은 새 세션부터 적용됩니다.
4. 추적 브랜치가 `main`인지 확인합니다([1장](#추적-브랜치-확인과-main-전환)).

### Chat 탭에서 슬래시 명령이 거부된다

Chat 탭은 플러그인 스킬을 지원하지 않습니다. Desktop의 Code 탭이나 CLI에서 사용합니다.

### Codex에서 공통 지침이 적용되지 않는다

`/hooks`에서 maymust 훅을 신뢰했는지, Python 3가 설치되어 있는지 확인합니다. 훅을 쓸 수 없으면 `$maymust:team-defaults`를 직접 호출합니다.

### `codex-review`가 시작하지 않는다

- `codex login status`로 로그인 상태를 확인합니다.
- 수정을 커밋하는 루프(PR 모드, `--base`, `--commit`)라면 작업 트리가 깨끗한지 확인합니다. 미추적 파일도 막는 원인이 됩니다. 아직 커밋하지 않은 변경을 리뷰하려면 `--uncommitted`를, 수정 없이 한 번만 리뷰하려면 `--once`를 씁니다.
- 수정을 커밋하는 루프는 `dev`·`main` 같은 보호 브랜치가 아닌 작업 브랜치에서 실행합니다.
- PR 모드에서는 현재 브랜치가 PR head 브랜치이고, 로컬 HEAD가 원격 PR head와 같아야 합니다.

### 머지가 막힌다

- **리뷰 마커 없음 또는 오래됨**: 마커를 남긴 뒤 새 커밋이 생겼다면 `codex-review`를 다시 실행합니다.
- **통합 PR**: 면제 판정이 `eligible`이 아니면(`blocked`) 리뷰 루프를 진행합니다.
- **CI 실패·대기, 충돌**: 원인을 해결한 뒤 다시 시도합니다.
- **제목 규칙**: 요약이 동작 명사로 끝나지 않으면 머지 스킬이 정규화를 제안하거나 확인을 요청합니다.

### 워크트리에서 머지한 뒤 로컬 정리가 실패한다

`dev`가 다른 체크아웃(예: 메인 저장소 폴더)에 이미 체크아웃되어 있으면, 워크트리에서는 `git switch dev`를 할 수 없습니다. 이때는 메인 체크아웃에서 `git pull --ff-only`로 `dev`를 동기화하고, 작업 브랜치는 워크트리를 정리할 때 함께 지웁니다. 저장소 밖에서 `gh pr merge <N> -R MayMustAI/ai-dev-playbook ...`로 머지하면 gh가 로컬 브랜치 전환을 시도하지 않습니다.

### `dev`·`main`에서 커밋하려 하면 확인 창이 뜬다

branch-guard 훅의 의도된 동작입니다. 작업 브랜치를 만들어 커밋합니다.

### `/maymust:why`가 Notion·Slack·Linear를 조사하지 못했다

해당 MCP가 연결·인증되어 있어야 합니다. Claude Code에서는 `/mcp`나 claude.ai 커넥터 설정에서 인증합니다. 커밋·PR 기록만으로 충분하면 별도 MCP 조회를 강제하지 않습니다. 추가 출처가 필요한데 접근할 수 없으면 그 한계를 밝힙니다.

## 9. 플레이북 개발

### 저장소 구조와 런타임 구분

- Claude 전용 파일은 `.claude-plugin/`만 씁니다.
- Codex 전용 파일은 `.codex-plugin/`과 `.agents/plugins/`만 씁니다.
- `plugins/maymust/skills/`는 두 런타임이 함께 쓰는 단일 원본입니다. 공개 플러그인은 Codex 매니페스트만 제공합니다.
- 훅 설정은 분리되어 있습니다. Claude는 `hooks/hooks.json`, Codex는 `hooks/codex-hooks.json`을 읽습니다.

### 로컬에서 시험하기

저장소를 클론한 뒤 Claude Code를 `--plugin-dir`로 띄우면 설치하지 않고 시험할 수 있습니다.

```bash
git clone git@github.com:MayMustAI/ai-dev-playbook.git
cd ai-dev-playbook
claude --plugin-dir plugins/maymust
```

Claude 안에서 `/maymust:<스킬>`로 호출해 보고, 파일을 고친 뒤에는 `/reload-plugins`로 다시 불러옵니다. 설치된 버전에 없는 새 스킬도 이 방식으로 시험할 수 있습니다.

Codex는 로컬 사본을 마켓플레이스로 연결한 뒤(`codex plugin marketplace add /path/to/ai-dev-playbook`) 수정할 플러그인을 활성화합니다. `~/.codex/config.toml`에 직접 적을 때는 다음 형태를 씁니다. 로컬 소스는 개발용입니다. 팀 배포를 받으려면 [1장](#codex)의 Git 소스로 다시 등록합니다.

```toml
[marketplaces.maymust-ai-dev-playbook]
source_type = "local"
source = "/path/to/ai-dev-playbook"

[plugins."maymust@maymust-ai-dev-playbook"]
enabled = true

[plugins."independent-review@maymust-ai-dev-playbook"]
enabled = true

[plugins."resource-status-sheets@maymust-ai-dev-playbook"]
enabled = true
```

### 검증 명령

```bash
python3 ~/.codex/skills/.system/skill-creator/scripts/quick_validate.py <skill-dir>
codex plugin list --marketplace maymust-ai-dev-playbook --available --json
python3 -B -m unittest discover -s plugins/resource-status-sheets/skills/resource-status-sheets/tests -v
python3 -B -m unittest discover -s plugins/maymust/skills/merge-loop-review-gate/tests -v
python3 -B -m unittest discover -s plugins/maymust/hooks/tests -v
python3 -B -m unittest discover -s scripts/tests -v
python3 -B -m unittest discover -s plugins/maymust/skills/glance-test/tests -v
claude plugin validate plugins/maymust
```

현재 `quick_validate.py`는 Claude 전용 필드인 `disable-model-invocation`을 허용하지 않아서, 이 필드가 있는 스킬(`how`, `why`, `glance-test`, Attention Span 스킬)은 `Unexpected key(s)`와 함께 실패(종료 코드 1)합니다. 이런 스킬은 Claude 플러그인 검증과 단위 테스트로 확인합니다. 검증을 통과시키려고 서드파티 원본(예: Attention Span 스킬)의 필드를 지우지 않습니다. Codex의 호출 정책은 각 스킬의 `agents/openai.yaml`에 따로 있습니다.

### 스킬을 추가하거나 고칠 때

- `skills/<이름>/SKILL.md`에 `name`, `description` frontmatter를 둡니다. Codex 표시 정보와 호출 정책은 `agents/openai.yaml`에 둡니다.
- 서브에이전트를 여러 개 띄우는 등 비용이 큰 스킬은 두 런타임 모두 명시 호출 전용으로 둡니다. Claude는 `disable-model-invocation: true`, Codex는 `policy.allow_implicit_invocation: false`입니다.
- Claude와 Codex가 같은 `skills/`를 쓰므로, 서브에이전트처럼 한쪽에만 있는 기능은 "쓸 수 있으면 병렬, 아니면 순서대로"처럼 선택 사항으로 씁니다.
- `team-defaults`의 `../` 링크 수는 테스트에 고정되어 있습니다(현재 8개). 링크를 더하거나 빼면 테스트도 함께 고칩니다.
- 저장소 분석에는 [공통 분석 지침](../plugins/maymust/skills/qa-design/references/product-analysis-prompt.md)을 사용합니다. 기능 목록 작성과 세부 명세 설계에 같은 원문을 쓰고, 제품 자료와 응답 형식은 호출 단계에서 따로 제공합니다. 다른 서비스가 원문을 복사해 사용하는 경우 그 사본도 별도로 동기화합니다.
- `maymust`의 codex 리뷰어 프롬프트와 `independent-review` loop-review의 리뷰어 프롬프트는 같은 파일로 유지합니다. 테스트가 두 파일의 일치를 검사합니다.

### 외부 자료를 들여올 때

| 방식 | 기준 | 기록 |
| --- | --- | --- |
| 원본 그대로 복사 | Superpowers, Attention Span, Karpathy, pstack 독립 스킬 4개 | `third-party/skills.lock.json`의 `files`에 원본 경로와 sha256. 팀 조정은 `team-defaults`에 분리 |
| 수정해서 이식 | 기존 팀 워크플로우에 포함된 pstack 원칙 3개만 | lock의 `adapted`에 원본 경로와 원본 sha256, 각 파일 첫 줄에 출처 주석 |

두 방식 모두 고정 commit을 쓰고, 원본 라이선스를 `third-party/`에 보존하고, [THIRD_PARTY_NOTICES](../plugins/maymust/THIRD_PARTY_NOTICES.md)를 갱신합니다. 출처 기록은 테스트가 검사합니다.

### 업스트림 갱신 확인

저장소 루트에서 아래 명령을 실행하면, lock에 기록된 출처마다 최신 commit을 받아 파일 해시를 비교하고 결과를 JSON으로 출력합니다.

```bash
python3 scripts/check_upstream.py            # 비교만 합니다
python3 scripts/check_upstream.py --apply    # 안전한 출처만 파일과 lock을 갱신합니다
```

- `changed`가 `false`이면 갱신할 내용이 없습니다. 업스트림에 새 commit이 있어도 가져온 파일이 같으면 고정 commit을 바꾸지 않습니다.
- `--apply`는 출처 단위로 적용합니다. 추적하는 경로가 사라졌거나(`missing`), 라이선스 파일이 바뀌었거나, 수정해서 이식한 자료(`adapted`)의 원본이 바뀐 출처는 `blocked`에 이유를 적고 건드리지 않습니다. 고정 commit은 lock에 기록된 그 출처의 모든 해시와 맞아야 하기 때문입니다.
- 업스트림에서 옮겨진 경로는 lock의 `upstream_path`를 손으로 고칩니다. 원본이 바뀐 이식 자료는 바뀐 내용을 읽고 필요한 부분을 손으로 옮긴 뒤, commit과 해시, 출처 주석을 함께 갱신합니다.
- 파일을 갱신했으면 THIRD_PARTY_NOTICES의 표와 버전 문구를 고치고, 세 매니페스트의 버전을 올리고, 단위 테스트를 실행합니다.
- 명령이 오류로 끝나면 커밋하지 않습니다. 업스트림 조회 중 오류(clone 실패 등)로 끝났다면 파일은 바뀌지 않았습니다. 파일을 쓰는 중 오류가 났다면 `git restore`로 되돌린 뒤 다시 실행합니다.

### 변경 반영 순서

작업 브랜치 → PR → 리뷰 → `dev`에 squash 머지 → 릴리즈 PR로 `main`에 merge commit 머지. 플레이북 자체의 스킬을 써서 진행합니다.

### pstack 동기화 정책

독립 스킬 4개 본문은 upstream 원본을 그대로 유지합니다. 삭제·통합·구조 변경도
업스트림 근거를 확인해 따라가며, 이전 팀 확장 보존을 이유로 임의 fork하지 않습니다.
호스트별 도구 명칭·실행 가능 여부는 team-defaults와 agents/openai.yaml에서만 대응합니다.
현재 스크립트의 copied 파일 갱신 외에 삭제·경로 재매핑·embedded 원칙 변경은
예약 에이전트가 검증된 패치와 draft PR로 처리하며, 라이선스 검토와 무결성 검증을 생략하지 않습니다.
