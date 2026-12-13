#!/usr/bin/env bash
# Destructive only to disposable CI resources; never run against an operator host.
set -euo pipefail
umask 077
[[ "${GITHUB_ACTIONS:-}" == true && "${CI:-}" == true ]] || { echo 'GitHub CI only' >&2; exit 2; }
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
[[ -z "$(docker ps -aq --filter label=com.docker.compose.project=trading-workspace)" ]] || { echo 'Existing project detected' >&2; exit 2; }
for volume in trading-workspace_postgres-data trading-workspace_issuer-consent-state; do
  if docker volume inspect "$volume" >/dev/null 2>&1; then
    echo 'Existing project volume detected' >&2; exit 2
  fi
done
fixture="$(mktemp -d)"
data_directory="$fixture/data with spaces/\$literal"
mkdir -p "$fixture/legacy/docker" "$data_directory"
cp "$ROOT/docker/compose.yml" "$fixture/legacy/docker/compose.yml"
# Reproduce the v1.5.47/v1.5.48 configuration boundary: the old containers really
# lack both new keys. A fixture rendered entirely from current Compose would
# miss the absent-to-disabled upgrade contract.
python3 - "$fixture/legacy/docker/compose.yml" <<'PY'
import sys
from pathlib import Path

path = Path(sys.argv[1])
lines = path.read_text().splitlines(keepends=True)
for key in (
    "TRADING_WORKSPACE_POSITION_MONITORING__REVIEW_SCOPE",
    "TRADING_WORKSPACE_POSITION_MONITORING__REVIEW_NOTIFICATIONS_ENABLED",
):
    selected = [line for line in lines if line.lstrip().startswith(key + ":")]
    assert len(selected) == 1, "The bounded old-release fixture no longer matches"
    lines.remove(selected[0])
path.write_text("".join(lines))
PY
export ISSUER_RENDERER_SECCOMP_PATH="$ROOT/docker/issuer-renderer/seccomp_profile.json"
cat > "$fixture/legacy/docker/.env" <<EOF
POSTGRES_DB=migration_test
POSTGRES_USER=migration_test
POSTGRES_PASSWORD=ci-only-value
TRADING_WORKSPACE_DATABASE_URL=postgresql+asyncpg://migration_test:ci-only-value@database/migration_test
TRADING_WORKSPACE_POSITION_MONITORING__ENABLED=true
TRADING_WORKSPACE_MARKET_DATA__EODHD__ENABLED=false
TRADING_WORKSPACE_MARKET_DATA__EODHD__API_KEY=ci-only-eodhd-key
TRADING_WORKSPACE_MARKET_DATA__EODHD__BASE_URL=https://eodhd.invalid/api
TRADING_WORKSPACE_MARKET_DATA__GETTEX_DELAYED__ENABLED=true
TRADING_WORKSPACE_MARKET_DATA__GETTEX_DELAYED__PRIVATE_USE_CONFIRMED=true
TRADING_WORKSPACE_MARKET_DATA__REFRESH__AUTO_CONFIGURE=false
STUTTGART_DELAYED_SOURCE_DIRECTORY='$data_directory'
EOF
cat > "$fixture/old.yml" <<'EOF'
services:
  backend:
    image: legacy-backend:test
    environment:
      TRADING_WORKSPACE_MARKET_DATA__JPMORGAN__ENABLED: "false"
      TRADING_WORKSPACE_MARKET_DATA__JPMORGAN__CACHE_SECONDS: "60"
      TRADING_WORKSPACE_MARKET_DATA__JPMORGAN__TIMEOUT_SECONDS: "40"
      TRADING_WORKSPACE_MARKET_DATA__MORGANSTANLEY__ENABLED: "false"
      TRADING_WORKSPACE_MARKET_DATA__MORGANSTANLEY__CACHE_SECONDS: "60"
      TRADING_WORKSPACE_MARKET_DATA__MORGANSTANLEY__TIMEOUT_SECONDS: "40"
      TRADING_WORKSPACE_MARKET_DATA__REFRESH__ENABLED: "false"
      TRADING_WORKSPACE_MARKET_DATA__REFRESH__AUTO_DISCOVER_ISSUER_ROUTES: "false"
      TRADING_WORKSPACE_MARKET_DATA__REFRESH__AUTO_SELECT_POSITION_SOURCES: "false"
      TRADING_WORKSPACE_MARKET_DATA__REFRESH__ISSUER_RENDERER_ENABLED: "false"
      TRADING_WORKSPACE_NOTIFICATION__TELEGRAM__ENABLED: "false"
      TRADING_WORKSPACE_POSITION_MONITORING__PARALLEL_POSITIONS: "4"
  frontend:
    image: legacy-frontend:test
  issuer-renderer:
    image: issuer-renderer:test
