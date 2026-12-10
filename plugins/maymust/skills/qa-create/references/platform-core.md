# Platform Core QA

Notion에서 `Platform core QA` 페이지를 찾고, 그 아래에서 목록과 상태 보드가 연결된 `QA` 데이터 소스를 확인한다. `QA 항목`, `진행 상태`, `유형`, `발견 버전`, `수정 버전`, `검증 버전` 속성을 대조해 데이터 소스를 식별한다. 사용자가 이미 DB를 알려줬으면 해당 링크에서 같은 정보를 확인한다. 카드 생성 시에는 이 데이터 소스의 현재 기본 QA 템플릿(현재 이름 `QA 카드`)을 확인한다. 이름이 바뀌었다면 필수 본문 섹션을 갖춘 QA용 템플릿인지 확인하고 적용한다.

이 설정은 Fractos Blue로 확인된 제보나 사용자가 지정한 Platform Core QA 작업에 적용한다. `MayMustAI/platform-core`와 `MayMustAI/fractos-module`은 Blue 관련 작업의 단서가 될 수 있다. 실제 제품과 카드의 작업 관련성은 [제품별 QA 대상 확인](projects.md)에 따라 확인한다. 공개 저장소에서는 팀 내부 카드의 URL을 PR 본문에 넣기 전에 공유 범위를 확인한다.
