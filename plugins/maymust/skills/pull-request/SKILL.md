---
name: pull-request
description: MayMust 팀 컨벤션으로 Pull Request를 생성. 브랜치 변경 규모를 분석해 PR 제목(=`/commit` 규약 그대로)과 듀얼 오디언스(사람+AI 리뷰어) 최적화 본문을 제안하고, 5단계 루프를 대화형으로 확인한 뒤 `gh pr create` 로 실행. "PR 올려줘", "풀리퀘 만들어줘", "/pull-request" 호출 시 사용.
---

# `/pull-request` — 팀 공용 PR 생성 스킬

> PR 본문은 **사람 리뷰어가 30초 스캔** + **동료의 AI 리뷰어가 claim 검증** 을 동시에 잘 하도록 설계한다.

## 핵심 원칙

- **PR 제목 = `/commit` 제목 규약 그대로** — 최종 머지 제목은 `/maymust:merge`가 명사형으로 정규화하고 현재 PR 번호를 붙임
- **PR 본문은 짧고 구조 고정** — 깊은 기술 디테일은 각 커밋 본문에, PR 본문은 "게이트 통과 증거" + "리뷰 유도 prompt"
- **베이스 브랜치 기본 `dev`** (main 머지는 릴리즈 PR 만)
- **diff 범위 = 브랜치 전체 (`<base>..HEAD`)** — 마지막 커밋·`HEAD~1`·최근 N개만 보고 PR 작성 절대 금지. PR 본문은 브랜치가 base 에서 분기한 뒤의 **모든** 변경을 커버. 5개 커밋이든 50개 커밋이든 전부 읽고 통합 서술한다
- **5단계 루프 체크는 대화형 확인** — 임의 `[x]` 금지. 안 한 건 `[ ]` + 사유

## 왜 이 본문 구조인가

| 사람 리뷰어 | AI 리뷰어 |
| --- | --- |
| 30초 스캔으로 스코프 파악 | 명시된 의도·불변식 기준으로 코드 검증 |
| 어디 집중할지 안내 필요 | Out of scope 표시가 있어야 false-positive 방지 |
| 스크린샷·Before/After | Design decision 의 이유가 코드로 뒷받침되는지 체크 |

→ PR 본문의 각 섹션 ≈ "AI 에게 던지는 claim". 사람은 claim 이 전략적으로 말이 되는지, AI 는 claim 이 코드로 성립하는지.

## 제목 컨벤션 — `/commit` 과 동일

```
<type>(<scope>): <한글 설명>
```

- 타입·스코프·언어 규약은 [commit 스킬](../commit/SKILL.md) 참조
- **`(#N)` 수동 추가 금지** — PR 제목에는 번호를 넣지 않는다. `/maymust:merge`가 최종 머지 제목에 현재 PR 번호를 붙인다
- 여러 커밋을 묶은 PR 이면, **대표가 될 제목** 하나를 추출 (보통 가장 큰 feat/fix)

## 본문 구조 (규모에 따라 차등 적용)

### 규모 기준

| 규모 | 기준 | 섹션 |
| --- | --- | --- |
| **소형** | <100 LOC · 1–2 파일 · 버그픽스 한 방 | Why + What changed + Self-verification |
| **중형** | 그 중간 | 소형 + Review focus |
| **대형** | >500 LOC · 여러 모듈 · 리팩터·마이그레이션 | 전체 섹션 |

스킬이 `git diff --stat base...HEAD` 로 규모 판단 → 구조 제안 → 사용자 조정.

### 섹션 템플릿 (전체)