EOF
old() {
  docker compose --project-name trading-workspace --project-directory "$ROOT/docker" \
    --env-file "$fixture/legacy/docker/.env" \
    -f "$fixture/legacy/docker/compose.yml" -f "$ROOT/docker/compose.issuer-monitoring.yml" -f "$fixture/old.yml" "$@"
}
ci_egress_chain=TW_REVIEW_CI_EGRESS
ci_egress_created=false
isolate_runtime_egress() {
  # Only these freshly created disposable networks are intercepted. Build and
  # host traffic use other networks; application/provider/Telegram calls cannot
  # leave either runtime subnet even if a background job is unexpectedly queued.
  docker network inspect trading-workspace_default trading-workspace_issuer-discovery \
    > "$fixture/runtime-networks.json"
  python3 - "$fixture/runtime-networks.json" > "$fixture/runtime-subnets" <<'PY'
import ipaddress
import json
import sys
from pathlib import Path

networks = json.loads(Path(sys.argv[1]).read_text())
assert len(networks) == 2
subnets = set()
for network in networks:
    assert network["Labels"]["com.docker.compose.project"] == "trading-workspace"
    assert network["EnableIPv6"] is False, "The fixture must not have unguarded IPv6"
    for config in network["IPAM"]["Config"]:
        subnet = ipaddress.ip_network(config["Subnet"], strict=True)
        assert subnet.version == 4 and subnet.prefixlen >= 16
        subnets.add(str(subnet))
assert len(subnets) == 2
print("\n".join(sorted(subnets)))
PY
  sudo iptables --wait -N "$ci_egress_chain"
  ci_egress_created=true
  while IFS= read -r subnet; do
    sudo iptables --wait -A "$ci_egress_chain" -d "$subnet" -j RETURN
  done < "$fixture/runtime-subnets"
  sudo iptables --wait -A "$ci_egress_chain" -j REJECT
  while IFS= read -r subnet; do
    sudo iptables --wait -I DOCKER-USER 1 -s "$subnet" -j "$ci_egress_chain"
    printf '%s\n' "$subnet" >> "$fixture/guarded-runtime-subnets"
  done < "$fixture/runtime-subnets"
}
cleanup() {
  for state in "$fixture/private" "$fixture"/trading-workspace-state/runs/*/deployment \
    "$fixture/future-state/deployment"; do
    if [[ -f "$state/operation.log" ]]; then cat "$state/operation.log"; fi
  done
  # This entire runner and these volumes are synthetic, created above in this job.
  old down --volumes || true
  if [[ "$ci_egress_created" == true ]]; then
    if [[ -f "$fixture/guarded-runtime-subnets" ]]; then
      while IFS= read -r subnet; do
        sudo iptables --wait -D DOCKER-USER -s "$subnet" -j "$ci_egress_chain" || true
      done < "$fixture/guarded-runtime-subnets"
    fi
    sudo iptables --wait -F "$ci_egress_chain" || true
    sudo iptables --wait -X "$ci_egress_chain" || true
  fi
}
trap cleanup EXIT
old build backend frontend
old up -d --no-deps --wait --wait-timeout 120 database issuer-renderer
isolate_runtime_egress
old run --rm --no-deps backend python -m alembic upgrade head
old up -d --no-deps --wait --wait-timeout 120 backend frontend
docker exec -i trading-workspace-backend-1 python - <<'PY'
import socket

try:
    socket.create_connection(("198.51.100.1", 443), timeout=3)
except OSError:
    print("Synthetic external destination was intercepted")
else:
    raise AssertionError("Runtime egress was not blocked")
PY
sudo iptables --wait -vnxL "$ci_egress_chain" > "$fixture/egress-guard-counters"
python3 - "$fixture/egress-guard-counters" <<'PY'
import sys
from pathlib import Path

rows = [line.split() for line in Path(sys.argv[1]).read_text().splitlines()]
assert any(len(row) > 2 and row[2] == "REJECT" and int(row[0]) > 0 for row in rows), (
    "An actual runtime connection must reach the dedicated rejection rule"
)
PY
docker exec trading-workspace-backend-1 python -c \
  'import os; assert "TRADING_WORKSPACE_POSITION_MONITORING__REVIEW_SCOPE" not in os.environ; assert "TRADING_WORKSPACE_POSITION_MONITORING__REVIEW_NOTIFICATIONS_ENABLED" not in os.environ'
docker exec trading-workspace-database-1 psql -U migration_test -d migration_test \
  -c "CREATE TABLE deployment_probe (marker text); INSERT INTO deployment_probe VALUES ('retained');"
docker exec trading-workspace-issuer-renderer-1 python -c 'from pathlib import Path; Path("/state/ci-marker").write_text("retained")'
bash "$ROOT/scripts/migrate-legacy-issuer.sh" prepare "$fixture/legacy" "$fixture/private"
# Reproduce serialization-only drift without changing any sealed input. A later
# update arms one failing build; all other operations reach the real Docker daemon.
export TW_REAL_DOCKER="$(command -v docker)"
mkdir "$fixture/bin"
cat > "$fixture/bin/docker" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
if [[ "$1" == compose && " $* " == *' build backend frontend issuer-renderer '* && -n "${TW_RETRY_BUILD_TRACE:-}" ]]; then
  if [[ -f "$TW_FAIL_NEXT_COMPOSE_BUILD" ]]; then
    mv -- "$TW_FAIL_NEXT_COMPOSE_BUILD" "$TW_FAIL_NEXT_COMPOSE_BUILD.consumed"
    printf '%s\n' 'build-timeout' >> "$TW_RETRY_BUILD_TRACE"
    printf '%s\n' 'Synthetic dependency download timeout: pip ReadTimeoutError at files.pythonhosted.org:443' >&2
    exit 42
  fi
  printf '%s\n' 'real-build' >> "$TW_RETRY_BUILD_TRACE"
fi
if [[ "$1" == compose && " $* " == *' run --rm --no-deps backend python -m alembic upgrade head '* && -n "${TW_RETRY_BUILD_TRACE:-}" ]]; then
  printf '%s\n' 'real-migration' >> "$TW_RETRY_BUILD_TRACE"
fi
if [[ "$1" == compose && " $* " == *' config --format json '* ]]; then
  "$TW_REAL_DOCKER" "$@" | python3 -c 'import json, sys; print(json.dumps(json.load(sys.stdin), sort_keys=True, indent=4))'
else
  exec "$TW_REAL_DOCKER" "$@"
fi
EOF
chmod 700 "$fixture/bin/docker"
export PATH="$fixture/bin:$PATH"
# Deliberate preservation overlay must keep false activation flags despite canonical opt-in.
bash "$ROOT/scripts/migrate-legacy-issuer.sh" apply "$fixture/private"
if cmp -s "$fixture/private/candidate.json" "$fixture/private/current-config.json"; then
  echo 'Fixture did not reproduce serialization-only drift' >&2; exit 1
fi
test -f "$fixture/private/deployed"
test "$(cat "$fixture/private/gettex-opt-in")" = false
(cd "$fixture/private" && sha256sum --check --status inputs.sha256)
python3 - "$fixture/private/preserve.json" <<'PY'
import json
import sys
from pathlib import Path

environment = json.loads(Path(sys.argv[1]).read_text())["services"]["backend"]["environment"]
assert "TRADING_WORKSPACE_MARKET_DATA__REFRESH__AUTO_CONFIGURE_GETTEX" not in environment
PY
docker exec trading-workspace-backend-1 python -c \
  'import os; from app.core.config import Settings; assert "TRADING_WORKSPACE_MARKET_DATA__REFRESH__AUTO_CONFIGURE_GETTEX" not in os.environ; s=Settings(); assert s.market_data.refresh.auto_configure is False and s.market_data.refresh.gettex_setup_enabled is False; assert s.market_data.gettex_delayed.enabled and s.market_data.gettex_delayed.private_use_confirmed'
test -s "$fixture/private/database.dump"
grep -q deployment_probe "$fixture/private/database.contents"
grep -q ci-marker "$fixture/private/consent.contents"
test "$(docker exec trading-workspace-database-1 psql -At -U migration_test -d migration_test -c 'SELECT marker FROM deployment_probe')" = retained
test "$(docker exec trading-workspace-issuer-renderer-1 cat /state/ci-marker)" = retained
# Inspect only approved values; do not output a full deployment environment.
docker exec trading-workspace-backend-1 python -c 'import os; assert os.environ["TRADING_WORKSPACE_MARKET_DATA__REFRESH__ENABLED"] == "false"; assert os.environ["TRADING_WORKSPACE_NOTIFICATION__TELEGRAM__ENABLED"] == "false"'
docker exec trading-workspace-backend-1 python -c \
  'import os; assert os.environ["TRADING_WORKSPACE_POSITION_MONITORING__REVIEW_SCOPE"] == "DISABLED"; assert os.environ["TRADING_WORKSPACE_POSITION_MONITORING__REVIEW_NOTIFICATIONS_ENABLED"] == "false"'
# New tooling must inspect the original sealed checkout, without rebuilding or
# changing its release, configuration, services or persistent state.
# Keep fixture release tags and its remote configuration in a separate repository.
git clone --no-hardlinks "$ROOT" "$fixture/trading-workspace-app"
git -C "$fixture/trading-workspace-app" checkout --detach "$(git -C "$ROOT" rev-parse HEAD)"
git -C "$fixture/trading-workspace-app" remote set-url origin https://github.com/burckhju/trading-workspace.git
test -z "$(git -C "$fixture/trading-workspace-app" status --porcelain --untracked-files=all)"
for tool in trading-workspace.sh enable-eodhd-linux.py migrate-legacy-issuer.sh; do
  cmp "$ROOT/scripts/$tool" "$fixture/trading-workspace-app/scripts/$tool"
done
docker ps -aq --filter label=com.docker.compose.project=trading-workspace | sort > "$fixture/before.ids"
bash "$fixture/trading-workspace-app/scripts/migrate-legacy-issuer.sh" compose "$fixture/private" ps
bash "$fixture/trading-workspace-app/scripts/migrate-legacy-issuer.sh" compose "$fixture/private" \
  exec -T backend python -c 'print("Existing deployment diagnostics succeeded")' </dev/null
if BACKEND_PORT=9001 bash "$fixture/trading-workspace-app/scripts/migrate-legacy-issuer.sh" \
  compose "$fixture/private" ps; then
  echo 'Actual environment drift was not rejected' >&2; exit 1
fi
docker ps -aq --filter label=com.docker.compose.project=trading-workspace | sort > "$fixture/after.ids"
cmp "$fixture/before.ids" "$fixture/after.ids"
# Seed an already explicit false decision only in this disposable CI installation.
# Its next ordinary migration must discover and preserve the value from the live
# container even though neither the base Compose file nor .env contains the key.
cat > "$fixture/gettex-disabled.yml" <<'EOF'
services:
  backend:
    environment:
      TRADING_WORKSPACE_MARKET_DATA__REFRESH__AUTO_CONFIGURE_GETTEX: "false"
EOF
ISSUER_RENDERER_SECCOMP_PATH="$ROOT/docker/issuer-renderer/seccomp_profile.json" \
  docker compose --project-name trading-workspace --env-file "$fixture/private/environment.env" \
    -f "$ROOT/docker/compose.yml" -f "$ROOT/docker/compose.issuer-monitoring.yml" \
    -f "$fixture/private/preserve.json" -f "$fixture/gettex-disabled.yml" \
    up -d --no-deps --wait --wait-timeout 180 backend
# Qualify the documented next-release update of this already canonical deployment.
# A distinct disposable commit supplies a new revision/image tag without changing
# production code or any prepared state from the first deployment.
printf '%s\n' '0.0.490' > "$fixture/trading-workspace-app/VERSION"
git -C "$fixture/trading-workspace-app" -c user.name=CI -c user.email=ci@example.invalid \
  commit -am 'CI synthetic tagged release for bounded activation'
git -C "$fixture/trading-workspace-app" tag v0.0.490
mkdir -m 700 "$fixture/trading-workspace-state"
mkdir -p "$fixture/trading-workspace-state/runs/ci"
mkdir -p "$fixture/current-configuration/docker"
cp "$ROOT/docker/compose.yml" "$fixture/current-configuration/docker/compose.yml"
cp "$fixture/private/environment.env" "$fixture/current-configuration/docker/.env"
bash "$fixture/trading-workspace-app/scripts/migrate-legacy-issuer.sh" \
  prepare "$fixture/current-configuration" "$fixture/trading-workspace-state/runs/ci/deployment"
bash "$fixture/trading-workspace-app/scripts/migrate-legacy-issuer.sh" apply "$fixture/trading-workspace-state/runs/ci/deployment"
test -f "$fixture/trading-workspace-state/runs/ci/deployment/deployed"
test "$(cat "$fixture/trading-workspace-state/runs/ci/deployment/gettex-opt-in")" = false
docker exec trading-workspace-backend-1 python -c \
  'import os; from app.core.config import Settings; assert os.environ["TRADING_WORKSPACE_MARKET_DATA__REFRESH__AUTO_CONFIGURE_GETTEX"] == "false"; s=Settings(); assert s.market_data.refresh.auto_configure is False and s.market_data.refresh.auto_configure_gettex is False and s.market_data.refresh.gettex_setup_enabled is False'
test "$(cat "$fixture/private/database-container")" = "$(cat "$fixture/trading-workspace-state/runs/ci/deployment/database-container")"
test "$(docker exec trading-workspace-database-1 psql -At -U migration_test -d migration_test -c 'SELECT marker FROM deployment_probe')" = retained
test "$(docker exec trading-workspace-issuer-renderer-1 cat /state/ci-marker)" = retained
bash "$fixture/trading-workspace-app/scripts/migrate-legacy-issuer.sh" compose "$fixture/trading-workspace-state/runs/ci/deployment" ps
echo 'Synthetic migration passed: data, state, settings, sandbox, schema and images retained/verified.'

# Daily controls must keep the migrated containers, images and persistent data.
# The database intentionally still has the original Compose-file provenance.
launcher_state="$fixture/trading-workspace-state/runs/ci/deployment"
printf '%s\n' "$launcher_state" > "$fixture/trading-workspace-state/current-state"
launcher() {
  TRADING_WORKSPACE_BASE="$fixture" DISPLAY= WAYLAND_DISPLAY= \
    bash "$ROOT/scripts/trading-workspace.sh" "$@"
}
docker inspect --format '{{.Id}} {{.Image}}' trading-workspace-database-1 \
  trading-workspace-issuer-renderer-1 trading-workspace-backend-1 trading-workspace-frontend-1 > "$fixture/launcher-before"
launcher status
launcher start
launcher stop
launcher start
launcher status
docker inspect --format '{{.Id}} {{.Image}}' trading-workspace-database-1 \
  trading-workspace-issuer-renderer-1 trading-workspace-backend-1 trading-workspace-frontend-1 > "$fixture/launcher-after"
cmp "$fixture/launcher-before" "$fixture/launcher-after"
(cd "$launcher_state" && sha256sum --check --status inputs.sha256)
test "$(docker exec trading-workspace-database-1 psql -At -U migration_test -d migration_test -c 'SELECT marker FROM deployment_probe')" = retained
test "$(docker exec trading-workspace-issuer-renderer-1 cat /state/ci-marker)" = retained
echo 'Daily launcher passed: repeated start and stop/start kept containers, images, data and configuration.'

# Qualify a separately reviewed provider activation without replacing this release,
# enabling mapping discovery or using any real provider/account/Telegram service.
# The database contains only synthetic deployment probes, no monitored positions.
export TRADING_WORKSPACE_BIN_DIR="$fixture/launcher-bin"
export XDG_DATA_HOME="$fixture/launcher-data"
TRADING_WORKSPACE_BASE="$fixture" bash "$ROOT/scripts/trading-workspace.sh" install
activation_launcher() {
  TRADING_WORKSPACE_BASE="$fixture" DISPLAY= WAYLAND_DISPLAY= \
    "$TRADING_WORKSPACE_BIN_DIR/trading-workspace" "$@"
}
# Qualify the real review activation first, then the independent EODHD transition
# from its additional sealed metadata. The database has no monitored positions;
# gettex retains its synthetic private-use settings with refresh disabled, and
# every external notification remains disabled at this stage.
python3 - "$fixture/trading-workspace-state/runs" > "$fixture/review-old-generations.json" <<'PY'
import json
import sys
from pathlib import Path

print(json.dumps(sorted(str(path) for path in Path(sys.argv[1]).glob("*/deployment"))))
PY
python3 "$fixture/trading-workspace-app/scripts/activate-indicative-monitoring.py" prepare --base "$fixture"
review_state="$(python3 - "$fixture/trading-workspace-state/runs" "$fixture/review-old-generations.json" <<'PY'
import json
import sys
from pathlib import Path

previous = set(json.loads(Path(sys.argv[2]).read_text()))
current = {str(path) for path in Path(sys.argv[1]).glob("*/deployment")}
created = current - previous
assert len(created) == 1, "Expected one prepared review activation"
print(created.pop())
PY
)"
python3 "$review_state/activation-tool.py" apply "$review_state" --base "$fixture"
test "$(cat "$fixture/trading-workspace-state/current-state")" = "$review_state"
test -f "$review_state/deployed"
cmp "$launcher_state/gettex-opt-in" "$review_state/gettex-opt-in"
grep -Eq '^[0-9a-f]{64}  gettex-opt-in$' "$review_state/inputs.sha256"
(cd "$review_state" && sha256sum --check --status inputs.sha256)
activation_launcher status
docker exec trading-workspace-backend-1 python -c \
  'import json, urllib.request; s=json.load(urllib.request.urlopen("http://127.0.0.1:8000/api/v1/position-monitoring/runtime/status", timeout=10)); assert s["review_scope"] == "INDICATIVE_ENTRY_V2" and s["review_rule_version"] == "indicative-entry-review-v2" and s["review_notifications_enabled"] is False and s["running"] is True; assert s["hebeltrader_scope"] == "DISABLED"; print("Synthetic indicative scope active; strict scope and review delivery remain disabled")'
