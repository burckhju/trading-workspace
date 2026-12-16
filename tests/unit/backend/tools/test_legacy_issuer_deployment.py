"""No Docker daemon, provider traffic or production data is needed for these guards."""

from __future__ import annotations

import copy
import io
import json
import sys
from typing import Any

import pytest

from app.tools import legacy_issuer_deployment as migration

REVISION = "a" * 40


def deployment_fixture() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Synthetic Docker inspect and resolved Compose model, also used by real-Compose CI."""
    items = []
    services = {}
    for service in migration.SERVICES:
        renderer = service == "issuer-renderer"
        env = {}
        if service == "backend":
            env = dict.fromkeys(migration.PRESERVED_KEYS, "false")
            env.update(
                {
                    "TRADING_WORKSPACE_DATABASE_URL": "synthetic-secret=$DOLLAR",
                    "TRADING_WORKSPACE_POSITION_MONITORING__ENABLED": "false",
                }
            )
        elif service == "database":
            env = {
                "POSTGRES_PASSWORD": "synthetic-secret=$DOLLAR",
                "POSTGRES_USER": "test",
                "POSTGRES_DB": "test",
            }
        mounts = []
        target_mounts = []
        if service == "backend":
            mounts = [
                {
                    "Type": "bind",
                    "Source": "/existing path/$literal/xstu",
                    "Destination": "/var/lib/trading-workspace/xstu",
                    "RW": False,
                }
            ]
            target_mounts = [
                {
                    "type": "bind",
                    "source": mounts[0]["Source"],
                    "target": mounts[0]["Destination"],
                    "read_only": True,
                }
            ]
        elif service in ("database", "issuer-renderer"):
            volume, target = (
                ("postgres-data", "/var/lib/postgresql/data")
                if service == "database"
                else ("issuer-consent-state", "/state")
            )
            mounts = [
                {
                    "Type": "volume",
                    "Name": f"trading-workspace_{volume}",
                    "Destination": target,
                    "RW": True,
                }
            ]
            target_mounts = [{"type": "volume", "source": volume, "target": target}]
        port = {"backend": 8000, "frontend": 8080, "database": 5432}.get(service)
        host = {
            "ReadonlyRootfs": renderer,
            "Privileged": False,
            "CapDrop": ["ALL"] if renderer else None,
            "Memory": 1073741824 if renderer else 0,
            "NanoCpus": 1000000000 if renderer else 0,
            "PidsLimit": 256 if renderer else None,
            "ShmSize": 268435456 if renderer else 67108864,
            "SecurityOpt": (
                ["no-new-privileges:true", "seccomp=synthetic-profile"] if renderer else None
            ),
            "PortBindings": (
                {f"{port}/tcp": [{"HostIp": "", "HostPort": str(port)}]} if port else {}
            ),
        }
        user = "pwuser" if renderer else ("app" if service == "backend" else "")
        items.append(
            {
                "Name": f"/trading-workspace-{service}-1",
                "Id": f"id-{service}",
                "Image": f"sha256:old-{service}",
                "State": {"Running": True},
                "Mounts": mounts,
                "HostConfig": host,
                "Config": {
                    "User": user,
                    "Env": [f"{k}={v}" for k, v in env.items()],
                    "Labels": {
                        "com.docker.compose.project": "trading-workspace",
                        "com.docker.compose.service": service,
                    },
                },
            }
        )
        target_service: dict[str, Any] = {
            "environment": env,
            "volumes": target_mounts,
            "ports": [{"target": port, "published": str(port)}] if port else [],
        }
        if renderer:
            target_service.update(
                {
                    "user": "pwuser",
                    "read_only": True,
                    "cap_drop": ["ALL"],
                    "mem_limit": "1073741824",
                    "cpus": 1.0,
                    "pids_limit": 256,
                    "shm_size": "268435456",
                    "security_opt": host["SecurityOpt"],
                }
            )
        services[service] = target_service
    model = {
        "name": "trading-workspace",
        "services": services,
        "volumes": {
            name: {"name": f"trading-workspace_{name}", "external": True}
            for name in ("postgres-data", "issuer-consent-state")
        },
    }

    return items, migration.compose_literal(model)


def test_overlay_preserves_false_flags_and_literal_paths_without_copying_secrets() -> None:
    items, base = deployment_fixture()
    overlay = migration.make_overlay(items, base, REVISION)
    assert set(overlay["services"]["backend"]["environment"]) == migration.PRESERVED_KEYS
    assert set(overlay["services"]["backend"]["environment"].values()) == {"false"}
    assert "synthetic-secret" not in json.dumps(overlay)
    assert overlay["services"]["backend"]["volumes"][0]["source"] == "/existing path/$$literal/xstu"
    assert not overlay["services"]["backend"]["volumes"][0]["bind"]["create_host_path"]
    assert overlay["volumes"]["postgres-data"] == {
        "external": True,
        "name": "trading-workspace_postgres-data",
    }
    assert REVISION in overlay["services"]["backend"]["image"]
    migration.validate_candidate(items, base)
    migration.verify_identity(items, copy.deepcopy(items))


def test_old_release_accepts_only_additive_disabled_review_defaults() -> None:
    items, target = deployment_fixture()
    old = copy.deepcopy(items)
    defaults = migration.ADDITIVE_BACKEND_DEFAULTS
    assert migration.DEPLOYMENT_CONTRACT_VERSION == "legacy-issuer-provider-opt-in-v4"
    assert not (migration.environment(items[0]).keys() & defaults.keys())
    target["services"]["backend"]["environment"].update(defaults)

    overlay = migration.make_overlay(items, target, REVISION)
    migration.validate_candidate(items, target)

    assert items == old
    assert not (overlay["services"]["backend"]["environment"].keys() & defaults.keys())
    assert (
        target["services"]["backend"]["environment"] | defaults
        == target["services"]["backend"]["environment"]
    )


@pytest.mark.parametrize(
    "key,value",
    [
        ("TRADING_WORKSPACE_POSITION_MONITORING__REVIEW_SCOPE", "INDICATIVE_ENTRY_V1"),
        ("TRADING_WORKSPACE_POSITION_MONITORING__REVIEW_SCOPE", "disabled"),
        ("TRADING_WORKSPACE_POSITION_MONITORING__REVIEW_SCOPE", ""),
        ("TRADING_WORKSPACE_POSITION_MONITORING__REVIEW_NOTIFICATIONS_ENABLED", "true"),
        ("TRADING_WORKSPACE_POSITION_MONITORING__REVIEW_NOTIFICATIONS_ENABLED", False),
        ("TRADING_WORKSPACE_POSITION_MONITORING__REVIEW_NOTIFICATIONS_ENABLED", "0"),
        ("TRADING_WORKSPACE_POSITION_MONITORING__UNREVIEWED", "false"),
    ],
)
def test_additive_review_defaults_do_not_allow_activation_or_other_settings(
    key: str, value: Any
) -> None:
    items, target = deployment_fixture()
    target["services"]["backend"]["environment"].update(migration.ADDITIVE_BACKEND_DEFAULTS)
    target["services"]["backend"]["environment"][key] = value
    with pytest.raises(migration.DeploymentError):
        migration.make_overlay(items, target, REVISION)
    with pytest.raises(migration.DeploymentError):
        migration.validate_candidate(items, target)


@pytest.mark.parametrize("key,disabled", migration.ADDITIVE_BACKEND_DEFAULTS.items())
@pytest.mark.parametrize("change", ["remove", "replace-disabled", "replace-active"])
def test_existing_review_values_cannot_be_removed_or_replaced(
    key: str, disabled: str, change: str
) -> None:
    items, target = deployment_fixture()
    original = disabled if change != "replace-active" else "previous-explicit-value"
    items[0]["Config"]["Env"].append(key + "=" + original)
    if change != "remove":
        target["services"]["backend"]["environment"][key] = (
            "changed-value" if change == "replace-disabled" else disabled
        )
    with pytest.raises(migration.DeploymentError):
        migration.make_overlay(items, target, REVISION)
    with pytest.raises(migration.DeploymentError):
        migration.validate_candidate(items, target)


@pytest.mark.parametrize("service", ["database", "frontend", "issuer-renderer"])
def test_review_defaults_cannot_be_added_to_other_services(service: str) -> None:
    items, target = deployment_fixture()
    target["services"][service]["environment"].update(migration.ADDITIVE_BACKEND_DEFAULTS)
    with pytest.raises(migration.DeploymentError):
        migration.validate_candidate(items, target)


def test_later_release_retains_explicit_active_review_values() -> None:
    items, target = deployment_fixture()
    active = {
        "TRADING_WORKSPACE_POSITION_MONITORING__REVIEW_SCOPE": "INDICATIVE_ENTRY_V1",
        "TRADING_WORKSPACE_POSITION_MONITORING__REVIEW_NOTIFICATIONS_ENABLED": "false",
    }
    items[0]["Config"]["Env"].extend(key + "=" + value for key, value in active.items())
    target["services"]["backend"]["environment"].update(active)
    original = copy.deepcopy(items)
    migration.make_overlay(items, target, REVISION)
    migration.validate_candidate(items, target)
    assert items == original


@pytest.mark.parametrize("existing", [None, "false", "true"])
@pytest.mark.parametrize("opt_in", [False, True])
def test_gettex_opt_in_is_bounded_and_survives_regular_followup_update(
    existing: str | None, opt_in: bool
) -> None:
    items, base = deployment_fixture()
    key = migration.GETTEX_AUTO_CONFIGURE
    unchanged = {
        "TRADING_WORKSPACE_MARKET_DATA__REFRESH__AUTO_CONFIGURE": "false",
        "TRADING_WORKSPACE_MARKET_DATA__GETTEX_DELAYED__ENABLED": "true",
        "TRADING_WORKSPACE_MARKET_DATA__GETTEX_DELAYED__PRIVATE_USE_CONFIRMED": "true",
    }
    items[0]["Config"]["Env"].extend(f"{name}={value}" for name, value in unchanged.items())
    base["services"]["backend"]["environment"].update(unchanged)
    if existing is not None:
        items[0]["Config"]["Env"].append(f"{key}={existing}")
    before = copy.deepcopy(items)
    # The canonical base deliberately lacks this optional key even when the
    # running installation got it from a previous private preservation overlay.
    assert key not in base["services"]["backend"]["environment"]
    overlay = migration.make_overlay(items, base, REVISION, enable_gettex=opt_in)
    candidate = copy.deepcopy(base)
    candidate["services"]["backend"]["environment"].update(
        overlay["services"]["backend"]["environment"]
    )
    migration.validate_candidate(items, candidate, enable_gettex=opt_in)
    expected = migration.environment(items[0])
    if opt_in:
        expected[key] = "true"
    assert migration.compose_runtime(candidate)["services"]["backend"]["environment"] == expected
    assert items == before
    assert (
        migration.compose_runtime(candidate)["services"]["backend"]["environment"] | unchanged
        == expected
    )
    if opt_in and existing != "true":
        with pytest.raises(migration.DeploymentError, match="Target environment differs"):
            migration.validate_candidate(items, candidate)

    deployed = copy.deepcopy(items)
    deployed[0]["Config"]["Env"] = [f"{name}={value}" for name, value in expected.items()]
    migration.validate_candidate(deployed, candidate)
    # An ordinary next release and a repeated opt-in both preserve the exact
    # environment. No ambient variable or optional Compose file is needed.
    followup = migration.make_overlay(deployed, base, "b" * 40)
    next_candidate = copy.deepcopy(base)
    next_candidate["services"]["backend"]["environment"].update(
        followup["services"]["backend"]["environment"]
    )
    migration.validate_candidate(deployed, next_candidate)
    migration.verify_configuration(candidate, next_candidate)
    if opt_in:
        assert migration.make_overlay(deployed, base, REVISION, enable_gettex=True) == overlay


def test_gettex_in_environment_file_cannot_silently_opt_in_a_running_backend() -> None:
    items, base = deployment_fixture()
    base["services"]["backend"]["environment"][migration.GETTEX_AUTO_CONFIGURE] = "true"
    with pytest.raises(migration.DeploymentError, match="Unreviewed backend settings"):
        migration.make_overlay(items, base, REVISION)
    with pytest.raises(migration.DeploymentError, match="Target environment differs"):
        migration.validate_candidate(items, base)


@pytest.mark.parametrize(
    "service,key,value",
    [
        ("backend", migration.GETTEX_AUTO_CONFIGURE, None),
        ("backend", migration.GETTEX_AUTO_CONFIGURE, "false"),
        ("backend", migration.GETTEX_AUTO_CONFIGURE, True),
        ("backend", "TRADING_WORKSPACE_MARKET_DATA__REFRESH__AUTO_CONFIGURE", "true"),
        ("backend", "TRADING_WORKSPACE_MARKET_DATA__GETTEX_DELAYED__ENABLED", "true"),
        ("backend", "TRADING_WORKSPACE_MARKET_DATA__GETTEX_DELAYED__PRIVATE_USE_CONFIRMED", "true"),
        ("backend", "TRADING_WORKSPACE_NOTIFICATION__TELEGRAM__ENABLED", "true"),
        ("issuer-renderer", migration.GETTEX_AUTO_CONFIGURE, "true"),
        ("database", migration.GETTEX_AUTO_CONFIGURE, "true"),
        ("frontend", migration.GETTEX_AUTO_CONFIGURE, "true"),
    ],
)
def test_gettex_opt_in_never_allows_other_configuration_changes(
    service: str, key: str, value: Any
) -> None:
    items, candidate = deployment_fixture()
    candidate["services"]["backend"]["environment"][migration.GETTEX_AUTO_CONFIGURE] = "true"
    if value is None:
        del candidate["services"][service]["environment"][key]
    else:
        candidate["services"][service]["environment"][key] = value
    with pytest.raises(migration.DeploymentError):
        migration.validate_candidate(items, candidate, enable_gettex=True)


@pytest.mark.parametrize(
    "kind", ["env", "missing-setting", "revision", "project", "duplicate", "stopped", "name"]
)
def test_unreviewed_baselines_are_rejected(kind: str) -> None:
    items, base = deployment_fixture()
    revision = REVISION
    if kind == "env":
        items[0]["Config"]["Env"].append("TRADING_WORKSPACE_UNREVIEWED=secret-value")
    elif kind == "missing-setting":
        items[0]["Config"]["Env"].pop(0)
    elif kind == "revision":
        revision = "not-a-commit"
    elif kind == "project":
        items[0]["Config"]["Labels"]["com.docker.compose.project"] = "another-project"
    elif kind == "duplicate":
        items.append(copy.deepcopy(items[0]))
    elif kind == "stopped":
        items[0]["State"]["Running"] = False
    elif kind == "name":
        items[0]["Name"] = "/another-name"
    with pytest.raises(migration.DeploymentError) as error:
        migration.make_overlay(items, base, revision)
    assert "secret-value" not in str(error.value)


@pytest.mark.parametrize(
    "field,value",
    [
        ("Privileged", True),
        ("CapAdd", ["SYS_ADMIN"]),
        ("Devices", ["device"]),
        ("ReadonlyRootfs", False),
        ("CapDrop", []),
        ("Memory", 0),
        ("NanoCpus", 0),
        ("PidsLimit", 0),
        ("ShmSize", 67108864),
        ("SecurityOpt", ["seccomp=unconfined"]),
        ("SecurityOpt", ["seccomp=profile"]),
        ("SecurityOpt", ["no-new-privileges:true"]),
    ],
)
def test_renderer_restrictions_cannot_be_lost(field: str, value: Any) -> None:
    items, base = deployment_fixture()
    items[1]["HostConfig"][field] = value
    with pytest.raises(migration.DeploymentError):
        migration.make_overlay(items, base, REVISION)


@pytest.mark.parametrize(
    "kind",
    ["mount", "volume", "port", "env", "external", "limits", "sandbox", "cap", "rootfs", "cpu"],
)
def test_target_drift_is_rejected(kind: str) -> None:
    items, target = deployment_fixture()
    backend = target["services"]["backend"]
    renderer = target["services"]["issuer-renderer"]
    if kind == "mount":
        backend["volumes"][0]["source"] = "/empty-new-directory"
    elif kind == "volume":
        target["volumes"]["postgres-data"]["name"] = "wrong-data"
    elif kind == "port":
        backend["ports"][0]["published"] = "9000"
    elif kind == "env":
        backend["environment"]["TRADING_WORKSPACE_DATABASE_URL"] = "wrong-secret"
    elif kind == "external":
        target["volumes"]["issuer-consent-state"]["external"] = False
    elif kind == "limits":
        renderer["mem_limit"] = 0
    elif kind == "sandbox":
        renderer["security_opt"] = ["seccomp=unconfined"]
    elif kind == "cap":
        renderer["cap_add"] = ["SYS_ADMIN"]
    elif kind == "rootfs":
        renderer["read_only"] = False
    elif kind == "cpu":
        renderer["cpus"] = 4
    with pytest.raises(migration.DeploymentError):
        migration.validate_candidate(items, target)


@pytest.mark.parametrize("field", ["Id", "Image", "Config", "HostConfig", "Mounts"])
def test_apply_requires_unchanged_prepared_containers(field: str) -> None:
    items, _ = deployment_fixture()
    current = copy.deepcopy(items)
    if field in ("Id", "Image"):
        current[0][field] = "changed"
    elif field in ("Config", "HostConfig"):
        current[0][field]["changed"] = True
    else:
        current[0][field].append({"changed": True})
    with pytest.raises(migration.DeploymentError, match="changed since preparation"):
        migration.verify_identity(items, current)


@pytest.mark.parametrize(
    "mode",
    [
        "overlay",
        "validate",
        "identity",
        "unknown",
        "invalid-json",
        "invalid-input",
        "invalid-target",
    ],
)
def test_cli_reports_no_private_values(
    mode: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    items, base = deployment_fixture()
    payload: Any = [items, items if mode == "identity" else base]
    if mode == "invalid-target":
        payload[1]["services"]["backend"]["environment"][
            "TRADING_WORKSPACE_DATABASE_URL"
        ] = "secret-new"
    if mode == "invalid-input":
        payload = {"synthetic-secret": "private"}
    monkeypatch.setattr(
        sys, "stdin", io.StringIO("not-json" if mode == "invalid-json" else json.dumps(payload))
    )
    monkeypatch.setattr(
        sys,
        "argv",
        ["validator", "validate" if mode.startswith("invalid") else mode]
        + ([REVISION] if mode == "overlay" else []),
    )
    result = migration.main()
    out = capsys.readouterr()
    assert result == (0 if mode in ("overlay", "validate", "identity") else 2)
    assert "synthetic-secret" not in out.out + out.err
    assert "secret-new" not in out.out + out.err


@pytest.mark.parametrize("literal", ["$TOKEN", "$$TOKEN", "${TOKEN}", "$", "a$$$b"])
def test_compose_serialization_is_decoded_once_without_interpreting_variables(literal: str) -> None:
    items, candidate = deployment_fixture()
    key = "TRADING_WORKSPACE_DATABASE_URL"
    items[0]["Config"]["Env"] = [
        entry if not entry.startswith(key + "=") else f"{key}={literal}"
        for entry in items[0]["Config"]["Env"]
    ]
    candidate["services"]["backend"]["environment"][key] = migration.compose_literal(literal)
    source = "/existing/" + literal
    items[0]["Mounts"][0]["Source"] = source
    candidate["services"]["backend"]["volumes"][0]["source"] = migration.compose_literal(source)
    migration.make_overlay(items, candidate, REVISION)
    migration.validate_candidate(items, candidate)


@pytest.mark.parametrize(
    "before,after",
    [
        ({"flag": False}, {"flag": 0}),
        ({"count": 1}, {"count": 1.0}),
        ({"limit": "256"}, {"limit": 256}),
        ({"secret": "$TOKEN"}, {"secret": "$$TOKEN"}),
        ({"command": ["a", "b"]}, {"command": ["b", "a"]}),
        ({"value": None}, {}),
        ({}, {"added": "private-value"}),
        ({"flag": False}, {"flag": True}),
    ],
)
def test_configuration_comparison_preserves_values_types_and_order(
    before: dict[str, Any], after: dict[str, Any]
) -> None:
    with pytest.raises(migration.DeploymentError, match="configuration changed"):
        migration.verify_configuration(before, after)


@pytest.mark.parametrize(
    "payload,success",
    [
        ('[{"b":2,"a":{"x":"\\u00e4"}}, {"a":{"x":"ä"},"b":2}]', True),
        ('[{"secret":"private-value"},{"secret":"private-changed"}]', False),
        ('[{"flag":false,"flag":true},{"flag":true}]', False),
        ('[{"value":NaN},{"value":NaN}]', False),
        ('[{"value":Infinity},{"value":Infinity}]', False),
        ("[[],[]]", False),
        ("private-invalid-json", False),
    ],
)
def test_configuration_cli_ignores_presentation_and_rejects_ambiguous_inputs(
    payload: str,
    success: bool,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO(payload))
    monkeypatch.setattr(sys, "argv", ["validator", "config"])
    assert migration.main() == (0 if success else 2)
    output = capsys.readouterr()
    assert "private-" not in output.out + output.err


def test_vontobel_opt_in_persists_without_allowing_gettex_or_general_discovery_changes():
    items, base = deployment_fixture()
    gettex = migration.GETTEX_AUTO_CONFIGURE
    general = "TRADING_WORKSPACE_MARKET_DATA__REFRESH__AUTO_CONFIGURE"
    backend = base["services"]["backend"]["environment"]
    backend.update({general: "false"})
    items[0]["Config"]["Env"].extend([f"{gettex}=true", f"{general}=false"])
    overlay = migration.make_overlay(items, base, REVISION, enable_vontobel=True)
    candidate = copy.deepcopy(base)
    env = candidate["services"]["backend"]["environment"]
    env.update(overlay["services"]["backend"]["environment"])
    expected = migration.environment(items[0]) | dict.fromkeys(migration.VONTOBEL_KEYS, "true")
    assert migration.compose_runtime(env) == expected
    migration.validate_candidate(items, candidate, enable_vontobel=True)
    with pytest.raises(migration.DeploymentError, match="Target environment differs"):
        migration.validate_candidate(items, candidate)
    for key in (*migration.VONTOBEL_KEYS, general, gettex):
        invalid = copy.deepcopy(candidate)
        invalid["services"]["backend"]["environment"][key] = "true" if key == general else "false"
        with pytest.raises(migration.DeploymentError):
            migration.validate_candidate(items, invalid, enable_vontobel=True)

    deployed = copy.deepcopy(items)
    deployed[0]["Config"]["Env"] = [f"{name}={value}" for name, value in expected.items()]
    followup = migration.make_overlay(deployed, base, "b" * 40)
    next_candidate = copy.deepcopy(base)
    next_candidate["services"]["backend"]["environment"].update(
        followup["services"]["backend"]["environment"]
    )
    migration.validate_candidate(deployed, next_candidate)
    migration.verify_configuration(candidate, next_candidate)
