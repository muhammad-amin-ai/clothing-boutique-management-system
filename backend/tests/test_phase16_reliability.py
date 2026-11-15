import shutil
import subprocess
from pathlib import Path

import pytest
from app.core.config import Settings
from pydantic import SecretStr, ValidationError

ROOT = Path(__file__).resolve().parents[2]
DEPLOY = ROOT / "deploy"


def production_settings(**overrides) -> Settings:
    values = {
        "app_env": "production",
        "debug": False,
        "jwt_secret": SecretStr("phase16-production-secret-012345678901234567890123"),
        "db_password": SecretStr("phase16-production-db-password"),
        "cors_origins": "https://boutique.example.com",
        "trusted_hosts": "boutique.example.com",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


def test_production_requires_https_and_explicit_hosts():
    with pytest.raises(ValidationError, match="Production CORS origins must use HTTPS"):
        production_settings(cors_origins="http://boutique.example.com")
    with pytest.raises(ValidationError, match="TRUSTED_HOSTS must contain explicit hostnames"):
        production_settings(trusted_hosts="*")


def test_production_rejects_placeholder_database_secret():
    with pytest.raises(ValidationError, match="DB_PASSWORD must be replaced"):
        production_settings(db_password=SecretStr("change-me"))


def test_deployment_scripts_pass_bash_syntax_check():
    if not shutil.which("bash"):
        pytest.skip("bash executable not found in PATH on this host")
    scripts = [DEPLOY / "deploy.sh", DEPLOY / "backup.sh", DEPLOY / "restore.sh"]
    result = subprocess.run(
        ["bash", "-n", *(str(script) for script in scripts)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


def test_production_compose_keeps_database_and_backend_internal():
    compose = (DEPLOY / "docker-compose.production.yml").read_text()
    assert '"3306:' not in compose
    assert '"8000:' not in compose
    assert '"127.0.0.1:8080:80"' in compose
    assert "DB_ROOT_PASSWORD" not in compose.split("  backend:", 1)[1].split("  frontend:", 1)[0]


def test_production_template_contains_no_real_runtime_values():
    template = (ROOT / ".env.production.example").read_text()
    assert "replace-with-a-long-random-secret" in template
    assert "replace-with-a-unique-database-password" in template
    assert "replace-with-a-different-unique-root-password" in template
    assert "APP_ENV=production" in template
    assert "DEBUG=false" in template
