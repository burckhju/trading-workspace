"""Run the real launcher with disposable Git, sealed state and simulated Docker.

The migration helper is simulated here; the deployment CI also exercises the
launcher against the real helper, PostgreSQL, renderer and application containers.
"""

import fcntl
import hashlib
import json
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts/trading-workspace.sh"
GIT = shutil.which("git") or "git"


def command(*args: str, cwd: Path | None = None) -> str:
    return subprocess.check_output(args, cwd=cwd, text=True, stderr=subprocess.DEVNULL).strip()


SUPPORT = r"""
import hashlib, json, os, subprocess, sys
from pathlib import Path
work = Path(os.environ['TW_TEST_DIR'])
model = work / 'runtime.json'
real_git = os.environ['TW_TEST_GIT']
def git(root, *args):
    return subprocess.check_output([real_git, '-C', str(root), *args], text=True).strip()
def populate(state, root, rev, env, gettex=None, vontobel=None):
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    (state / 'release-root').write_text(str(root) + '\n')
    (state / 'revision').write_text(rev + '\n')
    (state / 'environment.env').write_bytes(env)
    provider_env = {}
    if gettex is not None:
        provider_env['TRADING_WORKSPACE_MARKET_DATA__REFRESH__AUTO_CONFIGURE_GETTEX'] = gettex
    if vontobel is not None:
        provider_env['TRADING_WORKSPACE_MARKET_DATA__VONTOBEL_MARKETS__ENABLED'] = vontobel
        provider_env['TRADING_WORKSPACE_MARKET_DATA__REFRESH__AUTO_CONFIGURE_VONTOBEL'] = vontobel
    overlay = {'services': {'backend': {'environment': provider_env}}} if provider_env else {}
    (state / 'preserve.json').write_text(json.dumps(overlay) + '\n')
    for service in ['backend', 'frontend', 'issuer-renderer']:
        (state / (service + '.image')).write_text('sha256:' + service + '-' + rev + '\n')
    (state / 'database-container').write_text('database-unchanged\n')
    files = ['revision', 'release-root', 'environment.env', 'preserve.json', 'backend.image',
             'frontend.image', 'issuer-renderer.image', 'database-container']
    (state / 'inputs.sha256').write_text(''.join(
        hashlib.sha256((state / p).read_bytes()).hexdigest() + '  ' + p + '\n' for p in files))
    (state / 'prepared').touch()
def activate(state):
    root = (state / 'release-root').read_text().strip()
    rev = (state / 'revision').read_text().strip()
    services = ['database', 'issuer-renderer', 'backend', 'frontend']
    overlay = json.loads((state / 'preserve.json').read_text())
    gettex = overlay.get('services', {}).get('backend', {}).get('environment', {}).get(
        'TRADING_WORKSPACE_MARKET_DATA__REFRESH__AUTO_CONFIGURE_GETTEX')
    vontobel = overlay.get('services', {}).get('backend', {}).get('environment', {}).get(
        'TRADING_WORKSPACE_MARKET_DATA__REFRESH__AUTO_CONFIGURE_VONTOBEL')
    model.write_text(json.dumps({'root':root, 'state':str(state), 'rev':rev, 'gettex':gettex,
        'vontobel': vontobel,
        'health': {s:'running healthy' for s in services}}))
    (state / 'deployed').touch()
def log(kind, args):
    with (work / 'calls.jsonl').open('a') as out:
        out.write(json.dumps([kind, *args]) + '\n')
"""