launcher_state="$review_state"
cp "$launcher_state/inputs.sha256" "$fixture/activation-old-inputs.sha256"
cp "$fixture/trading-workspace-state/current-state" "$fixture/activation-old-pointer"
docker inspect trading-workspace-database-1 trading-workspace-issuer-renderer-1 \
  trading-workspace-backend-1 trading-workspace-frontend-1 > "$fixture/activation-before.json"
python3 - "$fixture/trading-workspace-state/runs" > "$fixture/activation-old-generations.json" <<'PY'
import json
import sys
from pathlib import Path

print(json.dumps(sorted(str(path) for path in Path(sys.argv[1]).glob("*/deployment"))))
PY
python3 "$ROOT/scripts/enable-eodhd-linux.py" prepare --base "$fixture"
activation_state="$(python3 - "$fixture/trading-workspace-state/runs" "$fixture/activation-old-generations.json" <<'PY'
import json
import sys
from pathlib import Path

previous = set(json.loads(Path(sys.argv[2]).read_text()))
current = {str(path) for path in Path(sys.argv[1]).glob("*/deployment")}
created = current - previous
assert len(created) == 1, "Expected one new, privately prepared activation generation"
print(created.pop())
PY
)"
test -f "$activation_state/prepared"
python3 - "$activation_state/transition.json" <<'PY'
import json
import sys
from pathlib import Path

