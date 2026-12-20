#!/usr/bin/env bash
# export_ridescapes.sh - build a single-file migration bundle for Ridescapes.
#
# What is exported:
#   - /home/ubuntu/ridescape            (code, .venv, node_modules, .next, media, data)
#   - /home/ubuntu/.nvm                 (Node 20.20.1 used by ridescapes-web.service)
#   - PostgreSQL 16 dumps               (ridescapes, ridescapes_test) + role credential
#   - Redis RDB snapshot
#   - nginx ridescapes.fit vhost, systemd units, ridescapes Let's Encrypt material
#   - restore.sh, MANIFEST.txt, RESTORE.md, SHA256SUMS
#
# Not exported (by design):
#   - Docker: Ridescapes is NOT running in Docker on this host. The containers here
#     belong to unrelated projects.
#   - The cybersecai.cloud nginx vhost/certificate (separate site on this host).
#   - DNS records, public IP, cloud firewall/security-group rules (external).
#
# Usage:
#   sudo ./scripts/export_ridescapes.sh --remote ubuntu@NEW_HOST:/home/ubuntu/ridescapes.tar.gz
#   sudo ./scripts/export_ridescapes.sh --output /mnt/backup/ridescapes.tar.gz
#   sudo ./scripts/export_ridescapes.sh --stdout > ridescapes.tar.gz
#   sudo ./scripts/export_ridescapes.sh --dry-run
#
# Options:
#   --output PATH        Write the bundle to PATH (default /home/ubuntu/<bundle>.tar.gz)
#   --remote HOST:PATH   Stream the bundle over SSH; PATH is one file on the target
#   --stdout             Write the compressed bundle to stdout (logs go to stderr)
#   --encrypt            Encrypt with AES-256-CBC/PBKDF2 (passphrase from
#                        RIDESCAPES_PASSPHRASE, or prompt)
#   --no-quiesce         Leave ridescapes-api/web running during export
#   --skip-test-db       Do not include the ridescapes_test database
#   --allow-tight-disk   Proceed even if local free space looks insufficient
#   --force-output       Overwrite an existing local output file (or remote file)
#   --dry-run            Print the plan and exit without stopping anything
#   -h, --help
#
# SECURITY: the bundle contains the TLS private key, RS_SECRET_KEY, and the
# PostgreSQL SCRAM verifier. Keep it mode 0600 and prefer --encrypt.
set -Eeuo pipefail

# The systemd units and restore path are hardcoded to these locations.
APP_USER="ubuntu"
APP_DIR="/home/ubuntu/ridescape"
NVM_DIR="/home/ubuntu/.nvm"
APP_SERVICES=(ridescapes-api.service ridescapes-web.service)
STAMP="$(date +%Y%m%d-%H%M%S)"
BUNDLE_NAME="ridescapes-migration-${STAMP}"
DEFAULT_OUTPUT="/home/ubuntu/${BUNDLE_NAME}.tar.gz"

MODE="local"          # local | remote | stdout
MODE_EXPLICIT=0
OUTPUT="$DEFAULT_OUTPUT"
REMOTE_SPEC=""
REMOTE_HOST=""
REMOTE_PATH=""
ENCRYPT=0
QUIESCE=1
SKIP_TEST_DB=0
TIGHT_DISK=0
FORCE_OUTPUT=0
DRY_RUN=0

STAGE=""
ROOT=""
SERVICES_STOPPED=0
OUT_PARTIAL=""
REMOTE_PARTIAL=""
PG_DBS=()