DOCKER = SUPPORT + r"""
args = sys.argv[1:]
log('docker', args)
data = json.loads(model.read_text())
if args == ['info']:
    sys.exit(1 if (work / 'daemon-off').exists() else 0)
elif args[0] == 'ps':
    print('\n'.join(data['health']))
elif args[:2] == ['inspect', '--format']:
    service = args[-1][len('trading-workspace-'):-2]
    template = args[2]
    if 'config_files' in template:
        root, state = data['root'], data['state']
        chain_key = 'database_chain' if service == 'database' else 'chain'
        print(data.get(chain_key, root + '/docker/compose.yml,' + root +
              '/docker/compose.issuer-monitoring.yml,' + state + '/preserve.json'))
    elif 'compose.service' in template: print(service)
    elif template == '{{.Image}}': print(data.get('image', 'sha256:' + service + '-' + data['rev']))
    elif template == '{{.Id}}': print(data.get('database_id', 'database-unchanged'))
    elif '.State.Status' in template: print(data['health'][service])
    elif 'AUTO_CONFIGURE_GETTEX=true' in template:
        print('true' if data.get('gettex') == 'true' else '')
    elif 'AUTO_CONFIGURE_VONTOBEL=true' in template:
        print('truetrue' if data.get('vontobel') == 'true' else '')
    else: raise AssertionError(args)
elif args[0] in ['start', 'stop']:
    names = args[1:] if args[0] == 'start' else args[3:]
    for name in names:
        service = name[len('trading-workspace-'):-2]
        data['health'][service] = 'running healthy' if args[0] == 'start' else 'exited unhealthy'
    model.write_text(json.dumps(data))
elif args[0] == 'exec':
    assert args[1] == 'trading-workspace-backend-1'
    if '/api/v1/market-data/refresh/status' in args[-1]:
        assert data.get('gettex') == 'true'
    elif 'm.refresh.auto_configure_vontobel' in args[-1]:
        assert data.get('vontobel') == 'true'
    else:
        assert '/health/ready' in args[-1]
    sys.exit(1 if (work / 'readiness-fails').exists() else 0)
elif args[0] == 'logs': print('Synthetic local backend log')
else: raise AssertionError(args)
"""

HELPER = SUPPORT + r"""
script, mode, *args = sys.argv[1:]
assert script.endswith('/scripts/migrate-legacy-issuer.sh'), sys.argv
root = Path(script).parent.parent
log('helper', [mode, *args])
if mode == 'compose':
    state = Path(args[0])
    assert git(root, 'status', '--porcelain', '--untracked-files=all') == ''
    assert git(root, 'rev-parse', 'HEAD') == (state / 'revision').read_text().strip()
    subprocess.run(['sha256sum', '--check', '--status', 'inputs.sha256'], cwd=state, check=True)
    if (work / 'config-drift').exists(): sys.exit(2)
    print('Synthetic preserved Compose status')
elif mode == 'prepare':
    config, state = map(Path, args[:2])
    assert args[2:] in ([], ['--enable-gettex'], ['--enable-vontobel'])
    runtime = json.loads(model.read_text())
    old = Path(runtime['state'])
    assert (config / 'docker/.env').read_bytes() == (old / 'environment.env').read_bytes()
    previous_compose = git(root, 'show', runtime['rev'] + ':docker/compose.yml')
    assert (config / 'docker/compose.yml').read_text().strip() == previous_compose
    if (work / 'fail-prepare').exists():
        state.mkdir(mode=0o700)
        (state / 'operation.log').write_text('Synthetic prepare failure')
        sys.exit(23)
    gettex = 'true' if '--enable-gettex' in args[2:] else runtime.get('gettex')
    vontobel = 'true' if '--enable-vontobel' in args[2:] else runtime.get('vontobel')
    populate(state, root, git(root, 'rev-parse', 'HEAD'),
             (config / 'docker/.env').read_bytes(), gettex, vontobel)
elif mode == 'apply':
    state = Path(args[0])
    assert (state / 'prepared').exists()
    activate(state)
else: raise AssertionError(mode)
"""


@dataclass
class Installation:
    work: Path
    app: Path
    control: Path
    state: Path
    launcher: Path
    revision: str
    env: dict[str, str]

    def run(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["/bin/bash", str(self.launcher), *args],
            env=self.env,
            capture_output=True,
            text=True,
            timeout=20,
        )

    def calls(self) -> list[list[str]]:
        path = self.work / "calls.jsonl"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def change_runtime(self, **changes: object) -> None:
        path = self.work / "runtime.json"
        data = json.loads(path.read_text())
        data.update(changes)
        path.write_text(json.dumps(data))

    def release(self, version: str, *, unknown_validator: bool = False) -> str:
        remote = self.work / "releases.git"
        worktree = self.work / f"release-source-{version}"
        command(GIT, "clone", "--shared", str(remote), str(worktree))
        command(GIT, "config", "user.name", "Fixture", cwd=worktree)
        command(GIT, "config", "user.email", "fixture@example.invalid", cwd=worktree)
        (worktree / "VERSION").write_text(version.removeprefix("v") + "\n")
        if unknown_validator:
            validator = worktree / "backend/app/tools/legacy_issuer_deployment.py"
            validator.write_text(validator.read_text() + "\n# Unqualified future validator\n")
        command(GIT, "commit", "-am", "Synthetic release", cwd=worktree)
        command(GIT, "tag", version, cwd=worktree)
        command(GIT, "push", "origin", version, cwd=worktree)
        return command(GIT, "rev-parse", "HEAD", cwd=worktree)


