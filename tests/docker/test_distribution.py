"""Checks for the Docker setup that is zipped and handed in (src/docker/)."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from teacher_locations import MAX_AUDIO_BYTES
from utils.ocr import MAX_PHOTO_BYTES

ROOT = Path(__file__).resolve().parents[2]
NGINX = (ROOT / "src/frontend/nginx.conf").read_text()


def compose_services(*files):
    env = {**os.environ, "POSTGRES_PASSWORD": "test"}
    args = ["docker", "compose", "--project-directory", str(ROOT)]
    for name in files:
        args += ["-f", str(ROOT / name)]
    result = subprocess.run([*args, "config", "--format", "json"], env=env, capture_output=True, text=True, check=True)
    return json.loads(result.stdout)["services"]


needs_docker = pytest.mark.skipif(shutil.which("docker") is None, reason="Docker CLI is not installed")


def test_nginx_forwards_api_requests_to_the_backend_service():
    api = re.search(r"location /api/ \{(.*?)\}", NGINX, re.S).group(1)
    assert "proxy_pass http://backend:8000;" in api
    assert "return 503" not in api


def test_nginx_lets_the_backend_reject_large_uploads_itself():
    megabytes = int(re.search(r"client_max_body_size (\d+)m;", NGINX).group(1))
    assert megabytes * 1024 * 1024 > max(MAX_PHOTO_BYTES, MAX_AUDIO_BYTES)


@needs_docker
def test_distribution_runs_named_images_with_the_production_frontend():
    services = compose_services("compose.yaml", "src/docker/compose.dist.yaml")
    assert services["backend"]["image"] == "lost-in-translation-backend:1.0"
    assert services["frontend"]["image"] == "lost-in-translation-frontend:1.0"
    assert services["frontend"]["build"]["target"] == "production"
    assert [(p["published"], p["target"]) for p in services["frontend"]["ports"]] == [("5173", 80)]
    assert not services["frontend"].get("volumes")


@needs_docker
def test_developer_setup_without_the_distribution_file_is_unchanged():
    frontend = compose_services("compose.yaml")["frontend"]
    assert frontend["build"]["target"] == "development"
    assert "image" not in frontend
    assert frontend["volumes"]