```markdown
<상단 배지: 🚨 Breaking change / ⚠️ Migration / 🔒 Security — 해당 시만>

## Why
<1 문단: 문제 → 해결 → 결과. "이전에는 X, 이제 Y" 패턴 권장>

## What changed
- Backend: <1줄 요약>
- Frontend: <1줄 요약>
- Infra: <1줄 요약>

## Design decisions
- <선택 A (vs 고려한 B)>: <이유> · 근거: <커밋 SHA / `file:line` / 실행한 명령과 결과, 없으면 `근거 없음`> — 리뷰어는 이 이유가 성립하는지 체크
- 불변식: <지켜야 할 규칙. 예: "cache key 에 regionID 필수">
- 안전 근거: <변경이 안전한 이유가 되는 사실> (확신 단계: <위치 / 불가능 증명 / 실행 / 재현>) — `/maymust:blast-radius`를 실행한 경우
- 정정: <리뷰 중 뒤집힌 판단 — 바꾼 이유 · 근거> — 해당 시만

## Review focus
- 🔍 주로 봐주세요: <위험 지점 / 설계 판단 지점 — 파일·함수 단위>
- ⏭️ 기계적 변경 (skip OK): <rename / fixture / 일괄 replace>

## Screenshots (UI 변경 시 필수)
| Before | After |
| --- | --- |
| <이미지> | <이미지> |

## Out of scope / Follow-up
- <의도적으로 이 PR 에서 제외한 것 — AI 가 "빠졌다" 고 잘못 지적하지 않게>
- Follow-up PR: <있으면 링크/계획>

## Self-verification (5단계 루프)
- [x] 1. 직접 테스트 — <어떤 시나리오 눌렀는지>
- [x] 2. 세션 초기화 셀프 리뷰 — <무엇을 찾아 고쳤는지>
- [x] 3. 다른 LLM PR 리뷰 — <모델명> · <피드백 요지>
- [x] 4. 피드백 선별 — 수용 N, 거절 N (<거절 이유>)
- [x] 5. Playwright — <테스트 파일 경로> 또는 N/A (<사유: 백엔드 전용 등>)
```

### 소형 템플릿

```markdown
## Why
<1 문단>

## What changed
<1–2줄 요약>

## Self-verification
- [x] 1. 직접 테스트 — ...
- [x] 2. 셀프 리뷰 — ...
- [x] 3. LLM 리뷰 — <모델> · <요지>
- [ ] 4. 피드백 없었음
- [x] 5. N/A — <사유>
```

### Design decisions 근거 규칙

- 판단마다 근거를 같은 줄에 포인터로 붙인다: 커밋 SHA, PR 번호, `file:line`, 실행한 명령과 결과, 로그·스크린샷 경로. 설명 문단으로 대신하지 않는다
- 근거가 없으면 `근거 없음`이라고 쓴다. 리뷰어가 직접 확인해야 할 판단이 드러난다
- 리뷰를 거치며 판단이 뒤집히면 원래 줄을 지우지 않고 바로 아래에 `정정:` 줄을 더해 바꾼 이유와 근거를 적는다
- 이 섹션은 squash 본문에 남는다. 나중에 `/maymust:why`가 "왜 이렇게 만들었나"를 조사할 때 읽는 기록이다

## 상단 배지 기준

| 배지 | 언제 |
| --- | --- |
| 🚨 **Breaking change** | 기존 API·스키마·config 계약이 깨짐. 소비자 측 변경 필요 |
| ⚠️ **Migration** | DB 마이그레이션, 데이터 백필, 배포 순서 주의 필요 |
| 🔒 **Security** | 인증·권한·시크릿 취급·외부 입력 검증 관련 변경 |

해당 없으면 배지 생략.

## 워크플로우

1. **브랜치 · 푸시 상태 확인**
   - `git rev-parse --abbrev-ref HEAD` — 현 브랜치
   - `git status` — uncommitted 있으면 커밋 먼저 유도
   - upstream 존재를 먼저 확인한다. upstream이 없으면 저장소와 브랜치를 검증한 원격에 `git push -u <head-remote> HEAD:<branch>`로 최초 push한다. upstream이 있으면 `git rev-list @{u}..HEAD`로 미푸시 커밋을 확인한다. 명령 실패를 미푸시 커밋 없음으로 취급하지 않는다
2. **베이스 브랜치 결정** — 기본 `dev`. 사용자가 명시하면 변경
   - 확인된 원격의 base ref를 fetch하고 그 ref로 전체 log/diff를 읽는다. 로컬 base가 오래됐으면 그대로 비교하지 않는다