transition = json.loads(Path(sys.argv[1]).read_text())
assert transition["schema"] == 2 and transition["old_activation"] is True
PY
if python3 "$ROOT/scripts/enable-eodhd-linux.py" apply "$activation_state" --base "$fixture" \
  > "$fixture/activation-unacknowledged.log" 2>&1; then
  echo 'Unacknowledged active monitoring was not rejected' >&2
  exit 1
fi
grep -q -- 'allow-existing-automation' "$fixture/activation-unacknowledged.log"
test ! -e "$fixture/trading-workspace-state/pending"
test ! -e "$activation_state/apply-started"
cmp "$fixture/activation-old-pointer" "$fixture/trading-workspace-state/current-state"
cmp "$fixture/activation-old-inputs.sha256" "$launcher_state/inputs.sha256"
(cd "$launcher_state" && sha256sum --check --status inputs.sha256)
docker inspect trading-workspace-database-1 trading-workspace-issuer-renderer-1 \
  trading-workspace-backend-1 trading-workspace-frontend-1 > "$fixture/activation-prepared.json"
python3 - "$fixture/activation-before.json" "$fixture/activation-prepared.json" <<'PY'
import json
import sys
from pathlib import Path

before, after = [json.loads(Path(path).read_text()) for path in sys.argv[1:]]
fields = ("Id", "Image", "Config", "HostConfig", "Mounts")
assert len(before) == len(after) == 4
assert all(all(old[field] == new[field] for field in fields) for old, new in zip(before, after))
PY

python3 "$ROOT/scripts/enable-eodhd-linux.py" apply "$activation_state" --base "$fixture" \
  --allow-existing-automation
test "$(cat "$fixture/trading-workspace-state/current-state")" = "$activation_state"
test -f "$activation_state/deployed"
test ! -e "$fixture/trading-workspace-state/pending"
cmp "$launcher_state/gettex-opt-in" "$activation_state/gettex-opt-in"
grep -Eq '^[0-9a-f]{64}  gettex-opt-in$' "$activation_state/inputs.sha256"
cmp "$fixture/activation-old-inputs.sha256" "$launcher_state/inputs.sha256"
(cd "$launcher_state" && sha256sum --check --status inputs.sha256)
(cd "$activation_state" && sha256sum --check --status inputs.sha256)
docker inspect trading-workspace-database-1 trading-workspace-issuer-renderer-1 \
  trading-workspace-backend-1 trading-workspace-frontend-1 > "$fixture/activation-after.json"
python3 - "$fixture/activation-before.json" "$fixture/activation-after.json" \
  "$fixture/trading-workspace-app" "$activation_state" <<'PY'
import json
import sys
from pathlib import Path

before, after = [json.loads(Path(path).read_text()) for path in sys.argv[1:3]]
app, state = sys.argv[3:]
expected_chain = f"{app}/docker/compose.yml,{app}/docker/compose.issuer-monitoring.yml,{state}/preserve.json"
flag = "TRADING_WORKSPACE_MARKET_DATA__EODHD__ENABLED"
assert len(before) == len(after) == 4
for old, new in zip(before, after):
    assert old["Name"] == new["Name"]
    assert old["Image"] == new["Image"], "Activation must retain the exact installed image"
    assert old["Mounts"] == new["Mounts"], "Data and consent mounts must stay unchanged"
    old_env = dict(entry.split("=", 1) for entry in old["Config"]["Env"])
    new_env = dict(entry.split("=", 1) for entry in new["Config"]["Env"])
    service = new["Config"]["Labels"]["com.docker.compose.service"]
    if service == "backend":
        assert old_env[flag] == "false" and new_env[flag] == "true"
        old_env[flag] = "true"
    assert old_env == new_env, "Only EODHD activation may change the environment"
    if service == "database":
        assert old["Id"] == new["Id"]
        assert old["Config"] == new["Config"]
    else:
        assert old["Id"] != new["Id"], "All application labels must reference the new generation"
        assert new["Config"]["Labels"]["com.docker.compose.project.config_files"] == expected_chain