log()  { printf '%s\n' "$*" >&2; }
warn() { printf 'WARN: %s\n' "$*" >&2; }
die()  { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

usage() {
  sed -n '2,45p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

cleanup() {
  local rc=$?
  trap - EXIT INT TERM
  restart_services
  if [[ -n "$STAGE" && -d "$STAGE" ]]; then
    rm -rf -- "$STAGE" || true
  fi
  if (( rc != 0 )); then
    if [[ -n "$OUT_PARTIAL" && -f "$OUT_PARTIAL" ]]; then
      rm -f -- "$OUT_PARTIAL" || true
    fi
    if [[ -n "$REMOTE_PARTIAL" && -n "$REMOTE_HOST" ]]; then
      ssh -o BatchMode=yes -o ConnectTimeout=5 "$REMOTE_HOST" \
        "rm -f -- '$REMOTE_PARTIAL'" >/dev/null 2>&1 || true
    fi
  fi
  exit "$rc"
}
trap cleanup EXIT

restart_services() {
  if (( SERVICES_STOPPED == 1 )); then
    log "Restarting application services..."
    systemctl start ridescapes-api.service  || warn "could not start ridescapes-api.service"
    sleep 1
    systemctl start ridescapes-web.service  || warn "could not start ridescapes-web.service"
    if systemctl is-active --quiet ridescapes-api.service &&
       systemctl is-active --quiet ridescapes-web.service; then
      log "Application services are running again."
    else
      warn "one or more application services are not active; check: systemctl status ridescapes-api ridescapes-web"
    fi
    SERVICES_STOPPED=0
  fi
}

require_cmd() {
  command -v "$1" >/dev/null 2>&1 || die "required command not found: $1"
}

set_mode() {
  local new=$1
  if (( MODE_EXPLICIT == 1 )) && [[ "$MODE" != "$new" ]]; then
    die "--output, --remote and --stdout are mutually exclusive"
  fi
  MODE="$new"
  MODE_EXPLICIT=1
}

parse_args() {
  while (( $# > 0 )); do
    case "$1" in
      --output)
        [[ $# -ge 2 ]] || die "--output requires a path"
        set_mode local
        OUTPUT="$2"
        shift 2
        ;;
      --remote)
        [[ $# -ge 2 ]] || die "--remote requires [user@]host:/absolute/path"
        set_mode remote
        REMOTE_SPEC="$2"
        shift 2
        ;;
      --stdout)
        set_mode stdout
        shift
        ;;
      --encrypt)        ENCRYPT=1; shift ;;
      --no-quiesce)     QUIESCE=0; shift ;;
      --skip-test-db)   SKIP_TEST_DB=1; shift ;;
      --allow-tight-disk) TIGHT_DISK=1; shift ;;
      --force-output)   FORCE_OUTPUT=1; shift ;;
      --dry-run)        DRY_RUN=1; shift ;;
      -h|--help)        usage; exit 0 ;;
      *) die "unknown option: $1 (try --help)" ;;
    esac
  done
}

resolve_output() {
  case "$MODE" in
    local)
      if [[ "$OUTPUT" == */ ]]; then
        OUTPUT="${OUTPUT}${BUNDLE_NAME}.tar.gz"
      fi
      OUTPUT="$(realpath -m -- "$OUTPUT")"
      if (( ENCRYPT == 1 )) && [[ "$OUTPUT" != *.enc ]]; then
        OUTPUT="${OUTPUT}.enc"
      fi
      if [[ "$OUTPUT" == "$APP_DIR"/* ]]; then
        die "refusing to write the bundle inside the application directory: $OUTPUT"
      fi
      if [[ -e "$OUTPUT" ]] && (( FORCE_OUTPUT == 0 )); then
        die "output already exists: $OUTPUT (use --force-output or choose another path)"
      fi
      mkdir -p -- "$(dirname "$OUTPUT")"
      ;;
    remote)
      [[ "$REMOTE_SPEC" == *:* ]] || die "--remote must look like [user@]host:/absolute/path"
      REMOTE_HOST="${REMOTE_SPEC%%:*}"
      REMOTE_PATH="${REMOTE_SPEC#*:}"
      [[ "$REMOTE_HOST" =~ ^[A-Za-z0-9_.@-]+$ ]] \
        || die "unsupported characters in SSH host: $REMOTE_HOST"
      [[ "$REMOTE_PATH" =~ ^/[A-Za-z0-9._/-]*$ ]] \
        || die "remote path must be absolute and contain only [A-Za-z0-9._/-]: $REMOTE_PATH"
      if [[ "$REMOTE_PATH" == */ ]]; then
        REMOTE_PATH="${REMOTE_PATH}${BUNDLE_NAME}.tar.gz"
      fi
      if (( ENCRYPT == 1 )) && [[ "$REMOTE_PATH" != *.enc ]]; then
        REMOTE_PATH="${REMOTE_PATH}.enc"
      fi
      ;;
    stdout)
      if (( ENCRYPT == 1 )) && [[ ! -t 0 && -z "${RIDESCAPES_PASSPHRASE:-}" ]]; then
        die "set RIDESCAPES_PASSPHRASE when using --stdout --encrypt non-interactively"
      fi
      ;;
  esac
}