@pytest.fixture
def installation(tmp_path: Path) -> Installation:
    base = tmp_path / "Boerse with spaces"
    app = base / "trading-workspace-app"
    app.mkdir(parents=True)
    for name in (
        "scripts/migrate-legacy-issuer.sh",
        "backend/app/tools/legacy_issuer_deployment.py",
        "docker/compose.yml",
        "docker/compose.issuer-monitoring.yml",
    ):
        destination = app / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, destination)
    # The simulated installed release must not follow the repository VERSION.
    (app / "VERSION").write_text("1.5.2\n")
    command(GIT, "init", str(app))
    command(GIT, "config", "user.name", "Fixture", cwd=app)
    command(GIT, "config", "user.email", "fixture@example.invalid", cwd=app)
    command(GIT, "add", ".", cwd=app)
    command(GIT, "commit", "-m", "Synthetic installed release", cwd=app)
    revision = command(GIT, "rev-parse", "HEAD", cwd=app)
    command(GIT, "tag", "v1.5.2", cwd=app)
    command(GIT, "clone", "--bare", str(app), str(tmp_path / "releases.git"))
    command(
        GIT, "remote", "add", "origin", "https://github.com/burckhju/trading-workspace.git", cwd=app
    )
    control = base / "trading-workspace-state"
    control.mkdir(mode=0o700)
    state = control / "runs/initial/deployment"
    env = {**os.environ, "TW_TEST_DIR": str(tmp_path), "TW_TEST_GIT": GIT}
    setup = tmp_path / "setup.py"
    setup.write_text(
        SUPPORT + "\npopulate(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], "
        "b'PRIVATE_FIXTURE=never-print-this\\n')\nactivate(Path(sys.argv[1]))\n"
    )
    subprocess.run(["python3", str(setup), str(state), str(app), revision], env=env, check=True)
    (control / "current-state").write_text(str(state) + "\n")
    binaries = tmp_path / "bin"
    binaries.mkdir()
    scripts = {
        "docker": "#!/usr/bin/env python3\n" + DOCKER,
        "bash": "#!/usr/bin/env python3\n" + HELPER,
        "id": '#!/bin/sh\nprintf "1000\\n"\n',
        "git": "#!/usr/bin/env python3\n" + SUPPORT + "\nargs = sys.argv[1:]\n"
        "if 'fetch' in args:\n    args[args.index('fetch') + 1] = str(work / 'releases.git')\n"
        "os.execv(real_git, [real_git, *args])\n",
    }
    for name, content in scripts.items():
        path = binaries / name
        path.write_text(content)
        path.chmod(0o700)
    launcher = tmp_path / "trading-workspace.sh"
    shutil.copyfile(SCRIPT, launcher)
    env.update(
        PATH=f"{binaries}:{os.environ['PATH']}",
        TRADING_WORKSPACE_BASE=str(base),
        TRADING_WORKSPACE_BIN_DIR=str(tmp_path / "user bin $literal%"),
        XDG_DATA_HOME=str(tmp_path / "user data"),
        DISPLAY="",
        WAYLAND_DISPLAY="",
    )
    return Installation(tmp_path, app, control, state, launcher, revision, env)


def assert_success(result: subprocess.CompletedProcess[str]) -> None:
    assert result.returncode == 0, result.stdout + result.stderr
    assert "never-print-this" not in result.stdout + result.stderr


def assert_no_mutation(installation: Installation) -> None:
    for args in installation.calls():
        assert args[:2] not in (["docker", "start"], ["docker", "stop"])
        assert args[:2] not in (["helper", "prepare"], ["helper", "apply"])