PY
docker exec trading-workspace-backend-1 python -c \
  'import json, urllib.request; s=json.load(urllib.request.urlopen("http://127.0.0.1:8000/api/v1/market-data/providers/status", timeout=10)); assert s["enabled"] is True and s["configured"] is True and s["used_today"] == 0; print("Synthetic EODHD activation: enabled/configured, zero provider calls")'
test "$(docker exec trading-workspace-database-1 psql -At -U migration_test -d migration_test -c 'SELECT marker FROM deployment_probe')" = retained
test "$(docker exec trading-workspace-issuer-renderer-1 cat /state/ci-marker)" = retained
docker inspect --format '{{.Id}} {{.Image}}' trading-workspace-database-1 \
  trading-workspace-issuer-renderer-1 trading-workspace-backend-1 trading-workspace-frontend-1 > "$fixture/activation-launcher-before"
activation_launcher status
activation_launcher start
activation_launcher stop
activation_launcher start
activation_launcher status
docker inspect --format '{{.Id}} {{.Image}}' trading-workspace-database-1 \
  trading-workspace-issuer-renderer-1 trading-workspace-backend-1 trading-workspace-frontend-1 > "$fixture/activation-launcher-after"
cmp "$fixture/activation-launcher-before" "$fixture/activation-launcher-after"
docker exec trading-workspace-backend-1 python -c \
  'import json, urllib.request; s=json.load(urllib.request.urlopen("http://127.0.0.1:8000/api/v1/market-data/providers/status", timeout=10)); assert s["enabled"] is True and s["configured"] is True and s["used_today"] == 0'

# Exercise a real managed update after a download fails in prepare. The runtime
# egress guard remains active; only one build is interrupted, before invoking
# Docker. Recovery must return to the unchanged launcher for a real new update.
git -C "$fixture/trading-workspace-app" worktree add --detach "$fixture/future-release" HEAD
printf '%s\n' '0.0.491' > "$fixture/future-release/VERSION"
git -C "$fixture/future-release" -c user.name=CI -c user.email=ci@example.invalid \
  commit -am 'CI next release after explicit provider activation'
