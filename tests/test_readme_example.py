from pathlib import Path

from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_readme_search_example_does_not_reference_missing_symbols() -> None:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "RepositoryService" not in readme
    assert "PaymentService" not in readme
    assert "/api/v1/repositories/{repository_id}/search?q=" in readme


def test_readme_search_example_returns_results_for_this_repo(
    api_client: TestClient,
    monkeypatch,
) -> None:
    monkeypatch.setenv("CODEMIND_ALLOWED_LOCAL_ROOTS", f'["{REPO_ROOT.as_posix()}"]')

    create_resp = api_client.post(
        "/api/v1/repositories",
        json={
            "name": "codemind-self",
            "source_type": "local",
            "source": str(REPO_ROOT),
        },
    )
    assert create_resp.status_code == 201
    repo_id = create_resp.json()["id"]

    ingest_resp = api_client.post(
        f"/api/v1/repositories/{repo_id}/ingestions",
        json={"ref": "HEAD"},
    )
    assert ingest_resp.status_code in (200, 201, 202)

    search_resp = api_client.get(f"/api/v1/repositories/{repo_id}/search?q=retrieval")
    assert search_resp.status_code == 200
    payload = search_resp.json()
    assert payload["results"], "Expected non-empty search results for 'retrieval'"
    first = payload["results"][0]
    assert "path" in first
    assert "commit_hash" in first
    assert "start_line" in first
    assert "end_line" in first
