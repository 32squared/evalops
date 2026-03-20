from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.main import app


class ProjectApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_create_project_ignores_hidden_project_id_field(self) -> None:
        response = self.client.post(
            "/api/v1/projects",
            json={
                "project_id": "",
                "name": "프로젝트 등록 테스트",
                "description": "hidden field tolerance",
                "domain_pack": "wellness_ko",
                "tags": ["demo"],
            },
        )

        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(payload["name"], "프로젝트 등록 테스트")
        self.assertTrue(payload["project_id"].startswith("PRJ-"))


if __name__ == "__main__":
    unittest.main()