def test_running_start_and_status_keep_images_containers_and_private_state(
    installation: Installation,
) -> None:
    installation.change_runtime(database_chain="/old/installation/compose.yml,/old/overlay.yml")
    before = {path.name: path.read_bytes() for path in installation.state.iterdir()}
    assert_success(installation.run())
    assert_success(installation.run("status"))
    assert_no_mutation(installation)
    assert {path.name: path.read_bytes() for path in installation.state.iterdir()} == before
    assert len(list((installation.control / "runs").iterdir())) == 1


def test_stop_and_start_reuse_existing_containers_in_dependency_order(
    installation: Installation,
) -> None:
    assert_success(installation.run("stop"))
    stopped = installation.run("status")
    assert stopped.returncode != 0
    assert_success(installation.run("start"))
    calls = installation.calls()
    assert [a[2] for a in calls if a[:2] == ["docker", "start"]] == [
        f"trading-workspace-{service}-1"
        for service in ("database", "issuer-renderer", "backend", "frontend")
    ]
    assert not any(a[:2] in (["helper", "prepare"], ["helper", "apply"]) for a in calls)
    assert not any(set(a).intersection({"build", "up", "down", "rm", "volume"}) for a in calls)


@pytest.mark.parametrize(
    "problem",
    [
        "chain",
        "image",
        "database_id",
        "missing",
        "pending",
        "seal",
        "dirty",
        "daemon-off",
        "config-drift",
    ],
)
def test_preflight_blocks_mutations_on_mismatch(installation: Installation, problem: str) -> None:
    if problem in {"chain", "image", "database_id"}:
        installation.change_runtime(**{problem: "unexpected"})
    elif problem == "missing":
        installation.change_runtime(health={"backend": "running healthy"})
    elif problem == "pending":
        (installation.control / "pending").write_text("unfinished")
    elif problem == "seal":
        (installation.state / "environment.env").write_text("changed")
    elif problem == "dirty":
        (installation.app / "VERSION").write_text("changed")
    else:
        (installation.work / problem).touch()
    assert installation.run("start").returncode != 0
    assert_no_mutation(installation)