preflight() {
  [[ "${EUID:-$(id -u)}" -eq 0 ]] || die "run as root: sudo $0 ..."
  [[ -d "$APP_DIR" ]] || die "application directory not found: $APP_DIR"
  [[ -f "$APP_DIR/.env" ]] || die "missing $APP_DIR/.env"
  [[ -x "$APP_DIR/backend/.venv/bin/uvicorn" ]] || die "missing backend virtualenv"
  [[ -d "$APP_DIR/frontend/.next" ]] || die "missing frontend .next build"
  id "$APP_USER" >/dev/null 2>&1 || die "user '$APP_USER' does not exist"

  # shellcheck disable=SC1091
  . /etc/os-release
  if [[ "${ID:-}" != "ubuntu" || "${VERSION_ID:-}" != "24.04" ]]; then
    warn "source is ${PRETTY_NAME:-unknown}; bundle is supported for Ubuntu 24.04 x86_64"
  fi
  [[ "$(uname -m)" == "x86_64" ]] || die "source architecture is $(uname -m); bundle assumes x86_64"

  local cmd
  for cmd in tar gzip sha256sum openssl sudo systemctl pg_dump pg_restore psql redis-cli nginx certbot dpkg-query du df realpath sed awk; do
    require_cmd "$cmd"
  done

  systemctl cat ridescapes-api.service >/dev/null 2>&1 || die "ridescapes-api.service not found"
  systemctl cat ridescapes-web.service >/dev/null 2>&1 || die "ridescapes-web.service not found"
  systemctl is-active --quiet nginx.service || die "nginx is not running"
  pg_isready -q || die "PostgreSQL is not accepting connections"
  [[ "$(redis-cli ping 2>/dev/null)" == "PONG" ]] || die "Redis is not responding"

  if [[ "$MODE" == "remote" ]]; then
    log "Checking SSH connectivity to $REMOTE_HOST ..."
    ssh -o ConnectTimeout=10 "$REMOTE_HOST" true \
      || die "cannot SSH to $REMOTE_HOST (use an SSH key or run interactively)"
    local rdir
    rdir="$(dirname -- "$REMOTE_PATH")"
    ssh -o ConnectTimeout=10 "$REMOTE_HOST" \
      "test -d '$rdir' || mkdir -p -- '$rdir'; test -w '$rdir'" \
      || die "remote directory is not writable: $rdir"
    if ssh -o ConnectTimeout=10 "$REMOTE_HOST" "test -e '$REMOTE_PATH'"; then
      (( FORCE_OUTPUT == 1 )) || die "remote file already exists: $REMOTE_PATH (use --force-output)"
    fi
  fi

  # Local disk estimate: app + nvm compress, but leave a generous margin for the
  # gzip stream and the database dumps staged in /tmp.
  if [[ "$MODE" == "local" ]]; then
    local src_bytes est_mb avail_mb
    src_bytes="$(du -sb -- "$APP_DIR" "$NVM_DIR" 2>/dev/null | awk '{s+=$1} END{print s+0}')"
    est_mb=$(( src_bytes / 1048576 / 2 + 300 ))
    avail_mb="$(df -Pm -- "$(dirname -- "$OUTPUT")" | awk 'NR==2 {print $4}')"
    log "Estimated bundle space: ~${est_mb} MB; available: ${avail_mb} MB"
    if (( avail_mb < est_mb )); then
      if (( TIGHT_DISK == 1 )); then
        warn "free space is tight; continuing because --allow-tight-disk was given"
      elif (( DRY_RUN == 1 )); then
        warn "dry run: a local bundle would need about ${est_mb} MB, only ${avail_mb} MB free"
      else
        die "not enough free space for a local bundle. Use --remote HOST:PATH or --stdout, point --output at larger storage, or pass --allow-tight-disk."
      fi
    fi
  fi
}

print_plan() {
  local db_list
  db_list="$(sudo -u postgres psql -Atc "select datname from pg_database where datname in ('ridescapes','ridescapes_test') order by 1" | paste -sd, -)"
  log "Ridescapes export plan"
  log "  Bundle name : ${BUNDLE_NAME}"
  case "$MODE" in
    local)  log "  Destination : ${OUTPUT}" ;;
    remote) log "  Destination : ${REMOTE_HOST}:${REMOTE_PATH}" ;;
    stdout) log "  Destination : stdout" ;;
  esac
  log "  App         : ${APP_DIR} ($(du -sh -- "$APP_DIR" | cut -f1))"
  log "  Node        : ${NVM_DIR} ($(du -sh -- "$NVM_DIR" | cut -f1))"
  log "  Databases   : ${db_list:-none}"
  log "  Redis keys  : $(redis-cli dbsize)"
  log "  Services    : ${APP_SERVICES[*]}"
  log "  Quiesce     : $([[ $QUIESCE -eq 1 ]] && echo yes || echo no)"
  log "  Encryption  : $([[ $ENCRYPT -eq 1 ]] && echo yes || echo no)"
  log "  Includes    : app dir, .nvm, PostgreSQL dumps, Redis RDB, systemd units,"
  log "                nginx ridescapes.fit vhost, ridescapes Let's Encrypt material."
  log "  Excludes    : Docker and unrelated containers, cybersecai.cloud vhost/cert,"
  log "                rebuildable caches (.next/cache, __pycache__, .pytest_cache),"
  log "                PostgreSQL/Redis package configs, DNS and firewall rules."
}

