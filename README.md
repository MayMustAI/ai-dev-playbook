# AI Dev Playbook

**MayMust v0.15.0** · [릴리스 노트](https://github.com/MayMustAI/ai-dev-playbook/releases/tag/v0.15.0) · [설치](#설치) · [업데이트](#업데이트)

이 레포는 MayMust 팀 컨벤션용 **Claude Code/Codex 플러그인**과 누구나 설치할 수 있는 범용 **Codex 플러그인**을 함께 배포합니다. 설치, 일하는 흐름, 스킬별 사용법, 문제 해결은 **[매뉴얼](docs/MANUAL.md)**에 정리되어 있습니다.

## v0.15.0에서 달라진 점

`/maymust:qa-design`으로 기능명세의 인수 조건마다 테스트 시나리오와 케이스를 연결할 수 있습니다. 제품 동작이 바뀐 PR을 만들 때는 명세 누락과 재검증 후보를 읽기 전용으로 확인해 대화에만 표시합니다.

| 하고 싶은 일 | 요청 예시 |
| --- | --- |
| 기능명세 작성 | `/maymust:qa-design 로그인 실패 시 계정 잠금 조건을 코드와 대조해 정리해 줘` |
| 테스트 누락 확인 | `/maymust:qa-design 이 PR에서 권한이 바뀐 기능과 다시 실행할 테스트를 찾아줘` |
| 이상 동작 조사 | `/maymust:qa-create 비밀번호를 한 번 틀렸는데 계정이 잠겼어. 기존 제보가 있는지 확인해 줘` |

**Must Helpdesk**는 승인된 로컬 합성 데이터 환경에서 HelpDev MCP를 시범 사용합니다. 사용자가 요청한 검토 제안은 사람이 확인한 뒤 저장합니다. PR·머지 시 QA 상태는 자동으로 바뀌지 않습니다.

**Fractos Blue**는 기존 Notion QA DB와 승인 절차를 유지합니다. 제품이 일치하지 않거나 연결이 실패해도 다른 저장소에 대신 기록하지 않습니다. [제품별 QA 처리 기준](docs/qa-product-routing.md)에서 지원 범위를 확인하세요.

## 제품 명세 관리 스킬 (개발 버전)

`/maymust:spec-flow` 또는 `$maymust:spec-flow`로 “이 제품의 로그인 명세를 저장소에 만들고 인수 조건별 테스트를 연결해 줘”라고 요청할 수 있습니다. 기능이 바뀌면 같은 명세를 찾아 갱신합니다. [새 문서 양식](plugins/maymust/skills/spec-flow/assets/example-v2/docs/README.md)은 기능에서 API 작업·코드 위치·인수 조건과 테스트 설계를 따라가고, 반대로 특정 API를 쓰는 기능도 확인할 수 있습니다. [기존 제품과 새 제품에서 쓰는 방법](docs/MANUAL.md#410-제품-저장소에-명세-남기기)을 참고하세요.

## 이 레포에 뭐가 있나

| 경로 | 내용 |
| --- | --- |
| `docs/MANUAL.md` | 설치·업데이트·일하는 흐름·스킬 레퍼런스·문제 해결·플레이북 개발 매뉴얼 |
| `.claude-plugin/marketplace.json` | Claude Code 팀 내부 마켓플레이스 정의 |
| `.agents/plugins/marketplace.json` | Codex 마켓플레이스 정의 |
| `plugins/maymust/.claude-plugin/plugin.json` | Claude Code용 `maymust` 플러그인 매니페스트 |
| `plugins/maymust/.codex-plugin/plugin.json` | Codex용 `maymust` 플러그인 매니페스트 |
| `plugins/maymust/skills/` | 팀 워크플로우 10개(제품 명세 관리·테스트 설계 포함) + 분석 스킬 4개(pstack 원본 동기화) + 발표 점검 1개 + 공통 지침 1개 + 외부 스킬 6개 |
| `plugins/maymust/hooks/` | 세션 시작 공통 지침 주입 및 Claude/Codex별 보호 브랜치 가드 |
| `plugins/maymust/third-party/` | 외부 스킬의 고정 commit·파일 hash·원본 라이선스 |
| `plugins/independent-review/` | 범용 독립 리뷰 플러그인 (`claude-review`, `loop-review`) |
| `plugins/resource-status-sheets/` | DailyUpdates CSV 기반 월별 리소스 현황표 플러그인 |

## MayMust 팀 스킬

| 호출 | 역할 |
| --- | --- |
| [`/maymust:commit`](plugins/maymust/skills/commit/SKILL.md) | 스테이지된 변경을 팀 컨벤션(Conventional Commits · 한글 본문) 으로 커밋. `meaningful` / `wip` 2 모드 |
| [`/maymust:pull-request`](plugins/maymust/skills/pull-request/SKILL.md) | 제품 변경의 명세 영향을 읽기 전용으로 확인하고 사람과 AI가 검토할 PR 생성. 5단계 루프 대화형 확인 |
| [`/maymust:merge`](plugins/maymust/skills/merge/SKILL.md) | 작업 PR은 squash, 장기 브랜치끼리 합치는 통합 PR은 merge commit으로 판정해 머지 + 게이트(작성자·리뷰·mergeable·CI·명사형 제목). `(#PR)` 접미사와 Self-verification/Screenshots 스트립을 강제하고, 머지 후 base 동기화·작업 브랜치 정리(장기 브랜치는 보존) |
| [`/maymust:self-review`](plugins/maymust/skills/self-review/SKILL.md) | 5단계 루프 step 2. PR 본문의 의도(Why/Design decisions) vs 구현(diff) 매칭 렌즈로 구조화 리뷰. 세션 편향 경고 내장 |
| [`/maymust:codex-review`](plugins/maymust/skills/codex-review/SKILL.md) | 새 읽기 전용 Codex 세션의 리뷰·최소 수정·재리뷰 루프. PR 통과 시 실제 리뷰한 head SHA에 연결된 마커 생성 |
| [`/maymust:merge-loop-review-gate`](plugins/maymust/skills/merge-loop-review-gate/SKILL.md) | 머지 전 현재 PR head의 독립 리뷰 통과 마커를 확인. 누락·오래된 마커는 머지 차단. 이미 리뷰된 커밋만 담긴 통합 PR은 사용자 승인으로 면제 |
| [`/maymust:spec-flow`](plugins/maymust/skills/spec-flow/SKILL.md) | 제품 저장소의 기능·API 명세 초기 작성과 갱신, 목차와 인수 조건·TS·TC 연결 점검 |
| [`/maymust:qa-design`](plugins/maymust/skills/qa-design/SKILL.md) | [저장소 전체 기능 분석](plugins/maymust/skills/qa-design/references/product-analysis.md), 기능명세·인수 조건·시나리오·케이스 설계, 변경 영향과 누락 점검, 요청 시 HelpDev 검토 제안 |
| [`/maymust:qa-create`](plugins/maymust/skills/qa-create/SKILL.md) | 사용자 제보와 기존 사례를 조사하고 요청에 따라 HelpDev 검토 링크 생성 또는 Notion QA 카드 등록 |
| [`/maymust:qa-sync`](plugins/maymust/skills/qa-sync/SKILL.md) | HelpDev는 요청한 카드 내용의 수정 검토, Notion은 착수·PR·머지·릴리스·재검증 반영 |

## 분석 스킬 (pstack 원본 동기화)

[pstack](https://github.com/cursor/plugins/tree/main/pstack)의 선택한 스킬을 고정 commit 기준으로 가져오며, 독립 스킬 4개의 본문은 원본 그대로 유지합니다. pstack 자체는 설치하지 않으며, Claude Code와 Codex에서 같은 스킬을 씁니다.

| 호출 | 역할 |
| --- | --- |
| [`/maymust:blast-radius`](plugins/maymust/skills/blast-radius/SKILL.md) | 변경이 diff 밖에서 깨뜨릴 수 있는 것을 찾고, 안전 근거가 되는 사실 하나를 실행으로 증명. 결과는 PR의 Design decisions·Review focus로 연결 |
| [`/maymust:benchmark-checklist`](plugins/maymust/skills/benchmark-checklist/SKILL.md) | 성능 수치를 보고하거나 그 수치로 결정하기 전에 7개 질문(한계 요인·튜닝·물리적 한계·오류·재현성·전체 비중·실제 실행)으로 검증 |
| [`/maymust:how`](plugins/maymust/skills/how/SKILL.md) | 코드·서브시스템 동작을 단일 읽기 전용 탐색으로 설명. 읽기 전용 서브에이전트를 사용하므로 명시 호출 전용 |
| [`/maymust:why`](plugins/maymust/skills/why/SKILL.md) | 코드가 왜 이렇게 만들어졌는지 커밋·PR 기록을 먼저 읽고 부족하면 다른 출처로 보완. 확인된 사실과 추론을 구분. 명시 호출 전용 |

같은 출처에서 self-review·codex 리뷰어의 테스트 판정 기준("동작을 깨면 실패하고 내부만 바꾸면 통과하는가")과 PR 본문 Design decisions의 근거 기록 규칙도 가져왔습니다. pstack의 PR·머지·자율 실행·워크트리 정리 단계는 팀의 PR·리뷰·머지 절차와 충돌하므로 가져오지 않았습니다.

## 발표 자료 점검

| 호출 | 역할 |
| --- | --- |
| [`/maymust:glance-test`](plugins/maymust/skills/glance-test/SKILL.md) | 발표 슬라이드가 3초 안에 핵심 메시지 하나를 전하는지 장별로 점검(글랜스 테스트). 덱을 발표 크기 이미지로 렌더링하고, 내용을 모르는 검토자의 판독을 의도와 대조해 실패 원인과 고칠 방향을 보고. 명시 호출 전용 |

## 공통 작업 지침

`maymust`를 설치하면 세션 시작 훅이 새 세션·재개·초기화·압축 직후마다 [`team-defaults`](plugins/maymust/skills/team-defaults/SKILL.md)의 짧은 공통 지침을 적용합니다. 결과부터 간결하게 답하고(Attention-kind), 요청 범위만 최소로 바꾸고(Karpathy Guidelines), 완료를 주장하기 전에 실제 검증 결과를 확인합니다(verification-before-completion). 측정한 성능 수치는 benchmark-checklist로 점검합니다. 응답 스타일 바꾸기와 자세한 내용은 [매뉴얼 3장](docs/MANUAL.md#3-세션마다-적용되는-공통-지침)을 참고합니다.

외부 원본은 commit SHA에 고정되어 설치 중 최신 `main`을 내려받지 않습니다. Attention Span은 **AGPL-3.0**, 세 다른 소스는 MIT를 선언합니다. pstack 독립 스킬 4개는 원본 그대로 복사하며, 기존 팀 워크플로우에 포함된 원칙 3개만 이식합니다. 원본 라이선스, Karpathy 저장소의 별도 LICENSE 파일 부재, 팀 적용 변경점은 [`THIRD_PARTY_NOTICES.md`](plugins/maymust/THIRD_PARTY_NOTICES.md)에 기록합니다.

## 공개 Codex 스킬

공개 스킬은 사내 경로·저장소 규칙·Google Drive URL을 포함하지 않습니다. 사용자의 현재 저장소 컨벤션과 런타임 입력을 기준으로 동작합니다. 필요 조건과 동작 세부 사항은 [매뉴얼 5장](docs/MANUAL.md#공개-codex-플러그인)에 있습니다.

| 플러그인 / 스킬 | 역할 |
| --- | --- |
| [`independent-review:claude-review`](plugins/independent-review/skills/claude-review/SKILL.md) | 검증된 PR diff를 별도 Claude Code auto-mode 세션에서 읽기 전용으로 리뷰하고, 현재 Codex 세션이 blocker/must-fix를 검증해 최소 수정 |
| [`independent-review:loop-review`](plugins/independent-review/skills/loop-review/SKILL.md) | 새 `codex exec -s read-only` 리뷰어와 수정 루프를 돌려 blocker/must-fix 0까지 수렴 |
| [`resource-status-sheets:resource-status-sheets`](plugins/resource-status-sheets/skills/resource-status-sheets/SKILL.md) | 사용자 제공 DailyUpdates CSV·Google Sheets 템플릿·Drive 폴더로 팀원별 월별 현황표 생성 |

## 설치

변경은 작업 PR로 `dev`에 먼저 머지되고, `dev` → `main` 릴리스 PR이 머지된 뒤에 팀원에게 배포됩니다. 그래서 설치할 때 **`main` 브랜치를 지정**합니다.

**Claude Code (CLI · Desktop Code 탭)**: 터미널에서 실행하면 Desktop Code 탭에도 적용됩니다.

```bash
claude plugin marketplace add 'MayMustAI/ai-dev-playbook#main'
claude plugin install maymust@maymust-ai-dev-playbook
```

**Codex**: 설치 후 새 세션의 `/hooks`에서 maymust 훅을 검토·신뢰합니다.

```bash
codex plugin marketplace add MayMustAI/ai-dev-playbook --ref main
codex plugin add maymust@maymust-ai-dev-playbook
```

Claude Code CLI·Desktop Code 탭·Codex에서 작동하고, Desktop의 Chat 탭과 Remote 세션에서는 작동하지 않습니다. 요구 사항, 설치 확인, 예전 안내로 설치해 `dev`를 추적하는 경우의 `main` 전환은 [매뉴얼 1장](docs/MANUAL.md#1-설치)을 참고합니다.

## 일하는 흐름 (스킬이 엮이는 방식)

```
1. git fetch origin dev
   git switch -c <branch> origin/dev ← 최신 dev에서 작업 브랜치 생성
   /maymust:spec-flow          ← 제품 개발 전 기준 확인, 개발 후 같은 저장소에서 명세 갱신
   /maymust:qa-design          ← (필요할 때) 기능명세와 인수 조건별 테스트 설계
   /maymust:how · /maymust:why ← (필요할 때) 코드 동작과 설계 이유 조사
   (작업 진행)
   /maymust:commit [wip]       ← 중간 커밋 (방향을 바꾼 판단은 본문에 이유를)
   /maymust:benchmark-checklist ← (성능 수치를 다룰 때) 측정 검증
   ...
2. /maymust:blast-radius       ← (영향이 넓은 변경) 영향 범위 점검과 안전 근거 증명
3. /maymust:pull-request       ← 제품 동작 변경 시 명세 영향 확인 후 근거와 검증 결과를 담아 PR 생성 (UI 증거 미완료 시 draft)
4. /maymust:self-review        ← (/clear 후 권장) PR의 의도와 구현 리뷰
5. /maymust:codex-review <PR>  ← 독립 리뷰·수정 루프, 현재 head에 통과 마커 생성
6. (동료 리뷰 — 사람)
7. /maymust:merge              ← 현재 head 리뷰 마커 + 팀 게이트 확인 후 squash(통합 PR은 merge commit) + 정리
8. (릴리스) dev → main PR      ← /maymust:pull-request(base main) → /maymust:merge(merge commit, dev 보존) → 팀원 업데이트
```

단계별 설명은 [매뉴얼 4장](docs/MANUAL.md#4-일하는-흐름)에 있습니다. 기능을 어떻게 검증할지 정할 때는 [기능명세와 테스트 설계](docs/MANUAL.md#49-기능명세와-테스트-설계)를, 제보를 처리할 때는 [QA 카드 등록과 갱신](docs/MANUAL.md#48-qa-카드-등록과-갱신)을 참고하세요.

## 업데이트

새 버전은 `main`에 릴리스된 뒤에 받을 수 있습니다. 릴리스 후 각 PC에서 다음을 실행하고 새 세션을 시작합니다.

**Claude Code (CLI · Desktop Code 탭)**: `marketplace update`는 마켓플레이스 사본만 갱신하므로 `plugin update`까지 실행해야 설치 버전이 올라갑니다.

```bash
claude plugin marketplace update maymust-ai-dev-playbook
claude plugin update maymust@maymust-ai-dev-playbook
```

**Codex**:

```bash
codex plugin marketplace upgrade maymust-ai-dev-playbook
codex plugin add maymust@maymust-ai-dev-playbook
```

릴리스 절차는 [매뉴얼 7장](docs/MANUAL.md#7-릴리즈-관리자), 업데이트가 반영되지 않을 때의 점검 순서는 [매뉴얼 8장](docs/MANUAL.md#8-문제-해결)에 있습니다.

## 개발

스킬을 고치거나 추가하는 방법, 로컬 시험, 검증 명령, 외부 자료를 들여오는 규칙은 [매뉴얼 9장](docs/MANUAL.md#9-플레이북-개발)에 있습니다. 변경은 브랜치 → PR → 리뷰 → **squash merge**(자체 스킬을 써서 도그푸딩)로 `dev`에 반영하고, 배포는 `dev` → `main` 릴리스 PR로 합니다.