def test_parallel_control_cannot_start_or_stop(installation: Installation) -> None:
    with (installation.control / "update.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        result = installation.run("stop")
    assert result.returncode != 0
    assert "läuft bereits" in result.stderr
    assert_no_mutation(installation)


def test_unhealthy_renderer_stops_before_backend_start(installation: Installation) -> None:
    installation.change_runtime(
        health={
            "database": "running healthy",
            "issuer-renderer": "running unhealthy",
            "backend": "exited unhealthy",
            "frontend": "exited unhealthy",
        }
    )
    assert installation.run("start").returncode != 0
    assert_no_mutation(installation)


def test_readiness_failure_is_not_reported_as_ready(installation: Installation) -> None:
    (installation.work / "readiness-fails").touch()
    result = installation.run("start")
    assert result.returncode != 0
    assert "Trading Workspace ist bereit" not in result.stdout


def test_install_is_repeatable_and_leaves_application_clean(installation: Installation) -> None:
    assert_success(installation.run("install"))
    assert_success(installation.run("install"))
    target = Path(installation.env["TRADING_WORKSPACE_BIN_DIR"]) / "trading-workspace"
    assert target.read_bytes() == SCRIPT.read_bytes()
    assert target.stat().st_mode & 0o777 == 0o700
    menu = Path(installation.env["XDG_DATA_HOME"]) / "applications/trading-workspace.desktop"
    text = menu.read_text()
    assert "Terminal=true" in text and "Actions=Status;Stop;" in text
    assert r"\\$literal%%" in text
    assert " start --desktop" in text
    assert command(GIT, "status", "--porcelain", cwd=installation.app) == ""
    assert installation.calls() == []


def test_logs_read_existing_backend_only(installation: Installation) -> None:
    assert_success(installation.run("logs"))
    assert installation.calls()[-1] == [
        "docker",
        "logs",
        "--tail",
        "100",
        "trading-workspace-backend-1",
    ]
    assert_no_mutation(installation)


@pytest.mark.parametrize(
    "args", [("update",), ("update", "main", "x"), ("start", "--build"), ("unknown",)]
)
def test_bad_arguments_do_not_touch_docker(
    installation: Installation, args: tuple[str, ...]
) -> None:
    assert installation.run(*args).returncode != 0
    assert installation.calls() == []


def test_same_release_update_is_noop_and_mismatched_tag_is_rejected(
    installation: Installation,
) -> None:
    assert_success(installation.run("update", "v1.5.2", installation.revision))
    assert installation.run("update", "v1.5.2", "0" * 40).returncode != 0
    assert_no_mutation(installation)
    assert not (installation.control / "pending").exists()


def test_update_keeps_fixed_folder_and_old_source_and_configuration(
    installation: Installation,
) -> None:
    target = installation.release("v1.5.3")
    original_env = (installation.state / "environment.env").read_bytes()
    assert_success(installation.run("update", "v1.5.3", target))
    assert command(GIT, "rev-parse", "HEAD", cwd=installation.app) == target
    new_state = Path((installation.control / "current-state").read_text().strip())
    assert new_state != installation.state
    assert (new_state / "environment.env").read_bytes() == original_env
    assert (installation.state / "environment.env").read_bytes() == original_env
    assert (new_state.parent / "source-before.tar").stat().st_size > 0
    assert not (installation.control / "pending").exists()
    assert not (installation.app.parent / "trading-workspace-v1.5.3").exists()


def test_failed_update_keeps_current_pointer_and_blocks_retry(installation: Installation) -> None:
    target = installation.release("v1.5.3")
    (installation.work / "fail-prepare").touch()
    assert installation.run("update", "v1.5.3", target).returncode != 0
    assert (installation.control / "pending").exists()
    assert Path((installation.control / "current-state").read_text().strip()) == installation.state
    runtime = json.loads((installation.work / "runtime.json").read_text())
    assert runtime["rev"] == installation.revision
    count = len(installation.calls())
    assert installation.run("start").returncode != 0
    assert len(installation.calls()) == count


@pytest.mark.parametrize("after_rename", [False, True], ids=["before-rename", "after-rename"])
def test_interrupted_release_switch_never_starts_a_mixed_generation(
    installation: Installation, after_rename: bool
) -> None:
    # Fail on either side of the real atomic pointer replacement, after the simulated
    # container switch. Neither pointer alone proves a completed deployment.
    target = installation.release("v1.5.3")
    old_seal = (installation.state / "inputs.sha256").read_bytes()
    installation.env["REAL_MV"] = shutil.which("mv") or "/bin/mv"
    installation.env["AFTER_RENAME"] = str(int(after_rename))
    move = installation.work / "bin/mv"
    move.write_text("""#!/bin/sh
set -eu
case "$2" in
    */current-state.new)
        if [ "$AFTER_RENAME" = 1 ]; then "$REAL_MV" "$@"; fi
        exit 73 ;;
esac
exec "$REAL_MV" "$@"
""")
    move.chmod(0o700)
    assert installation.run("update", "v1.5.3", target).returncode != 0
    control = installation.control
    attempt = Path((control / "pending").read_text().strip())
    new = attempt / "deployment"
    assert (new / "deployed").is_file() and not (attempt / "completed").exists()
    assert (attempt / "previous-revision").read_text().strip() == installation.revision
    assert (attempt / "target-revision").read_text().strip() == target
    assert Path((control / "current-state").read_text().strip()) == (
        new if after_rename else installation.state
    )
    assert (control / "current-state.new").exists() is not after_rename
    assert json.loads((installation.work / "runtime.json").read_text())["rev"] == target
    before = installation.calls()
    for action in (("start",), ("status",), ("update", "v1.5.3", target)):
        result = installation.run(*action)
        assert result.returncode != 0 and "Update ist offen" in result.stderr
    assert installation.calls() == before
    assert (installation.state / "inputs.sha256").read_bytes() == old_seal


def test_unknown_validator_is_rejected_before_checkout_or_pending_state(
    installation: Installation,
) -> None:
    target = installation.release("v1.5.3", unknown_validator=True)
    result = installation.run("update", "v1.5.3", target)
    assert result.returncode != 0
    assert "Deployment-Helfer oder Validierung" in result.stderr
    assert command(GIT, "rev-parse", "HEAD", cwd=installation.app) == installation.revision
    assert not (installation.control / "pending").exists()
    assert_no_mutation(installation)


def test_launcher_pins_only_explicitly_qualified_deployment_contracts() -> None:
    content = SCRIPT.read_text()
    for name in (
        "scripts/migrate-legacy-issuer.sh",
        "backend/app/tools/legacy_issuer_deployment.py",
    ):
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() in content


@pytest.mark.parametrize("existing", [None, "false", "true"])
def test_explicit_gettex_update_is_repeatable_and_survives_regular_update(
    installation: Installation, existing: str | None
) -> None:
    installation.change_runtime(gettex=existing)
    target = installation.release("v1.5.3")
    assert_success(installation.run("update", "v1.5.3", target))
    assert json.loads((installation.work / "runtime.json").read_text())["gettex"] == existing
    previous = Path((installation.control / "current-state").read_text().strip())
    previous_bytes = {p.name: p.read_bytes() for p in previous.iterdir()}
    assert_success(installation.run("update", "v1.5.3", target, "--enable-gettex"))
    active = Path((installation.control / "current-state").read_text().strip())
    assert (active != previous) is (existing != "true")
    assert json.loads((installation.work / "runtime.json").read_text())["gettex"] == "true"
    assert {p.name: p.read_bytes() for p in previous.iterdir()} == previous_bytes
    calls = len(installation.calls())
    state_bytes = {p.name: p.read_bytes() for p in active.iterdir()}
    runtime_bytes = (installation.work / "runtime.json").read_bytes()
    assert_success(installation.run("update", "v1.5.3", target, "--enable-gettex"))
    assert not any(
        args[:2] in (["helper", "prepare"], ["helper", "apply"])
        for args in installation.calls()[calls:]
    )
    assert {p.name: p.read_bytes() for p in active.iterdir()} == state_bytes
    assert (installation.work / "runtime.json").read_bytes() == runtime_bytes
    followup = installation.release("v1.5.4")
    assert_success(installation.run("update", "v1.5.4", followup))
    assert json.loads((installation.work / "runtime.json").read_text())["gettex"] == "true"
    next_state = Path((installation.control / "current-state").read_text().strip())
    assert (next_state / "environment.env").read_bytes() == previous_bytes["environment.env"]


def test_opt_in_is_forwarded_only_by_an_explicit_launcher_argument(
    installation: Installation,
) -> None:
    target = installation.release("v1.5.3")
    installation.env["TRADING_WORKSPACE_MARKET_DATA__REFRESH__AUTO_CONFIGURE_GETTEX"] = "true"
    assert_success(installation.run("update", "v1.5.3", target))
    assert all("--enable-gettex" not in call for call in installation.calls())
    assert_success(installation.run("update", "v1.5.3", target, "--enable-gettex"))
    prepares = [args for args in installation.calls() if args[:2] == ["helper", "prepare"]]
    assert len(prepares) == 2
    assert prepares[-1][-1] == "--enable-gettex"
    assert not (installation.control / "pending").exists()


def test_fixture_versions_do_not_depend_on_the_repository_release(
    installation: Installation,
) -> None:
    assert (installation.app / "VERSION").read_text() == "1.5.2\n"
    assert command(GIT, "show", "v1.5.2:VERSION", cwd=installation.app) == "1.5.2"
    target = installation.release("v1.5.3")
    assert target != installation.revision
    assert command(GIT, "show", "v1.5.3:VERSION", cwd=installation.work / "releases.git") == "1.5.3"


def test_vontobel_launcher_opt_in_repeats_safely_and_preserves_gettex(installation):
    installation.change_runtime(gettex="true")
    target = installation.release("v1.5.3")
    result = installation.run("update", "v1.5.3", target, "--enable-vontobel")
    assert_success(result)
    runtime = json.loads((installation.work / "runtime.json").read_text())
    assert runtime["gettex"] == runtime["vontobel"] == "true"
    calls = len(installation.calls())
    assert_success(installation.run("update", "v1.5.3", target, "--enable-vontobel"))
    assert not any(
        args[:2] in (["helper", "prepare"], ["helper", "apply"])
        for args in installation.calls()[calls:]
    )
    followup = installation.release("v1.5.4")
    assert_success(installation.run("update", "v1.5.4", followup))
    runtime = json.loads((installation.work / "runtime.json").read_text())
    assert runtime["gettex"] == runtime["vontobel"] == "true"