git -C "$fixture/future-release" tag v0.0.491
future_revision="$(git -C "$fixture/future-release" rev-parse HEAD)"
git clone --bare "$fixture/future-release" "$fixture/releases.git"
export TW_REAL_GIT="$(command -v git)"
export TW_RETRY_APP="$fixture/trading-workspace-app"
export TW_RETRY_RELEASES="$fixture/releases.git"
# The launcher still observes its required GitHub origin and checks the exact
# tag/commit. Only this fixture's fetch and publication check use its bare remote.
cat > "$fixture/bin/git" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
if [[ $# == 5 && "$1" == -C && "$2" == "$TW_RETRY_APP" && "$3" == fetch && "$4" == origin ]]; then
  exec "$TW_REAL_GIT" -C "$2" fetch "$TW_RETRY_RELEASES" "$5"
fi
if [[ $# == 7 && "$1" == -C && "$2" == "$TW_RETRY_APP" && "$3" == ls-remote && "$4" == --exit-code && "$5" == origin ]]; then
  exec "$TW_REAL_GIT" -C "$2" ls-remote --exit-code "$TW_RETRY_RELEASES" "$6" "$7"
fi
exec "$TW_REAL_GIT" "$@"
EOF
chmod 700 "$fixture/bin/git"
managed_effective_config() {
  local config_state="${1:-$activation_state}"
  ISSUER_RENDERER_SECCOMP_PATH="$fixture/trading-workspace-app/docker/issuer-renderer/seccomp_profile.json" \
    docker compose --project-name trading-workspace --env-file "$config_state/environment.env" \
      -f "$fixture/trading-workspace-app/docker/compose.yml" \
      -f "$fixture/trading-workspace-app/docker/compose.issuer-monitoring.yml" \
      -f "$config_state/preserve.json" config --format json
}
# Exercise the exact documented opt-in through the installed launcher. A release
# already installed with explicit false must still permit this deliberate change.
# No provider approval, general automation or notification setting may change.
gettex_old_state="$activation_state"
gettex_revision="$(cat "$gettex_old_state/revision")"
managed_effective_config "$gettex_old_state" > "$fixture/gettex-before-config.json"
docker inspect trading-workspace-database-1 trading-workspace-issuer-renderer-1 \
  trading-workspace-backend-1 trading-workspace-frontend-1 > "$fixture/gettex-before.json"
TW_RETRY_BUILD_TRACE="$fixture/gettex-build-trace" \
  TW_FAIL_NEXT_COMPOSE_BUILD="$fixture/no-gettex-build-failure" \
  activation_launcher update v0.0.490 "$gettex_revision" --enable-gettex \
  | tee "$fixture/gettex-opt-in.log"
grep -Fq 'Reusing' "$fixture/gettex-opt-in.log"
test "$(cat "$fixture/gettex-build-trace")" = real-migration
activation_state="$(cat "$fixture/trading-workspace-state/current-state")"
test "$activation_state" != "$gettex_old_state"
test "$(cat "$activation_state/gettex-opt-in")" = true
grep -Eq '^[0-9a-f]{64}  gettex-opt-in$' "$activation_state/inputs.sha256"
(cd "$activation_state" && sha256sum --check --status inputs.sha256)
(cd "$gettex_old_state" && sha256sum --check --status inputs.sha256)
cmp "$gettex_old_state/database-container" "$activation_state/database-container"
managed_effective_config > "$fixture/gettex-after-config.json"
docker inspect trading-workspace-database-1 trading-workspace-issuer-renderer-1 \
  trading-workspace-backend-1 trading-workspace-frontend-1 > "$fixture/gettex-after.json"
python3 - "$fixture" <<'PY'
import json
import sys
from pathlib import Path

fixture = Path(sys.argv[1])
before = json.loads((fixture / "gettex-before-config.json").read_text())
after = json.loads((fixture / "gettex-after-config.json").read_text())
flag = "TRADING_WORKSPACE_MARKET_DATA__REFRESH__AUTO_CONFIGURE_GETTEX"
old = before["services"]["backend"]["environment"]
new = after["services"]["backend"]["environment"]
assert old[flag] == "false" and new[flag] == "true"
assert new["TRADING_WORKSPACE_MARKET_DATA__REFRESH__AUTO_CONFIGURE"] == "false"
old[flag] = "true"
assert before == after, "The complete rendered configuration may differ only at the gettex switch"
previous = json.loads((fixture / "gettex-before.json").read_text())
current = json.loads((fixture / "gettex-after.json").read_text())
assert len(previous) == len(current) == 4
state = (fixture / "trading-workspace-state/current-state").read_text().strip()
chain = ",".join(
    str(path)
    for path in (
        fixture / "trading-workspace-app/docker/compose.yml",
        fixture / "trading-workspace-app/docker/compose.issuer-monitoring.yml",
        Path(state) / "preserve.json",
    )
)
for old, new in zip(previous, current):
    assert old["Name"] == new["Name"] and old["Image"] == new["Image"]
    assert old["Mounts"] == new["Mounts"] and old["HostConfig"] == new["HostConfig"]
    old_env = dict(entry.split("=", 1) for entry in old["Config"]["Env"])
    new_env = dict(entry.split("=", 1) for entry in new["Config"]["Env"])
    if new["Config"]["Labels"]["com.docker.compose.service"] == "backend":
        assert old_env[flag] == "false" and new_env[flag] == "true"
        old_env[flag] = "true"
    assert old_env == new_env
    if new["Config"]["Labels"]["com.docker.compose.service"] == "database":
        assert old["Id"] == new["Id"] and old["Config"] == new["Config"]
    else:
        assert old["Id"] != new["Id"]
        assert new["Config"]["Labels"]["com.docker.compose.project.config_files"] == chain
print("gettex opt-in changed exactly one effective setting; images, mounts and other settings retained")
print("gettex opt-in recreated all three application containers with current Compose provenance; database retained")
PY
docker exec trading-workspace-backend-1 python -c \
  'import json, urllib.request; s=json.load(urllib.request.urlopen("http://127.0.0.1:8000/api/v1/market-data/refresh/status", timeout=10)); assert s["settings"]["auto_configure"] is False and s["settings"]["auto_configure_gettex"] is True and s["settings"]["gettex_setup_enabled"] is True; assert s["enabled"] is False'
test "$(docker exec trading-workspace-database-1 psql -At -U migration_test -d migration_test -c 'SELECT marker FROM deployment_probe')" = retained
test "$(docker exec trading-workspace-issuer-renderer-1 cat /state/ci-marker)" = retained
# Repeating the opt-in must not deploy or create another state generation.
docker inspect --format '{{.Id}} {{.Image}}' trading-workspace-database-1 \
  trading-workspace-issuer-renderer-1 trading-workspace-backend-1 trading-workspace-frontend-1 > "$fixture/gettex-repeat-before"
gettex_generations="$(find "$fixture/trading-workspace-state/runs" -mindepth 1 -maxdepth 1 -type d | wc -l)"
TW_RETRY_BUILD_TRACE="$fixture/gettex-build-trace" \
  TW_FAIL_NEXT_COMPOSE_BUILD="$fixture/no-gettex-build-failure" \
  activation_launcher update v0.0.490 "$gettex_revision" --enable-gettex
test "$(cat "$fixture/gettex-build-trace")" = real-migration
test "$(cat "$fixture/trading-workspace-state/current-state")" = "$activation_state"
test "$gettex_generations" = "$(find "$fixture/trading-workspace-state/runs" -mindepth 1 -maxdepth 1 -type d | wc -l)"
docker inspect --format '{{.Id}} {{.Image}}' trading-workspace-database-1 \
  trading-workspace-issuer-renderer-1 trading-workspace-backend-1 trading-workspace-frontend-1 > "$fixture/gettex-repeat-after"
cmp "$fixture/gettex-repeat-before" "$fixture/gettex-repeat-after"
(cd "$activation_state" && sha256sum --check --status inputs.sha256)
activation_launcher status
echo 'Repeated gettex opt-in passed: no new generation, build, migration or container; current Compose provenance verified.'

cp "$ROOT/scripts/retry-linux-update.py" "$fixture/retry-linux-update.py"
cmp "$ROOT/scripts/trading-workspace.sh" "$TRADING_WORKSPACE_BIN_DIR/trading-workspace"
test -z "$(git -C "$fixture/trading-workspace-app" status --porcelain --untracked-files=all)"
cp "$fixture/trading-workspace-state/current-state" "$fixture/retry-old-pointer"
cp "$activation_state/inputs.sha256" "$fixture/retry-old-inputs.sha256"
docker inspect trading-workspace-database-1 trading-workspace-issuer-renderer-1 \
  trading-workspace-backend-1 trading-workspace-frontend-1 > "$fixture/retry-before.json"
managed_effective_config > "$fixture/retry-before-config.json"
export TW_RETRY_BUILD_TRACE="$fixture/retry-build-trace"
export TW_FAIL_NEXT_COMPOSE_BUILD="$fixture/fail-next-compose-build"
touch "$TW_FAIL_NEXT_COMPOSE_BUILD"
if activation_launcher update v0.0.491 "$future_revision" > "$fixture/retry-first-update.log" 2>&1; then
  echo 'Injected prepare download failure was not propagated' >&2; exit 1
fi
test "$(git -C "$fixture/trading-workspace-app" rev-parse HEAD)" = "$future_revision"
failed_attempt="$(cat "$fixture/trading-workspace-state/pending")"
for marker in prepared apply-started backups-verified migration-started deployed; do
  test ! -e "$failed_attempt/deployment/$marker"
done
grep -q 'Synthetic dependency download timeout' "$failed_attempt/deployment/operation.log"
test -f "$TW_FAIL_NEXT_COMPOSE_BUILD.consumed"
cmp "$fixture/retry-old-pointer" "$fixture/trading-workspace-state/current-state"
cmp "$fixture/retry-old-inputs.sha256" "$activation_state/inputs.sha256"
(cd "$activation_state" && sha256sum --check --status inputs.sha256)
if activation_launcher status > "$fixture/retry-pending-status.log" 2>&1; then
  echo 'Managed status accepted an unfinished update' >&2; exit 1
fi
docker inspect trading-workspace-database-1 trading-workspace-issuer-renderer-1 \
  trading-workspace-backend-1 trading-workspace-frontend-1 > "$fixture/retry-after-failure.json"
managed_effective_config > "$fixture/retry-after-failure-config.json"
python3 - "$fixture" "$activation_state" "$failed_attempt" <<'PY'
import hashlib
import json
import sys
from pathlib import Path

fixture, old, failed = map(Path, sys.argv[1:])
before = json.loads((fixture / "retry-before.json").read_text())
after = json.loads((fixture / "retry-after-failure.json").read_text())
assert len(before) == len(after) == 4
for expected, actual in zip(before, after):
    assert all(expected[field] == actual[field] for field in ("Id", "Image", "Config", "HostConfig", "Mounts"))
    assert actual["State"]["Running"] and actual["State"]["Health"]["Status"] == "healthy"
assert json.loads((fixture / "retry-before-config.json").read_text()) == json.loads(
    (fixture / "retry-after-failure-config.json").read_text()
)
assert failed.parent == fixture / "trading-workspace-state/runs"
assert (failed / "previous-state").read_text().strip() == str(old)
snapshots = {}
for directory in (old, failed):
    snapshots[str(directory)] = {
        str(path.relative_to(directory)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in directory.rglob("*") if path.is_file()
    }
(fixture / "retry-preserved-files.json").write_text(json.dumps(snapshots))
PY
test "$(docker exec trading-workspace-database-1 psql -At -U migration_test -d migration_test -c 'SELECT marker FROM deployment_probe')" = retained
test "$(docker exec trading-workspace-issuer-renderer-1 cat /state/ci-marker)" = retained

python3 "$fixture/retry-linux-update.py" retry v0.0.491 "$future_revision" --base "$fixture"
retry_state="$(cat "$fixture/trading-workspace-state/current-state")"
test "$(cat "$retry_state/gettex-opt-in")" = false
test "$retry_state" != "$activation_state"
test "$retry_state" != "$failed_attempt/deployment"
test ! -e "$fixture/trading-workspace-state/pending"
test ! -e "$fixture/trading-workspace-state/current-state.new"
test "$(cat "$failed_attempt/aborted-before-apply")" = "$failed_attempt"
test "$(cat "$(dirname "$retry_state")/completed")" = "$(dirname "$retry_state")"
for marker in prepared apply-started backups-verified migration-started deployed; do
  test -f "$retry_state/$marker"
done
test "$(git -C "$fixture/trading-workspace-app" rev-parse HEAD)" = "$future_revision"
test -z "$(git -C "$fixture/trading-workspace-app" status --porcelain --untracked-files=all)"
(cd "$retry_state" && sha256sum --check --status inputs.sha256)
(cd "$activation_state" && sha256sum --check --status inputs.sha256)
cmp "$fixture/retry-old-inputs.sha256" "$activation_state/inputs.sha256"
cmp "$activation_state/database-container" "$retry_state/database-container"
test "$(docker exec trading-workspace-database-1 psql -At -U migration_test -d migration_test -c 'SELECT marker FROM deployment_probe')" = retained
test "$(docker exec trading-workspace-issuer-renderer-1 cat /state/ci-marker)" = retained
activation_launcher status
docker inspect trading-workspace-database-1 trading-workspace-issuer-renderer-1 \
  trading-workspace-backend-1 trading-workspace-frontend-1 > "$fixture/retry-after-success.json"
managed_effective_config "$retry_state" > "$fixture/retry-after-success-config.json"
python3 - "$fixture" "$retry_state" <<'PY'
import hashlib
import json
import sys
from pathlib import Path

fixture, state = map(Path, sys.argv[1:])
assert (fixture / "retry-build-trace").read_text().splitlines() == [
    "build-timeout", "real-build", "real-migration"
]
for directory, entries in json.loads((fixture / "retry-preserved-files.json").read_text()).items():
    for relative, checksum in entries.items():
        assert hashlib.sha256((Path(directory) / relative).read_bytes()).hexdigest() == checksum, (
            "Recovery changed an existing deployment or failed-attempt file"
        )
before = json.loads((fixture / "retry-before.json").read_text())
after = json.loads((fixture / "retry-after-success.json").read_text())
assert len(before) == len(after) == 4
def settings(container):
    environment = dict(entry.split("=", 1) for entry in container["Config"]["Env"])
    return {key: value for key, value in environment.items()
            if key.startswith(("TRADING_WORKSPACE_", "POSTGRES_"))}
for expected, actual in zip(before, after):
    assert expected["Name"] == actual["Name"] and expected["Mounts"] == actual["Mounts"]
    assert actual["State"]["Running"] and actual["State"]["Health"]["Status"] == "healthy"
    assert settings(expected) == settings(actual)
    if actual["Config"]["Labels"]["com.docker.compose.service"] == "database":
        assert expected["Id"] == actual["Id"] and expected["Image"] == actual["Image"]
    else:
        assert expected["Id"] != actual["Id"] and expected["Image"] != actual["Image"]
environment = json.loads((state / "candidate.json").read_text())["services"]["backend"]["environment"]
assert environment["TRADING_WORKSPACE_POSITION_MONITORING__REVIEW_SCOPE"] == "INDICATIVE_ENTRY_V2"
assert environment["TRADING_WORKSPACE_POSITION_MONITORING__REVIEW_NOTIFICATIONS_ENABLED"] == "false"
assert environment["TRADING_WORKSPACE_MARKET_DATA__EODHD__ENABLED"] == "true"
assert environment["TRADING_WORKSPACE_MARKET_DATA__REFRESH__AUTO_CONFIGURE_GETTEX"] == "true"
assert environment["TRADING_WORKSPACE_MARKET_DATA__REFRESH__AUTO_CONFIGURE"] == "false"
old_config = json.loads((fixture / "retry-before-config.json").read_text())
new_config = json.loads((fixture / "retry-after-success-config.json").read_text())
old_state = Path((fixture / "retry-old-pointer").read_text().strip())
for config, generation in ((old_config, old_state), (new_config, state)):
    revision = (generation / "revision").read_text().strip()
    for service in ("backend", "frontend", "issuer-renderer"):
        value = config["services"][service]
        assert value.pop("image") == f"trading-workspace-{service}:migration-{revision}"
        assert value["build"]["labels"].pop("org.opencontainers.image.revision") == revision
assert old_config == new_config, "An ordinary follow-up update changed more than release image tags"
PY
docker exec trading-workspace-backend-1 python -c \
  'import json, urllib.request; s=json.load(urllib.request.urlopen("http://127.0.0.1:8000/api/v1/market-data/refresh/status", timeout=10))["settings"]; assert s["auto_configure"] is False and s["auto_configure_gettex"] is True and s["gettex_setup_enabled"] is True'
echo 'Same-release retry passed: preserved evidence/data/seals, real managed update and healthy launcher.'

# Retain the successful retry above and independently qualify a different target:
# installed v0.0.491, failed v0.0.492, published replacement v0.0.493.
printf '%s\n' '0.0.492' > "$fixture/future-release/VERSION"
git -C "$fixture/future-release" -c user.name=CI -c user.email=ci@example.invalid \
  commit -am 'CI release whose preparation will fail'
git -C "$fixture/future-release" tag v0.0.492
replacement_failed_revision="$(git -C "$fixture/future-release" rev-parse HEAD)"
printf '%s\n' '0.0.493' > "$fixture/future-release/VERSION"
git -C "$fixture/future-release" -c user.name=CI -c user.email=ci@example.invalid \
  commit -am 'CI separately published replacement release'
git -C "$fixture/future-release" tag v0.0.493
replacement_revision="$(git -C "$fixture/future-release" rev-parse HEAD)"
git -C "$fixture/future-release" push "$fixture/releases.git" refs/tags/v0.0.492 refs/tags/v0.0.493
replacement_old_state="$retry_state"
cp "$fixture/trading-workspace-state/current-state" "$fixture/replace-old-pointer"
cp "$replacement_old_state/inputs.sha256" "$fixture/replace-old-inputs.sha256"
docker inspect trading-workspace-database-1 trading-workspace-issuer-renderer-1 \
  trading-workspace-backend-1 trading-workspace-frontend-1 > "$fixture/replace-before.json"
managed_effective_config "$replacement_old_state" > "$fixture/replace-before-config.json"
export TW_RETRY_BUILD_TRACE="$fixture/replace-build-trace"
export TW_FAIL_NEXT_COMPOSE_BUILD="$fixture/fail-replacement-compose-build"
touch "$TW_FAIL_NEXT_COMPOSE_BUILD"
if activation_launcher update v0.0.492 "$replacement_failed_revision" > "$fixture/replace-first-update.log" 2>&1; then
  echo 'Replacement fixture did not fail during the first preparation' >&2; exit 1
fi
replacement_failed_attempt="$(cat "$fixture/trading-workspace-state/pending")"
test "$(git -C "$fixture/trading-workspace-app" rev-parse HEAD)" = "$replacement_failed_revision"
test "$(cat "$replacement_failed_attempt/previous-state")" = "$replacement_old_state"
test "$(cat "$replacement_failed_attempt/previous-revision")" = "$future_revision"
test "$(cat "$replacement_failed_attempt/target-revision")" = "$replacement_failed_revision"
for marker in prepared apply-started backups-verified migration-started deployed; do
  test ! -e "$replacement_failed_attempt/deployment/$marker"
done
grep -q 'Synthetic dependency download timeout' "$replacement_failed_attempt/deployment/operation.log"
test -f "$TW_FAIL_NEXT_COMPOSE_BUILD.consumed"
cmp "$fixture/replace-old-pointer" "$fixture/trading-workspace-state/current-state"
cmp "$fixture/replace-old-inputs.sha256" "$replacement_old_state/inputs.sha256"
(cd "$replacement_old_state" && sha256sum --check --status inputs.sha256)
if activation_launcher status > "$fixture/replace-pending-status.log" 2>&1; then
  echo 'Managed status accepted the unfinished replacement fixture' >&2; exit 1
fi
docker inspect trading-workspace-database-1 trading-workspace-issuer-renderer-1 \
  trading-workspace-backend-1 trading-workspace-frontend-1 > "$fixture/replace-after-failure.json"
managed_effective_config "$replacement_old_state" > "$fixture/replace-after-failure-config.json"
python3 - "$fixture" "$replacement_old_state" "$replacement_failed_attempt" "$failed_attempt" <<'PY'
import hashlib
import json
import sys
from pathlib import Path

fixture, old, failed, earlier_failed = map(Path, sys.argv[1:])
before = json.loads((fixture / "replace-before.json").read_text())
after = json.loads((fixture / "replace-after-failure.json").read_text())
assert len(before) == len(after) == 4
for expected, actual in zip(before, after):
    assert all(expected[field] == actual[field] for field in ("Id", "Image", "Config", "HostConfig", "Mounts"))
    assert actual["State"]["Running"] and actual["State"]["Health"]["Status"] == "healthy"
assert json.loads((fixture / "replace-before-config.json").read_text()) == json.loads(
    (fixture / "replace-after-failure-config.json").read_text()
)
snapshots = {}
for directory in (old, failed, earlier_failed):
    snapshots[str(directory)] = {
        str(path.relative_to(directory)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in directory.rglob("*") if path.is_file()
    }
(fixture / "replace-preserved-files.json").write_text(json.dumps(snapshots))
PY
python3 "$fixture/retry-linux-update.py" replace v0.0.492 "$replacement_failed_revision" \
  v0.0.493 "$replacement_revision" --base "$fixture"
replacement_state="$(cat "$fixture/trading-workspace-state/current-state")"
test "$replacement_state" != "$replacement_old_state"
test "$replacement_state" != "$replacement_failed_attempt/deployment"
test "$(cat "$replacement_failed_attempt/aborted-before-apply")" = "$replacement_failed_attempt"
test "$(cat "$(dirname "$replacement_state")/completed")" = "$(dirname "$replacement_state")"
test "$(cat "$replacement_state/revision")" = "$replacement_revision"
test "$(git -C "$fixture/trading-workspace-app" rev-parse HEAD)" = "$replacement_revision"
test -z "$(git -C "$fixture/trading-workspace-app" status --porcelain --untracked-files=all)"
test ! -e "$fixture/trading-workspace-state/pending"
test ! -e "$fixture/trading-workspace-state/current-state.new"
for marker in prepared apply-started backups-verified migration-started deployed; do
  test -f "$replacement_state/$marker"
  test ! -e "$replacement_failed_attempt/deployment/$marker"
done
(cd "$replacement_state" && sha256sum --check --status inputs.sha256)
(cd "$replacement_old_state" && sha256sum --check --status inputs.sha256)
cmp "$fixture/replace-old-inputs.sha256" "$replacement_old_state/inputs.sha256"
cmp "$replacement_old_state/database-container" "$replacement_state/database-container"
test "$(docker exec trading-workspace-database-1 psql -At -U migration_test -d migration_test -c 'SELECT marker FROM deployment_probe')" = retained
test "$(docker exec trading-workspace-issuer-renderer-1 cat /state/ci-marker)" = retained
activation_launcher status
docker inspect trading-workspace-database-1 trading-workspace-issuer-renderer-1 \
  trading-workspace-backend-1 trading-workspace-frontend-1 > "$fixture/replace-after-success.json"
python3 - "$fixture" "$replacement_old_state" "$replacement_failed_attempt" "$replacement_state" <<'PY'
import hashlib
import json
import sys
from pathlib import Path

fixture, old, failed, state = map(Path, sys.argv[1:])
assert (fixture / "replace-build-trace").read_text().splitlines() == [
    "build-timeout", "real-build", "real-migration"
]
for directory, entries in json.loads((fixture / "replace-preserved-files.json").read_text()).items():
    for relative, checksum in entries.items():
        assert hashlib.sha256((Path(directory) / relative).read_bytes()).hexdigest() == checksum, (
            "Replacement changed an existing deployment or failed-attempt file"
        )
evidence = list(failed.glob("retry-*.json"))
assert len(evidence) == 1
record = json.loads(evidence[0].read_text())
assert record["old_revision"] == (old / "revision").read_text().strip()
assert record["target_tag"] == "v0.0.492"
assert record["target_revision"] == (failed / "target-revision").read_text().strip()
assert record["replacement_tag"] == "v0.0.493"
assert record["replacement_revision"] == (state / "revision").read_text().strip()
assert record["replacement_tag_object"] == record["replacement_revision"]
before = json.loads((fixture / "replace-before.json").read_text())
after = json.loads((fixture / "replace-after-success.json").read_text())
assert len(before) == len(after) == 4
def settings(container):
    environment = dict(entry.split("=", 1) for entry in container["Config"]["Env"])
    return {key: value for key, value in environment.items()
            if key.startswith(("TRADING_WORKSPACE_", "POSTGRES_"))}
for expected, actual in zip(before, after):
    assert expected["Name"] == actual["Name"] and expected["Mounts"] == actual["Mounts"]
    assert actual["State"]["Running"] and actual["State"]["Health"]["Status"] == "healthy"
    assert settings(expected) == settings(actual)
    if actual["Config"]["Labels"]["com.docker.compose.service"] == "database":
        assert expected["Id"] == actual["Id"] and expected["Image"] == actual["Image"]
    else:
        assert expected["Id"] != actual["Id"] and expected["Image"] != actual["Image"]
environment = json.loads((state / "candidate.json").read_text())["services"]["backend"]["environment"]
assert environment["TRADING_WORKSPACE_POSITION_MONITORING__REVIEW_SCOPE"] == "INDICATIVE_ENTRY_V2"
assert environment["TRADING_WORKSPACE_POSITION_MONITORING__REVIEW_NOTIFICATIONS_ENABLED"] == "false"
assert environment["TRADING_WORKSPACE_MARKET_DATA__EODHD__ENABLED"] == "true"
PY
echo 'Bounded defaults, review/EODHD activation, same-release retry and published replacement passed: real builds/migrations, preserved data/consent/evidence and healthy launcher.'
