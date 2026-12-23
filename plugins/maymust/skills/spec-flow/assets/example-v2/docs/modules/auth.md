# MODULE-AUTH 로그인 처리

## 주요 소스

- web/Login.tsx의 LoginForm이 입력을 받고 오류나 업무 공간을 표시한다.
- src/auth/routes.ts의 login과 me가 요청을 받아 인증 모듈로 넘긴다.
- src/auth/session.ts의 startSession이 활성 상태를 확인하고 세션을 저장한다.

## 의존성과 변경 영향

계정 조회 및 세션 저장소에 의존한다. 실패 응답이 바뀌면 web/Login.tsx의 오류 표시와 tests/login.test.ts의 실패 응답 검증을 함께 확인한다.