setup_passphrase() {
  (( ENCRYPT == 1 )) || return 0
  if [[ -n "${RIDESCAPES_PASSPHRASE:-}" ]]; then
    export RIDESCAPES_PASSPHRASE
    return 0
  fi
  [[ -t 0 ]] || die "set RIDESCAPES_PASSPHRASE when not running interactively"
  local p1 p2
  read -r -s -p "Bundle passphrase: " p1; echo >&2
  read -r -s -p "Repeat passphrase: " p2; echo >&2
  [[ -n "$p1" && "$p1" == "$p2" ]] || die "passphrases are empty or do not match"
  export RIDESCAPES_PASSPHRASE="$p1"
}

stop_services() {
  if (( QUIESCE == 0 )); then
    warn "leaving application services running (--no-quiesce); files uploaded during export may be missed"
    return 0
  fi
  local any=0 svc
  for svc in "${APP_SERVICES[@]}"; do
    if systemctl is-active --quiet "$svc"; then any=1; fi
  done
  if (( any == 1 )); then
    log "Stopping ${APP_SERVICES[*]} for a consistent snapshot (brief downtime)..."
    systemctl stop ridescapes-web.service
    systemctl stop ridescapes-api.service
    SERVICES_STOPPED=1
    log "Application services stopped."
  else
    warn "application services were already inactive"
  fi
}

dump_database() {
  local db=$1 dest=$2
  log "Dumping PostgreSQL database '$db' ..."
  sudo -u postgres pg_dump -Fc \
    --no-owner --no-acl --no-comments \
    --exclude-table-data=public.spatial_ref_sys \
    -d "$db" > "$dest"
  [[ -s "$dest" ]] || die "database dump is empty: $db"
}

dump_redis() {
  local dest=$1 keys
  keys="$(redis-cli dbsize)"
  printf '%s\n' "$keys" > "$ROOT/db/expected_redis_dbsize.txt"
  log "Saving Redis RDB snapshot (dbsize=${keys}) ..."
  redis-cli BGSAVE >/dev/null
  local i inprog status
  inprog=1
  status=""
  for i in $(seq 1 60); do
    inprog="$(redis-cli info persistence | tr -d '\r' | awk -F: '/^rdb_bgsave_in_progress:/{print $2}')"
    status="$(redis-cli info persistence | tr -d '\r' | awk -F: '/^rdb_last_bgsave_status:/{print $2}')"
    if [[ "$inprog" == "0" && "$status" == "ok" ]]; then
      break
    fi
    sleep 0.5
  done
  [[ "$inprog" == "0" && "$status" == "ok" ]] || die "Redis BGSAVE did not complete successfully"
  if [[ -f /var/lib/redis/dump.rdb ]]; then
    cp -a -- /var/lib/redis/dump.rdb "$dest"
  elif (( keys == 0 )); then
    warn "Redis has 0 keys and no dump.rdb; the restore will start with an empty Redis"
  else
    die "Redis has ${keys} keys but /var/lib/redis/dump.rdb was not found"
  fi
}

write_role_sql() {
  local dest=$1
  {
    cat <<'SQL'
DO $do$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'ridescapes') THEN
    CREATE ROLE ridescapes LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS INHERIT;
  END IF;
END
$do$;
SQL
    sudo -u postgres psql -Atc \
      "SELECT 'ALTER ROLE ridescapes WITH LOGIN PASSWORD ' || quote_literal(rolpassword) || ';'
         FROM pg_authid WHERE rolname = 'ridescapes';"
  } > "$dest"
  grep -q '^ALTER ROLE ridescapes WITH LOGIN PASSWORD ' "$dest" \
    || die "could not capture the ridescapes role password verifier"
  chmod 600 "$dest"
}

