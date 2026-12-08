"""Render the gettex opt-in with Compose using synthetic settings and no running stack."""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

DOCKER_DIR = Path(__file__).resolve().parents[3] / "docker"
GENERAL = "TRADING_WORKSPACE_MARKET_DATA__REFRESH__AUTO_CONFIGURE"
GETTEX = GENERAL + "_GETTEX"


@pytest.mark.parametrize(("general", "gettex"), [("false", "true"), ("true", "false")])
def test_gettex_setup_overlay_changes_only_its_own_setting(tmp_path, general, gettex):
    if shutil.which("docker"):
        compose = ["docker", "compose"]
    elif shutil.which("docker-compose"):
        compose = ["docker-compose"]
    else:
        pytest.skip("Docker Compose is required to render the deployment configuration")
    config = tmp_path / "synthetic.env"
    config.write_text(
        "POSTGRES_DB=test\nPOSTGRES_USER=test\nPOSTGRES_PASSWORD=test\n"
        f"{GENERAL}={general}\n{GETTEX}={gettex}\n"
    )

    def render(*extra_files):
        output = subprocess.check_output(
            [
                *compose,
                "--env-file",
                str(config),
                "-f",
                str(DOCKER_DIR / "compose.yml"),
                *extra_files,
                "config",
                "--format",
                "json",
            ],
            cwd=tmp_path,
            env={"PATH": os.environ["PATH"]},
        )
        return json.loads(output)

    original = render()
    configured = render("-f", str(DOCKER_DIR / "compose.gettex-setup.yml"))
    backend = configured["services"]["backend"]["environment"]
    assert backend[GENERAL] == general
    assert backend.pop(GETTEX) == gettex
    assert configured == original