3. **브랜치 전체 변경 파악** (필수)
   - `git log <base>..HEAD --oneline` — 브랜치에 쌓인 모든 커밋 파악
   - `git diff --stat <base>...HEAD` — 파일 수·LOC·모듈 범위 (규모 결정: 소형/중형/대형)
   - `git diff <base>...HEAD` — **실제 diff 내용 정독**. stat 만 읽고 PR 작성 금지. 단, 초대형(>2000 LOC)은 파일 그룹별로 나눠 읽되 전체를 커버할 것
   - **기능명세 영향** — 제품 동작·화면 흐름·권한·API·데이터 규칙이 바뀌면 QA 표식과 무관하게 [qa-design의 변경 영향 점검](../qa-design/references/impact.md)을 읽기 전용으로 실행한다. 단순 정리·동작 불변이면 생략한다. 명세 누락·재검증 후보와 확인 한계는 대화에서만 알린다. 이 점검으로 카드 검색·연결 승인·제안·PR 본문 변경을 시작하거나 PR을 보류하지 않는다.
4. **제목 초안**
   - 단일 의미면 해당 커밋 제목 그대로 사용, 여러 커밋이면 **브랜치 전체**를 대표하는 feat/fix 추출
   - "이 PR 이 dev 에 머지되면 git log 에 뭐라고 남길지" 기준으로 결정한다. QA 브랜치 접두어나 카드 유형이 있더라도 제목 타입은 실제 diff를 기준으로 정한다.
5. **배지 판단** — diff 에서 API 시그니처 변경·migration 파일·auth 코드 변경 감지 시 제안
6. **본문 초안 작성** — 규모별 템플릿
   - 브랜치에 제품 명세 변경이 있으면 `What changed`에 실제 변경한 기능 ID·조건과 문서 경로를, `Self-verification`에는 확인한 근거를 적는다. 담당자가 판단할 내용은 `Review focus`에 적고 소형 PR이면 `What changed`에 함께 적는다. PR 준비 중 제품 파일을 자동 수정하지 않는다.
   - **QA 카드 연결** — 브랜치명이 `qa/fix/` 또는 `qa/feat/`로 시작하거나, 이 PR에 새로 들어가는 커밋에 `QA: true` 트레일러가 있거나, 사용자가 이 PR에 QA 카드를 연결해 달라고 요청한 경우에만 [qa-sync](../qa-sync/SKILL.md)에서 제품을 확인한다. Must Helpdesk 등 HelpDev 연동 대상은 이 절차의 QA 검색·링크·Notion 갱신을 모두 건너뛴다. Notion 제품만 관련 카드 찾기를 이어간다.
   - 커밋 표식은 `git log --no-merges --format='%(trailers:key=QA,valueonly,unfold)' <base>..HEAD`에서 값이 `true`인 줄로 확인한다. 표식이나 직접 연결 요청이 없으면 QA DB를 조회하지 않는다. 브랜치명·커밋 본문에 일반 단어로 적힌 `qa`나 테스트 섹션은 표식으로 취급하지 않는다.
   - 확인한 카드를 재사용하거나 증상과 재현 조건을 대조해 카드를 찾고, 확인한 링크를 본문의 `QA 카드` 항목에 넣는다.
   - QA 링크도 최종 프리뷰에 포함한다. PR 독자가 볼 수 있는 공유 범위를 확인하고, 카드 본문이나 내부 증거는 복사하지 않는다.
7. **5단계 루프 대화형 확인**
   - 각 단계별로 물음:
     - "1. 직접 테스트 — 어떤 시나리오 눌러보셨나요?"
     - "2. 세션 초기화 후 셀프 리뷰 — 결과는?"
     - "3. 다른 LLM 으로 PR 리뷰 — 어느 모델, 뭐라고 하던가요?"
     - "4. 받은 피드백 중 수용 / 거절 갯수, 거절 이유는?"
     - "5. Playwright 테스트 — 경로 또는 N/A 사유?"
   - 답 없는 단계는 **`[ ]` + "미수행: <이유>"** 로 기록. 절대 `[x]` 로 가짜 통과 처리 금지