write_db_metadata() {
  local dest=$1
  sudo -u postgres psql -d ridescapes -At -F '|' > "$dest" <<'SQL'
SELECT 'routes', count(*) FROM routes
UNION ALL SELECT 'route_sections', count(*) FROM route_sections
UNION ALL SELECT 'route_stops', count(*) FROM route_stops
UNION ALL SELECT 'route_versions', count(*) FROM route_versions
UNION ALL SELECT 'nature_stops', count(*) FROM nature_stops
UNION ALL SELECT 'nature_guidance', count(*) FROM nature_guidance
UNION ALL SELECT 'heritage_stops', count(*) FROM heritage_stops
UNION ALL SELECT 'heritage_stories', count(*) FROM heritage_stories
UNION ALL SELECT 'users', count(*) FROM users
UNION ALL SELECT 'profiles', count(*) FROM profiles
UNION ALL SELECT 'media_assets', count(*) FROM media_assets
UNION ALL SELECT 'bicycle_parking', count(*) FROM bicycle_parking
UNION ALL SELECT 'cycling_path_segments', count(*) FROM cycling_path_segments
UNION ALL SELECT 'map_layers', count(*) FROM map_layers
UNION ALL SELECT 'data_sources', count(*) FROM data_sources
ORDER BY 1;
SQL
  sudo -u postgres psql -d ridescapes -Atc 'SELECT version_num FROM alembic_version' \
    > "$ROOT/db/alembic_version.txt"
  sudo -u postgres psql -d ridescapes -At -F '|' > "$ROOT/db/spatial_ref_sys.txt" <<'SQL'
SELECT count(*),
       md5(string_agg(srid::text || '|' || coalesce(auth_name,'') || '|' ||
           coalesce(auth_srid::text,'') || '|' || coalesce(srtext,'') || '|' ||
           coalesce(proj4text,''), E'\n' ORDER BY srid))
FROM spatial_ref_sys;
SQL
  sudo -u postgres psql -At -F '|' > "$ROOT/db/database_properties.txt" <<'SQL'
SELECT datname, pg_encoding_to_char(encoding), datcollate, datctype
FROM pg_database
WHERE datname IN ('ridescapes', 'ridescapes_test')
ORDER BY datname;
SQL
}

copy_config_material() {
  local paths=(
    /etc/systemd/system/ridescapes-api.service
    /etc/systemd/system/ridescapes-web.service
    /etc/nginx/sites-available/ridescapes.fit
    /etc/letsencrypt/accounts
    /etc/letsencrypt/live/ridescapes.fit
    /etc/letsencrypt/archive/ridescapes.fit
    /etc/letsencrypt/renewal/ridescapes.fit.conf
    /etc/letsencrypt/options-ssl-nginx.conf
    /etc/letsencrypt/ssl-dhparams.pem
    /etc/letsencrypt/renewal-hooks/deploy/reload-nginx.sh
  )
  local p
  for p in "${paths[@]}"; do
    [[ -e "$p" || -L "$p" ]] || die "missing configuration path: $p"
  done
  log "Copying systemd, nginx and Let's Encrypt configuration ..."
  ( cd "$ROOT/payload" && cp -a --parents "${paths[@]}" . )
  install -d -m 755 "$ROOT/payload/var/www/certbot"
}

