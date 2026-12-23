"""Exercise the v2 reader's distinction between API operations, prose and sensitive data."""

from pathlib import Path
import runpy
import tempfile
import unittest


READER = Path(__file__).resolve().parents[2] / "plugins/maymust/skills/spec-flow/scripts/spec_v2.py"
ProductDocs = runpy.run_path(str(READER))["ProductDocs"]


class SpecSafetyTests(unittest.TestCase):
    def read(self, body, kind="API"):
        with tempfile.TemporaryDirectory() as tmp:
            docs = ProductDocs(Path(tmp))
            relative = Path("api" if kind == "API" else "modules") / "auth.md"
            path = docs.root / relative
            path.parent.mkdir()
            code = kind + "-AUTH"
            path.write_text(f"# {code} 인증\n{body}", encoding="utf-8")
            docs.register(code, kind)
            docs.document(code, "인증", relative)
            return docs.operations

    def test_registered_operation_paths(self):
        for request in (
            "GET /users/{id}", "GET /users/me", "PATCH /users/:id/roles", "POST /users/search",
            "PUT /users/me/roles", "DELETE /users/{userId}/roles/:roleId", "GET /home/summary",
            "OPTIONS /home/dashboard", "HEAD /home/:teamId/activity",
            "GET /organizations/{orgId}/users/{userId}", "GET /organizations/:orgId/users/:userId",
            "GET /organizations/{orgId}/home/summary", "GET /users/{id}/loginHistory",
            "GET /users/me/2fa", "GET /users/{user-id}",
        ):
            with self.subTest(request=request):
                operations = self.read(f"  ##  API-AUTH-001 {request}\r\n동작")
                self.assertEqual(operations, {"API-AUTH-001": "API-AUTH"})

    def test_prose_and_existing_inline_paths(self):
        self.read("## API-AUTH-001 GET /auth\nBearer 토큰이 없으면 401을 반환한다\n"
                  "Bearer 토큰을 Authorization 헤더로 보낸다\nBearer 토큰 또는 httpOnly 쿠키로 인증한다\n"
                  "| 인증 | Bearer 토큰 | 필수 |\nBearer 인증은 JWT 형태로 HTTP API 요청에 쓴다")
        self.read("## API-AUTH-001 GET /auth\n`Bearer 토큰`\nBearer 토큰(JWT)\ndata: 응답 본문\nfile: 첨부 파일")
        self.read("## API-AUTH-001 GET /auth\nmetadata: 설명\nprofile: 표시 정보\nBearer 토큰으로 인증한다\n"
                  "Bearer 설명\nGET /users/:id\nPATCH /users/:id/access")

    def test_protocol_terms_in_markdown(self):
        for description in (
            "Bearer 토큰을 `Authorization` 헤더로 보낸다", "Bearer 토큰이 없으면 `401`을 반환한다",
            "Bearer 토큰이 없으면 401,403을 반환한다", 'Bearer 토큰을 "Authorization" 헤더로 보낸다',
            "Bearer 응답은 ‘401’ 또는 “403”이다",
            "Bearer 응답은 401·403이다", "Bearer 응답은 401/403이다",
        ):
            with self.subTest(description=description):
                self.read("## API-AUTH-001 GET /auth\n" + description)

    def test_an_operation_like_heading_outside_an_api_document_is_not_exempt(self):
        with self.assertRaises(ValueError):
            self.read("## API-AUTH-001 GET /users/me\n동작", "MODULE")

    def test_operation_headings_still_reject_private_paths_and_secrets(self):
        for path in (
            "/Users/example/private", "/users/example/private", "/home/example/private", "/etc/passwd", "/private/tmp",
            "/users/:id/../private", "/users/:id./..", "/home/./summary", "/users/me//roles", "/users/me/ghp_1234567890",
            "/private/{orgId}/users/{id}", "/org/{id}/../users/{id}", "/org/{id}/Users/example/private",
        ):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.read(f"## API-AUTH-001 GET {path}\n동작")

    def test_body_still_rejects_private_paths_credentials_and_uris(self):
        for value in (
            "/Users/example/private", "GET /users/example/private", "GET /users/me", "GET /home/summary",
            "Bearer abc123", "Bearer 설명123", "Bearer 설명 token=example", "Authorization: Bearer 설명",
            "Bearer 토큰 abc123xyz", "Bearer 토큰 a1b2c3d4e5f6g7h8", "Bearer 토큰(JWT) abc123",
            "Bearer 토큰(JWT) 값 abc123xyz", "Bearer 토큰 값 abc123xyz", "Bearer 토큰. abc123xyz",
            "Bearer 토큰이 없으면 401을 반환한다 abc123xyz", "Bearer 토큰 4012", "Bearer 토큰 600",
            "Bearer 토큰 APIKey123", "Bearer 토큰 APIJWT", "| 인증 | Bearer 토큰 | abc123xyz |",
            "Bearer 토큰 `abc123xyz`", "Bearer 토큰 `401` abc123xyz", "Bearer 토큰 `4012`",
            'Bearer 토큰 "Authorization" xyz123', "Bearer 토큰 401,403abc",
            "Bearer 토큰 `401`555", "Bearer 토큰 401/403abc", "Bearer 토큰 JWT.abc",
            "file: /tmp/example", "data: text/plain,example", "메모}/users/example",
            "password: 8자 이상", "token`: example", "metadata: data:text/plain,example", "profile: FILE:///path",
            "javascript:void(0)", "https://example.invalid", "data:text/plain,example", "file:///tmp/example",
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.read(f"## API-AUTH-001 GET /auth\n{value}")