8. **Design decisions 근거 확인** — 판단마다 근거 포인터가 붙었는지 본다. diff·커밋·대화에서 찾지 못하면 사용자에게 묻고, 그래도 없으면 `근거 없음`으로 적는다
9. **Review focus · Out of scope 확인** — 중대형이면 사용자가 직접 채워야 의미 있음. 스킬이 후보를 diff 에서 추천
   - 공용 함수·데이터 형식·설정·여러 모듈을 바꾸는 변경이면 PR 생성 전에 `/maymust:blast-radius` 실행을 제안한다. 안전 근거와 확신 단계는 `## Design decisions`에, 확인된 위험은 `## Review focus`에 옮기고, 비공개 정보는 옮기지 않는다
   - 성능 수치를 본문에 쓰면 `/maymust:benchmark-checklist`로 먼저 검증하고, 대표 수치 하나(단위, 전후, 실행 횟수)만 쓴다
10. **스크린샷 확인** — UI 변경 감지 시 "Before/After 스크린샷 붙여주세요" 유도. 없으면 `Screenshots` 섹션에 TODO 남김
11. **최종 본문 프리뷰 → 사용자 승인**
   - Notion QA 카드가 확인되면 PR 등록 뒤 Notion에 남길 이력과, 현재 상태 및 PR의 역할에 따라 적용할 상태 변경이 있으면 그 변경을 미리보기에 표시한다. [기존 카드 갱신 보호](../qa-sync/references/notion-workflow.md#기존-카드-갱신-보호)에 따라 카드마다 이 시점의 승인 기준과 변경안을 고정하고 갱신을 함께 승인받을 수 있다.
12. **draft / ready 확인**
13. **실행**: `gh pr create --base <base> --head <branch> --title "..." --body "$(cat <<'EOF' ... EOF)"` (draft 시 `--draft`)
14. **QA 상태 및 등록 이력** — Notion 카드 갱신이 승인됐으면 PR이 실제로 열린 것을 확인하고 [qa-sync 갱신 절차](../qa-sync/SKILL.md#확인한-근거-반영)의 PR 등록 단계에 따라 기존 카드 갱신 보호를 적용한다. Notion 기록이 보류되거나 실패하면 PR을 유지하고 결과를 보고한다.
15. **결과 보고** — PR URL · 번호와 QA 기록 결과

## 금지 사항

- ❌ **마지막 커밋 · `HEAD~1` · 최근 N개 커밋만 보고 PR 작성** — 반드시 `<base>..HEAD` 전체 범위 읽을 것
- ❌ **`git diff --stat` 만 보고 본문 작성** — stat 은 규모 판단용, 본문은 실제 `git diff <base>...HEAD` 내용 기반으로 써야 함
- ❌ 5단계 체크박스를 확인 없이 `[x]` 로 찍기 — 게이트 무력화
- ❌ `Co-Authored-By` 추가 (글로벌 정책)
- ❌ 제목에 `(#N)` 수동 첨부
- ❌ 베이스를 `main` 으로 (릴리즈 PR 이라고 명시된 경우만 예외)
- ❌ Design decisions 에 근거 없이 판단만 쓰기 (근거가 없으면 `근거 없음`)
- ❌ "변경사항을 모두 diff 에서 열거" — PR 본문을 diff 재탕으로 만들면 AI·사람 둘 다 못 읽음
- ❌ UI 변경에 스크린샷 없이 ready 로 올리기

## 예시

### 소형 — 버그픽스 한 방

**제목**: `fix(health): /healthz 에서 tenant-scoped DB pool 체크 제거`

**본문**:

```markdown
## Why
배포 후 /healthz 가 503 으로 떨어지던 문제. tenant 격리 리팩터 과정에서
handleHealth 가 `a.dbPoolFor(r.Context())` 를 호출하는데 /healthz 는
tenant-whitelist 경로라 ctx 에 tenant 가 없음 → nil → 503.

process liveness 관점에서 /healthz 는 tenant 무관해야 함. per-tenant
준비도는 필요 시 `/api/tenants/<id>/health` 로 분리.

## What changed
- [main.go] handleHealth 에서 dbPoolFor 호출 제거, static 200 응답

## Self-verification
- [x] 1. 직접 테스트 — `curl /healthz` → 200
- [x] 2. 셀프 리뷰 — /healthz 외 tenant-whitelist 경로에 dbPoolFor 호출 없는지 확인
- [ ] 3. LLM 리뷰 — 건너뜀 (1파일 1함수 트리비얼)
- [ ] 4. 피드백 없음
- [x] 5. N/A — 백엔드 핸들러
```

### 대형 — 리팩터 + 신규 기능

**제목**: `feat(tenant): 테넌트별 DB/Cache 관리 + 실시간 알림 센터 + 빈 테넌트 UI 가드`

**본문**:

```markdown
⚠️ Migration — .env 의 DB_URL/CACHE_URL 을 Settings UI 로 이전

## Why
인증만 테넌트별이었고 DB/Cache 는 프로세스 전역 싱글톤이었던 비대칭 해소.
테넌트가 격리 경계가 되어 모든 인프라 엔드포인트가 테넌트마다 독립됨.
병행해서 실시간 알림 센터를 추가해 페이지 새로고침 없이 새 알림 확인 가능.

## What changed
- Backend: tenantRuntime 단일 구조체 · tenantRuntimeRegistry · dbConfig_validator
  · notify_service SSE 채널 · audit_service tenant-aware
- Frontend: apiFetch ?tenant 자동 주입 · Settings DB/Cache 탭 · NotifyCenter
  · TenantCapabilityGuard
- Infra: notifications 테이블 마이그레이션 · .env 축소

## Design decisions
- **tenantRuntime 단일 struct** (vs 3 parallel map): clone/sync 경로 줄이고 atomic
  교체 쉬움 · 근거: `tenant_runtime.go:88` 의 단일 swap
  → 리뷰어는 applyTenantSettings 의 swap 지점이 lock-free 인지 체크
- **알림 키 = (tenant_id, user_id) 페어**: user_id 단독은 cross-tenant 충돌 가능
  · 근거: `go test ./notify -run TestCrossTenantKey` 가 user_id 단독 키에서 실패
  → 리뷰어는 모든 notify 조회 경로에서 tenant_id 가 포함되는지 체크
- **불변식**: response mask · in-memory clone · response shape 세 경로 모두 구조체
  필드 동기화 필요. 하나라도 누락되면 round-trip 에서 필드 소실

## Review focus
- 🔍 주로: tenantRuntime 의 lock 정책 · dbPool.Close 순서 · middleware_tenant
  의 화이트리스트 경로 · SSE 스트림 재연결 로직
- ⏭️ Skip OK: 57개 apiFetch 호출부의 기계적 시그니처 유지 · i18n 키 추가 · mock 핸들러

## Screenshots
| Before | After |
| --- | --- |
| Settings 에 DB 탭 없음 | DB · Cache 2 탭 + Primary 배지 |
| 새 알림 새로고침 필요 | NotifyCenter + 실시간 unread 배지 |

## Out of scope / Follow-up
- 각 서비스 메서드를 `rt *tenantRuntime` 인자로 변경 — 기계적 migration PR 로 분리
- 모든 cache/inflight key 에 tenant_id 포함 — 위와 동일 PR 에서
- SSE 서버 수평 확장 (Redis PubSub) 은 v2
- 모바일 푸시 알림은 POC 단계

## Self-verification
- [x] 1. 직접 테스트 — tenant A/B 추가·삭제·primary 전환 · NotifyCenter · 빈 테넌트 가드
- [x] 2. 셀프 리뷰 — 리뷰에서 3개 P0/P1 발견·수정 (별도 커밋)
- [x] 3. LLM 리뷰 — codex · round-trip + 런타임 격리 + 캐시 격리 블로커 지적
- [x] 4. 피드백 선별 — 3개 전부 수용
- [ ] 5. Playwright — 미작성, 이후 PR 에서 추가. 수동 검증 증거는 1번에 기록
```