write_restore_md() {
  local target="${REMOTE_PATH:-$OUTPUT}"
  cat > "$ROOT/RESTORE.md" <<EOF
# Ridescapes migration bundle

Created: $(date -u '+%Y-%m-%d %H:%M:%S UTC')
Source:  $(hostname) $(hostname -I 2>/dev/null | xargs)
Bundle:  ${BUNDLE_NAME}

This is a single-file export of the Ridescapes production stack:
Next.js + FastAPI under systemd, nginx TLS reverse proxy, PostgreSQL 16 + PostGIS,
Redis, the Node 20 toolchain, and the ridescapes.fit Let's Encrypt material.

## Prerequisites on the target

- Ubuntu 24.04 LTS, x86_64
- User \`ubuntu\` exists and can sudo
- Outbound internet access for \`apt-get\`
- Enough free disk: the extracted payload is about $(du -sb -- "$APP_DIR" "$NVM_DIR" | awk '{s+=$1} END{printf "%.1f GB", s/1073741824}') plus database dumps

## 1. Extract

    tar -xzf ${BUNDLE_NAME}.tar.gz
    cd ${BUNDLE_NAME}

If the file ends in \`.enc\`, decrypt while extracting:

    openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -md sha256 \\
      -in ${BUNDLE_NAME}.tar.gz.enc | tar -xzf -

## 2. Restore

    sudo ./restore.sh

If the target already has a Ridescapes install, database, or the Node 20.20.1
directory, the script refuses to continue. Re-run with:

    sudo ./restore.sh --force

Existing data is moved or dumped into /var/backups/ridescapes-restore-<timestamp>
before replacement.

Useful options:

    --skip-test-db   do not restore the ridescapes_test database
    --skip-apt       assume postgresql-16, postgis, redis-server, nginx, certbot, curl exist
    --force          replace existing app/database/node install (with backups)

## 3. External cutover (not automated)

The bundle cannot move DNS or cloud firewall rules.

1. Point A records for \`ridescapes.fit\` and \`www.ridescapes.fit\` at the new host.
2. Allow inbound TCP 80 and 443 (and 22 for administration) in the cloud
   security group. If ufw is enabled on the target, run:
       sudo ufw allow 80/tcp
       sudo ufw allow 443/tcp
3. After DNS resolves to the new host, verify certificate renewal:
       sudo certbot renew --dry-run
       systemctl status certbot.timer
4. Check the public site:
       https://ridescapes.fit/api/v1/health

The copied certificate is valid until $(sudo openssl x509 -in /etc/letsencrypt/live/ridescapes.fit/fullchain.pem -noout -enddate 2>/dev/null | cut -d= -f2 || echo 'see certbot certificates').
Renewal requires DNS to point at the new host and port 80 to be reachable.

## 4. Verify

    systemctl status ridescapes-api.service ridescapes-web.service nginx
    curl -fsS http://127.0.0.1:8000/healthz
    curl -fsS --resolve ridescapes.fit:443:127.0.0.1 https://ridescapes.fit/api/v1/health

## Security

The bundle contains the TLS private key, the app \`RS_SECRET_KEY\`, and the
PostgreSQL SCRAM verifier. Keep it mode 0600, prefer \`--encrypt\`, and delete it
after a successful migration.

## Not in the bundle

- Docker: Ridescapes does not run in Docker on the source host. The containers
  there belong to other projects.
- The \`cybersecai.cloud\` nginx vhost and certificate: a separate site.
- PostgreSQL/Redis package configuration (stock Ubuntu 24.04 defaults).
- DNS, public IP, and cloud firewall rules.

Source destination recorded at export time: ${target}
EOF
}

write_manifest() {
  local db_sizes
  db_sizes="$(sudo -u postgres psql -At -F '|' -c "select datname, pg_size_pretty(pg_database_size(datname)) from pg_database where datname in ('ridescapes','ridescapes_test') order by 1" | paste -sd, - | sed 's/,/, /g')"
  cat > "$ROOT/MANIFEST.txt" <<EOF
RIDESCAPES MIGRATION BUNDLE
===========================
Bundle format : 1
Bundle name   : ${BUNDLE_NAME}
Created (UTC) : $(date -u '+%Y-%m-%d %H:%M:%S')
Source host   : $(hostname)
Source addrs  : $(hostname -I 2>/dev/null | xargs)
Source OS     : ${PRETTY_NAME:-unknown} ($(uname -m), kernel $(uname -r))
Timezone      : $(timedatectl show -p Timezone --value 2>/dev/null || cat /etc/timezone 2>/dev/null || echo unknown)
App user      : ${APP_USER} (uid=$(id -u "$APP_USER"), gid=$(id -g "$APP_USER"))
App directory : ${APP_DIR}
Public site   : https://ridescapes.fit (DNS is external)

COMPONENTS
----------
- ridescapes-api.service : FastAPI/uvicorn 127.0.0.1:8000
- ridescapes-web.service : Next.js 127.0.0.1:3000
- nginx                  : TLS termination + reverse proxy 443 -> 127.0.0.1:3000
- PostgreSQL             : $(psql --version 2>/dev/null || echo unknown)
- PostGIS                : $(sudo -u postgres psql -d ridescapes -Atc "select extversion from pg_extension where extname = 'postgis'")
- Redis                  : $(redis-server --version 2>/dev/null | cut -d' ' -f1-3 || echo unknown)
- certbot                : $(certbot --version 2>&1 || echo unknown)
- Python venv            : $("$APP_DIR/backend/.venv/bin/python" --version 2>&1)
- Node (nvm)             : $("$NVM_DIR/versions/node/v20.20.1/bin/node" --version 2>&1)
- Next.js                : $(sed -n 's/.*"next": "\([^"]*\)".*/\1/p' "$APP_DIR/frontend/package.json" | head -1)
- ClamAV                 : not installed; with RS_MEDIA_SKIP_SCAN=false uploads are
                           recorded as pending/no_scanner and still served (same as source)

SERVICE STATE AT EXPORT
-----------------------
$(for svc in "${APP_SERVICES[@]}" nginx.service postgresql.service redis-server.service certbot.timer; do
    printf '%-28s enabled=%-8s active=%s\n' "$svc" "$(systemctl is-enabled "$svc" 2>/dev/null || echo unknown)" "$(systemctl is-active "$svc" 2>/dev/null || echo unknown)"
  done)

PACKAGES
--------
$(dpkg-query -W -f='${Package} ${Version}\n' postgresql-16 postgresql-16-postgis-3 redis-server nginx certbot 2>/dev/null)

DATABASES
---------
- ${db_sizes:-unknown}
- Role ridescapes: LOGIN, NOSUPERUSER, NOCREATEDB, NOCREATEROLE, NOREPLICATION, NOBYPASSRLS
- Credential is restored from the SCRAM verifier captured in db/ridescapes_role.sql
- The app's effective URL is the pydantic default
  postgresql+asyncpg://ridescapes:ridescapes@localhost:5432/ridescapes
  (POSTGRES_PASSWORD in .env is not consumed by the host runtime)
- spatial_ref_sys is a PostGIS extension config table. Its data is intentionally
  excluded from the dumps; the target extension installs the same stock 8500 rows
  (fingerprint checked below).
- spatial_ref_sys fingerprint: $(cat "$ROOT/db/spatial_ref_sys.txt")
- Expected row counts: see db/expected_counts.txt
- Alembic version: $(cat "$ROOT/db/alembic_version.txt")

REDIS
-----
- dbsize: $(cat "$ROOT/db/expected_redis_dbsize.txt")
- appendonly: $(redis-cli config get appendonly | tail -1)
- dump.rdb copied: $([[ -s "$ROOT/db/redis-dump.rdb" ]] && echo yes || echo no)

INCLUDED
--------
- ${APP_DIR} (excluding .next/cache, __pycache__, .pytest_cache, .ruff_cache, .mypy_cache)
- ${NVM_DIR}
- /etc/systemd/system/ridescapes-api.service, ridescapes-web.service
- /etc/nginx/sites-available/ridescapes.fit
- /etc/letsencrypt: ridescapes.fit live/archive/renewal, ACME accounts, options, dhparams, deploy hook
- /var/www/certbot (empty webroot)
- PostgreSQL dumps: db/ridescapes.dump$( [[ -f "$ROOT/db/ridescapes_test.dump" ]] && printf ', db/ridescapes_test.dump' )
- db/redis-dump.rdb

NOT INCLUDED (BY DESIGN)
------------------------
- Docker and all containers/images on the source host: Ridescapes is not a Docker app.
- The cybersecai.cloud nginx vhost, certificate, and its /discussion proxy: separate site.
- PostgreSQL and Redis package config files (stock Ubuntu 24.04 defaults).
- nginx access/error logs, application log files outside the app dir.
- DNS records, public IP assignment, cloud security-group/firewall rules.

EXTERNAL STEPS AFTER RESTORE
----------------------------
1. Point ridescapes.fit and www.ridescapes.fit A records at the new host.
2. Allow inbound TCP 80/443 (and 22) in the cloud firewall; open ufw if enabled.
3. After DNS cutover: sudo certbot renew --dry-run; check certbot.timer.
4. Verify https://ridescapes.fit/api/v1/health.

SECURITY
--------
This archive contains:
- /etc/letsencrypt/live/ridescapes.fit/privkey.pem (TLS private key)
- RS_SECRET_KEY in ${APP_DIR}/.env
- the PostgreSQL SCRAM verifier for role ridescapes
Keep the bundle mode 0600, prefer --encrypt, and delete it after migration.
EOF
}

write_checksums() {
  ( cd "$ROOT" && sha256sum RESTORE.md restore.sh MANIFEST.txt db/* > SHA256SUMS )
}

produce_bundle() {
  local excludes=(
    --exclude='home/ubuntu/ridescape/frontend/.next/cache'
    --exclude='*/frontend/.next/cache'
    --exclude='*/__pycache__'
    --exclude='*.pyc'
    --exclude='*/.pytest_cache'
    --exclude='*/.ruff_cache'
    --exclude='*/.mypy_cache'
    --exclude='*/node_modules/.cache'
  )
  tar -C "$STAGE" -cf - \
    "${excludes[@]}" \
    --transform="s,^home/ubuntu/ridescape,${BUNDLE_NAME}/payload/home/ubuntu/ridescape," \
    --transform="s,^home/ubuntu/.nvm,${BUNDLE_NAME}/payload/home/ubuntu/.nvm," \
    --checkpoint=20000 --checkpoint-action=dot \
    "$BUNDLE_NAME" \
    -C / home/ubuntu/ridescape home/ubuntu/.nvm \
    | gzip -6
}

emit_bundle() {
  if (( ENCRYPT == 1 )); then
    produce_bundle | openssl enc -aes-256-cbc -salt -pbkdf2 -iter 200000 -md sha256 \
      -pass env:RIDESCAPES_PASSPHRASE
  else
    produce_bundle
  fi
}

export_bundle() {
  log "Building bundle (this may take a few minutes) ..."
  case "$MODE" in
    local)
      OUT_PARTIAL="${OUTPUT}.partial.$$"
      emit_bundle > "$OUT_PARTIAL"
      mv -f -- "$OUT_PARTIAL" "$OUTPUT"
      OUT_PARTIAL=""
      chmod 600 -- "$OUTPUT"
      log "Bundle written: $OUTPUT"
      log "Size: $(du -h -- "$OUTPUT" | cut -f1)"
      log "SHA256: $(sha256sum -- "$OUTPUT" | cut -d' ' -f1)"
      ;;
    remote)
      REMOTE_PARTIAL="${REMOTE_PATH}.partial"
      emit_bundle | ssh "$REMOTE_HOST" \
        "umask 077; cat > '$REMOTE_PARTIAL' && mv -f -- '$REMOTE_PARTIAL' '$REMOTE_PATH'"
      REMOTE_PARTIAL=""
      log "Bundle written: ${REMOTE_HOST}:${REMOTE_PATH}"
      log "Size: $(ssh "$REMOTE_HOST" "stat -c '%s' '$REMOTE_PATH'") bytes"
      log "SHA256: $(ssh "$REMOTE_HOST" "sha256sum '$REMOTE_PATH'" | cut -d' ' -f1)"
      ;;
    stdout)
      emit_bundle
      log "Bundle stream finished."
      ;;
  esac
}

main() {
  parse_args "$@"
  resolve_output
  preflight
  print_plan
  if (( DRY_RUN == 1 )); then
    log "Dry run: no services stopped, no files written."
    exit 0
  fi
  setup_passphrase

  STAGE="$(mktemp -d "${TMPDIR:-/tmp}/ridescapes-export.XXXXXX")"
  ROOT="$STAGE/$BUNDLE_NAME"
  mkdir -p "$ROOT/db" "$ROOT/payload"
  PG_DBS=(ridescapes)
  if (( SKIP_TEST_DB == 0 )) && sudo -u postgres psql -Atc \
      "select 1 from pg_database where datname='ridescapes_test'" | grep -q 1; then
    PG_DBS+=(ridescapes_test)
  fi

  stop_services

  local db
  for db in "${PG_DBS[@]}"; do
    dump_database "$db" "$ROOT/db/${db}.dump"
  done
  dump_redis "$ROOT/db/redis-dump.rdb"
  write_role_sql "$ROOT/db/ridescapes_role.sql"
  write_db_metadata "$ROOT/db/expected_counts.txt"
  copy_config_material

  install -m 755 "$(dirname -- "${BASH_SOURCE[0]}")/restore_ridescapes.sh" "$ROOT/restore.sh"
  write_restore_md
  write_manifest
  printf '%s\n' \
    "$(du -sb -- "$APP_DIR" "$NVM_DIR" 2>/dev/null | awk '{s+=$1} END{print s+0}')" \
    > "$ROOT/db/payload_bytes.txt"
  write_checksums

  export_bundle
  restart_services
  log ""
  log "Done. On the target:"
  local dest_name
  case "$MODE" in
    local)  dest_name="$(basename -- "$OUTPUT")" ;;
    remote) dest_name="$(basename -- "$REMOTE_PATH")" ;;
    stdout) dest_name="${BUNDLE_NAME}.tar.gz" ;;
  esac
  if (( ENCRYPT == 1 )); then
    log "  openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -md sha256 -in ${dest_name} | tar -xzf -"
  else
    log "  tar -xzf ${dest_name}"
  fi
  log "  cd ${BUNDLE_NAME} && sudo ./restore.sh"
  if (( ENCRYPT == 1 )); then
    log ""
    log "Bundle is encrypted; RESTORE.md contains the exact decryption command."
  fi
}

main "$@"
