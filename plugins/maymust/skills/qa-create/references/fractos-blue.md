# Fractos Blue QA

Notion에서 `Fractos Blue QA` DB를 검색한다. 공용 `QA` 팀스페이스 홈(`QA` 페이지) 아래의 인라인 DB인지, 데이터 소스 이름이 `Fractos Blue QA`인지 확인한다. `QA 항목`, `진행 상태`, `유형`, `발견 버전`, `수정 버전`, `검증 버전` 속성을 대조한다. 사용자가 DB 링크를 제공하면 그 링크가 가리키는 데이터 소스 ID를 이 설정으로 확인한 ID와 비교한다. 카드 생성 시에는 이 데이터 소스의 기본 QA 템플릿(현재 이름 `QA 카드`)을 확인한다. 이름이 바뀌었다면 필수 본문 섹션을 갖춘 QA용 템플릿인지 확인하고 적용한다.

이 설정은 Fractos Blue로 확인된 제보나 사용자가 지정한 Fractos Blue QA 작업에 적용한다. `MayMustAI/platform-core`와 `MayMustAI/fractos-module`은 Blue 관련 작업의 단서가 될 수 있다. 실제 제품과 카드의 작업 관련성은 [제품별 QA 대상 확인](projects.md)에 따라 확인한다. 공개 저장소에서는 팀 내부 카드의 URL을 PR 본문에 넣기 전에 공유 범위를 확인한다.
