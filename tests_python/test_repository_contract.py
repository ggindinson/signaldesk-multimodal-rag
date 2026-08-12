from pathlib import Path


ROOT = Path(__file__).parents[1]


def test_container_and_ci_contracts_are_present() -> None:
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    workflow = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")

    assert "USER app" in dockerfile
    assert "HEALTHCHECK" in dockerfile
    assert "qdrant/qdrant" in compose
    assert "condition: service_healthy" in compose
    assert "python -m pytest" in workflow
    assert "node --test" in workflow


def test_public_documentation_is_honest_and_runnable() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    architecture = (ROOT / "docs/architecture.md").read_text(encoding="utf-8")
    api = (ROOT / "docs/api.md").read_text(encoding="utf-8")

    assert "uvicorn app.api:app" in readme
    assert "What is real" in readme
    assert "What is not implemented" in readme
    assert "Qdrant" in architecture
    assert "PostgreSQL" in architecture
    assert "POST /api/sources" in api
    assert "POST /api/query" in api


def test_generated_python_cache_is_ignored() -> None:
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")

    assert "__pycache__/" in gitignore
    assert ".pytest_cache/" in gitignore
    assert ".venv/" in gitignore
