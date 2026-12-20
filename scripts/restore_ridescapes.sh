#!/usr/bin/env bash
# restore_ridescapes.sh - rebuild the Ridescapes stack from a migration bundle.
#
# Run on a fresh Ubuntu 24.04 x86_64 machine as root:
#   tar -xzf ridescapes-migration-<timestamp>.tar.gz
#   cd ridescapes-migration-<timestamp>
#   sudo ./restore.sh
#
# The bundle's payload is MOVED into place when possible (same filesystem), so
# keep the original .tar.gz until you have verified the new host.
#
# Options:
#   --force           replace an existing app dir / database / Node 20.20.1 install
#                     (existing data is backed up under /var/backups/ridescapes-restore-*)
#   --skip-test-db    do not restore the ridescapes_test database
#   --skip-apt        do not run apt-get (assume packages are installed)
#   --allow-tight-disk  proceed if free space is below the recommended threshold
#   -h, --help
#
# External steps this script cannot do: DNS A records, cloud firewall/security
# group rules, and public-IP assignment. See RESTORE.md.
set -Eeuo pipefail

BUNDLE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PAYLOAD="$BUNDLE_DIR/payload"
DBDIR="$BUNDLE_DIR/db"
APP_DIR="/home/ubuntu/ridescape"
APP_USER="ubuntu"
HOME_DIR="/home/ubuntu"
NVM_DIR="$HOME_DIR/.nvm"
NODE_VERSION="v20.20.1"
STAMP="$(date +%Y%m%d-%H%M%S)"
BACKUP_DIR="/var/backups/ridescapes-restore-${STAMP}"

FORCE=0
SKIP_APT=0
SKIP_TEST_DB=0
ALLOW_TIGHT_DISK=0
FAIL=0
WARN=0

log()  { printf '%s\n' "$*"; }
warn() { WARN=$((WARN + 1)); printf 'WARN: %s\n' "$*" >&2; }
fail() { FAIL=$((FAIL + 1)); printf 'FAIL: %s\n' "$*" >&2; }
die()  { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

usage() {
  sed -n '2,30p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

normalize_locale() {
  printf '%s' "$1" | tr '[:upper:]' '[:lower:]' | sed 's/utf-\?8/utf8/'
}

have_locale() {
  local want l
  want="$(normalize_locale "$1")"
  while IFS= read -r l; do
    [[ "$(normalize_locale "$l")" == "$want" ]] && return 0
  done < <(locale -a 2>/dev/null)
  return 1
}

db_exists() {
  sudo -u postgres psql -Atc "SELECT 1 FROM pg_database WHERE datname = '$1'" | grep -q 1
}

wait_for_url() {
  local url=$1 tries=${2:-60} i
  for ((i = 1; i <= tries; i++)); do
    if curl -fsS --max-time 5 "$url" >/dev/null 2>&1; then
      return 0
    fi
    sleep 1
  done
  return 1
}

parse_args() {
  while (( $# > 0 )); do
    case "$1" in
      --force)            FORCE=1; shift ;;
      --skip-test-db)     SKIP_TEST_DB=1; shift ;;
      --skip-apt)         SKIP_APT=1; shift ;;
      --allow-tight-disk) ALLOW_TIGHT_DISK=1; shift ;;
      -h|--help)          usage; exit 0 ;;
      *) die "unknown option: $1 (try --help)" ;;
    esac
  done
}

preflight() {
  [[ "${EUID:-$(id -u)}" -eq 0 ]] || die "run as root: sudo ./restore.sh"
  [[ -d "$PAYLOAD/home/ubuntu/ridescape" ]] || die "payload is missing or incomplete: $PAYLOAD"
  [[ -d "$PAYLOAD/home/ubuntu/.nvm/versions/node/$NODE_VERSION" ]] \
    || die "payload does not contain Node $NODE_VERSION"
  [[ -s "$DBDIR/ridescapes.dump" ]] || die "missing database dump: $DBDIR/ridescapes.dump"
  [[ -f "$DBDIR/ridescapes_role.sql" ]] || die "missing role SQL: $DBDIR/ridescapes_role.sql"

  # Never move/overwrite a bundle extracted inside the app directory itself.
  local app_real bundle_real
  app_real="$(realpath -m -- "$APP_DIR")"
  bundle_real="$(realpath -m -- "$BUNDLE_DIR")"
  [[ "$bundle_real" != "$app_real" && "$bundle_real" != "$app_real"/* ]] \
    || die "extract the bundle outside $APP_DIR (current: $BUNDLE_DIR)"

  # shellcheck disable=SC1091
  . /etc/os-release
  if [[ "${ID:-}" != "ubuntu" || "${VERSION_ID:-}" != "24.04" ]]; then
    (( FORCE == 1 )) || die "this bundle targets Ubuntu 24.04 x86_64 (found ${PRETTY_NAME:-unknown}); use --force to override"
    warn "target is ${PRETTY_NAME:-unknown}, not Ubuntu 24.04"
  fi
  if [[ "$(uname -m)" != "x86_64" ]]; then
    (( FORCE == 1 )) || die "this bundle targets x86_64 (found $(uname -m)); use --force to override"
    warn "target architecture is $(uname -m), bundle was built on x86_64"
  fi
  getent passwd "$APP_USER" >/dev/null || die "user '$APP_USER' does not exist; create it first"
  local app_home
  app_home="$(getent passwd "$APP_USER" | cut -d: -f6)"
  [[ "$app_home" == "$HOME_DIR" ]] \
    || die "user '$APP_USER' has home '$app_home'; this bundle expects $HOME_DIR"

  local cmd
  for cmd in tar gzip sha256sum apt-get systemctl sudo psql pg_restore pg_dump redis-cli nginx certbot curl install cp mv stat df getent locale realpath sed awk grep cut; do
    command -v "$cmd" >/dev/null 2>&1 || {
      if [[ "$cmd" == "psql" || "$cmd" == "pg_restore" || "$cmd" == "pg_dump" || "$cmd" == "redis-cli" || "$cmd" == "nginx" || "$cmd" == "certbot" || "$cmd" == "curl" ]]; then
        # Installed by apt below.
        continue
      fi
      die "required command not found: $cmd"
    }
  done

  log "Verifying bundle checksums ..."
  ( cd "$BUNDLE_DIR" && sha256sum -c SHA256SUMS >/dev/null ) \
    || die "bundle checksum verification failed"

  if [[ -e "$APP_DIR" || -L "$APP_DIR" ]]; then
    (( FORCE == 1 )) || die "$APP_DIR already exists; re-run with --force to back it up and replace it"
  fi
  if [[ -e "$NVM_DIR/versions/node/$NODE_VERSION" ]]; then
    (( FORCE == 1 )) || die "$NVM_DIR/versions/node/$NODE_VERSION already exists; re-run with --force to back it up and replace it"
  fi

  local payload_bytes avail_mb need_mb
  payload_bytes="$(cat "$DBDIR/payload_bytes.txt" 2>/dev/null || echo 0)"
  avail_mb="$(df -Pm -- "$HOME_DIR" | awk 'NR==2 {print $4}')"
  if [[ "$(stat -c %d -- "$PAYLOAD")" == "$(stat -c %d -- "$HOME_DIR")" ]]; then
    need_mb=1024   # moving app/nvm within the filesystem is cheap; apt + DB need room
  else
    need_mb=$(( payload_bytes / 1048576 + 1024 ))
  fi
  log "Free space on $HOME_DIR: ${avail_mb} MB; recommended: ${need_mb} MB"
  if (( avail_mb < need_mb )); then
    if (( ALLOW_TIGHT_DISK == 1 )); then
      warn "free space is below the recommendation; continuing because --allow-tight-disk was given"
    else
      die "not enough free space; free some or pass --allow-tight-disk"
    fi
  fi
}

install_packages() {
  if (( SKIP_APT == 1 )); then
    warn "skipping apt-get; verifying packages"
  else
    log "Installing PostgreSQL 16 + PostGIS, Redis, nginx and certbot ..."
    apt-get update
    DEBIAN_FRONTEND=noninteractive apt-get install -y \
      postgresql-16 postgresql-16-postgis-3 redis-server nginx certbot curl locales
  fi

  local cmd
  for cmd in psql pg_restore pg_dump redis-cli nginx certbot curl; do
    command -v "$cmd" >/dev/null 2>&1 || die "missing command after package install: $cmd"
  done

  if ! pg_lsclusters -h 2>/dev/null | awk '$1 == "16" && $2 == "main" {found = 1} END {exit !found}'; then
    log "Creating PostgreSQL cluster 16/main ..."
    pg_createcluster 16 main --start
  fi
  pg_ctlcluster 16 main start 2>/dev/null || true

  local i
  for ((i = 1; i <= 30; i++)); do
    pg_isready -q && break
    sleep 1
  done
  pg_isready -q || die "PostgreSQL did not become ready"

  systemctl enable --now postgresql.service >/dev/null 2>&1 || true
  systemctl enable --now redis-server.service >/dev/null 2>&1 || true

  for ((i = 1; i <= 30; i++)); do
    [[ "$(redis-cli ping 2>/dev/null)" == "PONG" ]] && break
    sleep 1
  done
  [[ "$(redis-cli ping 2>/dev/null)" == "PONG" ]] || die "Redis did not become ready"
}

ensure_locale() {
  local loc=$1
  have_locale "$loc" && return 0
  log "Generating locale $loc ..."
  if command -v locale-gen >/dev/null 2>&1; then
    locale-gen "$loc" >/dev/null 2>&1 || true
  fi
  have_locale "$loc"
}

backup_existing_files() {
  local p
  local paths=(
    /etc/systemd/system/ridescapes-api.service
    /etc/systemd/system/ridescapes-web.service
    /etc/nginx/sites-available/ridescapes.fit
    /etc/nginx/sites-enabled/ridescapes.fit
    /etc/letsencrypt/live/ridescapes.fit
    /etc/letsencrypt/archive/ridescapes.fit
    /etc/letsencrypt/renewal/ridescapes.fit.conf
  )
  install -d -m 700 "$BACKUP_DIR"
  for p in "${paths[@]}"; do
    if [[ -e "$p" || -L "$p" ]]; then
      cp -a --parents -- "$p" "$BACKUP_DIR" || warn "could not back up $p"
    fi
  done
}

backup_existing_db() {
  local db=$1
  log "Backing up existing database '$db' to $BACKUP_DIR ..."
  sudo -u postgres pg_dump -Fc --no-owner --no-acl --no-comments \
    --exclude-table-data=public.spatial_ref_sys \
    -d "$db" > "$BACKUP_DIR/db-${db}.dump"
}

prepare_existing_install() {
  local db
  install -d -m 700 "$BACKUP_DIR"
  for db in "${RESTORE_DBS[@]}"; do
    if db_exists "$db"; then
      (( FORCE == 1 )) || die "database '$db' already exists; re-run with --force to back it up and replace it"
      backup_existing_db "$db"
    fi
  done

  backup_existing_files

  systemctl stop ridescapes-web.service 2>/dev/null || true
  systemctl stop ridescapes-api.service 2>/dev/null || true

  if [[ -e "$APP_DIR" || -L "$APP_DIR" ]]; then
    local app_backup="$HOME_DIR/ridescape.pre-restore-${STAMP}"
    mv -- "$APP_DIR" "$app_backup"
    log "Existing app dir moved to $app_backup"
  fi

  local node_dest="$NVM_DIR/versions/node/$NODE_VERSION"
  if [[ -e "$node_dest" ]]; then
    mv -- "$node_dest" "${node_dest}.pre-restore-${STAMP}"
    log "Existing Node dir moved to ${node_dest}.pre-restore-${STAMP}"
  fi
}

place_dir() {
  local src=$1 dest=$2 parent
  parent="$(dirname -- "$dest")"
  install -d -- "$parent"
  if [[ -e "$dest" ]]; then
    die "destination already exists: $dest"
  fi
  if [[ "$(stat -c %d -- "$src")" == "$(stat -c %d -- "$parent")" ]]; then
    mv -- "$src" "$dest"
  else
    cp -a -- "$src" "$dest"
    rm -rf -- "$src"
  fi
}

place_payload() {
  log "Placing application files ..."
  place_dir "$PAYLOAD/home/ubuntu/ridescape" "$APP_DIR"

  if [[ -e "$NVM_DIR" ]]; then
    install -d -- "$NVM_DIR/versions/node"
    place_dir "$PAYLOAD/home/ubuntu/.nvm/versions/node/$NODE_VERSION" \
      "$NVM_DIR/versions/node/$NODE_VERSION"
    # Keep any existing nvm installation; add missing top-level files only.
    if [[ -d "$PAYLOAD/home/ubuntu/.nvm" ]]; then
      cp -an -- "$PAYLOAD/home/ubuntu/.nvm/." "$NVM_DIR/" 2>/dev/null || true
    fi
  else
    place_dir "$PAYLOAD/home/ubuntu/.nvm" "$NVM_DIR"
  fi

  if [[ -d "$PAYLOAD/etc" ]]; then
    tar -C "$PAYLOAD" -cf - etc | tar -C / -xpf - --same-owner
  fi
  if [[ -d "$PAYLOAD/var" ]]; then
    tar -C "$PAYLOAD" -cf - var | tar -C / -xpf - --same-owner
  fi

  # The tarball is normally extracted by the 'ubuntu' user, so files copied out
  # of payload/etc inherit that ownership. Root-owned service/key files must be
  # root-owned on the target.
  chown -Rh root:root \
    /etc/systemd/system/ridescapes-api.service \
    /etc/systemd/system/ridescapes-web.service \
    /etc/nginx/sites-available/ridescapes.fit \
    /etc/letsencrypt
  chmod 644 \
    /etc/systemd/system/ridescapes-api.service \
    /etc/systemd/system/ridescapes-web.service \
    /etc/nginx/sites-available/ridescapes.fit

  chown -R "$APP_USER:$APP_USER" "$APP_DIR" "$NVM_DIR"
  install -d -o www-data -g www-data -m 755 /var/www/certbot
  chown -R www-data:www-data /var/www/certbot

  [[ -x "$APP_DIR/backend/.venv/bin/uvicorn" ]] || die "restored backend virtualenv is incomplete"
  [[ -x "$NVM_DIR/versions/node/$NODE_VERSION/bin/node" ]] || die "restored Node binary is incomplete"
  [[ -f "$APP_DIR/.env" ]] || die "restored .env is missing"
}

restore_database() {
  local db=$1 dump=$2
  local props enc coll ctype
  props="$(awk -F'|' -v db="$db" '$1 == db {print; exit}' "$DBDIR/database_properties.txt" 2>/dev/null || true)"
  if [[ -n "$props" ]]; then
    enc="$(cut -d'|' -f2 <<<"$props")"
    coll="$(cut -d'|' -f3 <<<"$props")"
    ctype="$(cut -d'|' -f4 <<<"$props")"
  else
    enc="UTF8"; coll="C.UTF-8"; ctype="C.UTF-8"
    warn "no recorded properties for $db; using UTF8/C.UTF-8"
  fi
  if ! ensure_locale "$coll" || ! ensure_locale "$ctype"; then
    warn "locale $coll/$ctype is unavailable; creating $db with C.UTF-8"
    coll="C.UTF-8"; ctype="C.UTF-8"
  fi

  log "Restoring database '$db' ..."
  sudo -u postgres dropdb --if-exists --force "$db"
  sudo -u postgres createdb --template=template0 -E "$enc" \
    --lc-collate="$coll" --lc-ctype="$ctype" -O ridescapes "$db"
  sudo -u postgres psql -v ON_ERROR_STOP=1 -d "$db" \
    -c "CREATE EXTENSION IF NOT EXISTS postgis" >/dev/null
  sudo -u postgres pg_restore -d "$db" --role=ridescapes \
    --no-owner --no-acl --no-comments --exit-on-error "$dump"
}

check_spatial_ref_sys() {
  local actual expected
  expected="$(cat "$DBDIR/spatial_ref_sys.txt" 2>/dev/null || true)"
  [[ -n "$expected" ]] || return 0
  actual="$(sudo -u postgres psql -d ridescapes -At -F '|' <<'SQL'
SELECT count(*),
       md5(string_agg(srid::text || '|' || coalesce(auth_name,'') || '|' ||
           coalesce(auth_srid::text,'') || '|' || coalesce(srtext,'') || '|' ||
           coalesce(proj4text,''), E'\n' ORDER BY srid))
FROM spatial_ref_sys;
SQL
)"
  if [[ "$actual" == "$expected" ]]; then
    log "  OK  spatial_ref_sys fingerprint matches stock PostGIS"
  else
    warn "spatial_ref_sys differs from the source fingerprint. Custom SRIDs are not in the bundle (data excluded to avoid duplicate keys). expected=$expected actual=$actual"
  fi
}

check_counts() {
  local db=$1 file=$2 table expected actual
  [[ -f "$file" ]] || { warn "missing count file: $file"; return 0; }
  while IFS='|' read -r table expected; do
    [[ -n "$table" ]] || continue
    if [[ ! "$table" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]]; then
      fail "invalid table name in $file: $table"
      continue
    fi
    actual="$(sudo -u postgres psql -d "$db" -Atc "SELECT count(*) FROM \"$table\"")"
    if [[ "$actual" == "$expected" ]]; then
      log "  OK  $table=$actual"
    else
      fail "row-count mismatch for $table: expected $expected, got $actual"
    fi
  done < "$file"
}

check_alembic() {
  local expected actual
  expected="$(cat "$DBDIR/alembic_version.txt" 2>/dev/null || true)"
  [[ -n "$expected" ]] || return 0
  actual="$(sudo -u postgres psql -d ridescapes -Atc 'SELECT version_num FROM alembic_version' 2>/dev/null || true)"
  if [[ "$actual" == "$expected" ]]; then
    log "  OK  alembic_version=$actual"
  else
    fail "alembic_version mismatch: expected $expected, got $actual"
  fi
}

restore_redis() {
  log "Restoring Redis snapshot ..."
  systemctl stop redis-server.service 2>/dev/null || true
  install -d -o redis -g redis -m 750 /var/lib/redis
  if [[ -f /var/lib/redis/dump.rdb ]]; then
    cp -a -- /var/lib/redis/dump.rdb "$BACKUP_DIR/redis-dump.rdb.pre-restore" || true
  fi
  if [[ -d /var/lib/redis/appendonlydir ]]; then
    cp -a -- /var/lib/redis/appendonlydir "$BACKUP_DIR/redis-appendonlydir.pre-restore" || true
  fi
  rm -f -- /var/lib/redis/dump.rdb
  rm -rf -- /var/lib/redis/appendonlydir

  if [[ -s "$DBDIR/redis-dump.rdb" ]]; then
    install -o redis -g redis -m 660 "$DBDIR/redis-dump.rdb" /var/lib/redis/dump.rdb
  else
    warn "bundle has no Redis RDB (source had 0 keys); starting with empty Redis"
  fi

  systemctl start redis-server.service
  local i
  for ((i = 1; i <= 30; i++)); do
    [[ "$(redis-cli ping 2>/dev/null)" == "PONG" ]] && break
    sleep 1
  done
  [[ "$(redis-cli ping 2>/dev/null)" == "PONG" ]] || die "Redis failed to start"

  local expected actual
  expected="$(cat "$DBDIR/expected_redis_dbsize.txt" 2>/dev/null || echo unknown)"
  actual="$(redis-cli dbsize)"
  if [[ "$expected" == "$actual" ]]; then
    log "  OK  Redis dbsize=$actual"
  else
    warn "Redis dbsize differs: expected $expected, got $actual (expired cache keys are harmless)"
  fi
}

restore_services() {
  log "Configuring nginx ..."
  ln -sfn /etc/nginx/sites-available/ridescapes.fit /etc/nginx/sites-enabled/ridescapes.fit
  nginx -t || die "nginx configuration test failed"
  systemctl enable nginx.service >/dev/null 2>&1 || true
  systemctl reload-or-restart nginx.service

  log "Starting application services ..."
  systemctl daemon-reload
  systemctl enable ridescapes-api.service ridescapes-web.service >/dev/null 2>&1
  systemctl restart ridescapes-api.service
  if wait_for_url http://127.0.0.1:8000/healthz 90; then
    log "  OK  API /healthz"
  else
    fail "API did not become healthy on 127.0.0.1:8000"
  fi

  systemctl restart ridescapes-web.service
  if wait_for_url http://127.0.0.1:3000/ 90; then
    log "  OK  Next.js on 127.0.0.1:3000"
  else
    fail "Next.js did not become healthy on 127.0.0.1:3000"
  fi

  systemctl enable --now certbot.timer >/dev/null 2>&1 || warn "could not enable certbot.timer"
}

verify() {
  log "Verifying restored stack ..."
  local svc
  for svc in ridescapes-api.service ridescapes-web.service nginx.service postgresql.service redis-server.service; do
    if systemctl is-active --quiet "$svc"; then
      log "  OK  $svc active"
    else
      fail "$svc is not active"
    fi
  done

  local health
  if health="$(curl -fsS --max-time 10 http://127.0.0.1:8000/api/v1/health 2>/dev/null)"; then
    log "  OK  API health: $health"
  else
    fail "API health endpoint failed"
  fi

  if curl -fsS --max-time 15 --resolve ridescapes.fit:443:127.0.0.1 \
      https://ridescapes.fit/api/v1/health >/dev/null 2>&1; then
    log "  OK  https://ridescapes.fit/api/v1/health through nginx + Next.js"
  else
    fail "HTTPS health check through nginx failed (certificate, DNS-independent check)"
  fi

  if certbot certificates 2>/dev/null | grep -q 'Certificate Name: ridescapes.fit'; then
    log "  OK  certbot certificate ridescapes.fit is present"
  else
    fail "certbot does not see the ridescapes.fit certificate"
  fi

  if systemctl is-enabled --quiet certbot.timer 2>/dev/null; then
    log "  OK  certbot.timer enabled"
  else
    warn "certbot.timer is not enabled"
  fi

  if sudo -u postgres psql -v ON_ERROR_STOP=1 -d ridescapes >/dev/null 2>&1 <<'SQL'
SET ROLE ridescapes;
BEGIN;
CREATE TEMP TABLE _rs_restore_check (x integer);
INSERT INTO _rs_restore_check VALUES (1);
ROLLBACK;
SQL
  then
    log "  OK  role ridescapes can write to database ridescapes"
  else
    fail "role ridescapes cannot write to database ridescapes"
  fi
}

main() {
  parse_args "$@"
  preflight
  install_packages

  RESTORE_DBS=(ridescapes)
  if (( SKIP_TEST_DB == 0 )) && [[ -s "$DBDIR/ridescapes_test.dump" ]]; then
    RESTORE_DBS+=(ridescapes_test)
  fi

  prepare_existing_install
  place_payload

  log "Restoring PostgreSQL role ..."
  sudo -u postgres psql -v ON_ERROR_STOP=1 -d postgres -f "$DBDIR/ridescapes_role.sql" >/dev/null
  if sudo -u postgres psql -Atc "SELECT 1 FROM pg_roles WHERE rolname='ridescapes' AND rolcanlogin" | grep -q 1; then
    log "  OK  role ridescapes can log in"
  else
    die "role ridescapes was not created correctly"
  fi

  local db
  for db in "${RESTORE_DBS[@]}"; do
    restore_database "$db" "$DBDIR/${db}.dump"
  done

  log "Checking restored database ..."
  check_spatial_ref_sys
  check_alembic
  check_counts ridescapes "$DBDIR/expected_counts.txt"

  local owner
  owner="$(sudo -u postgres psql -d ridescapes -Atc \
    "SELECT pg_get_userbyid(c.relowner) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relname='routes'")"
  if [[ "$owner" == "ridescapes" ]]; then
    log "  OK  application tables are owned by ridescapes"
  else
    fail "table routes is owned by '$owner', expected 'ridescapes'"
  fi

  restore_redis
  restore_services
  verify

  log ""
  log "============================================================"
  if (( FAIL > 0 )); then
    log "RESTORE FINISHED WITH ${FAIL} FAILURE(S) AND ${WARN} WARNING(S)."
    log "Inspect logs:"
    log "  journalctl -u ridescapes-api -n 80 --no-pager"
    log "  journalctl -u ridescapes-web -n 80 --no-pager"
    log "  tail -n 80 /var/log/nginx/ridescapes.error.log"
  else
    log "RESTORE COMPLETE: ${WARN} warning(s), 0 failures."
  fi
  log "Backups of replaced data (if any): ${BACKUP_DIR}"
  log ""
  log "External steps still required:"
  log "  1. Point A records for ridescapes.fit and www.ridescapes.fit at this host."
  log "  2. Allow inbound TCP 80/443 (and 22) in the cloud firewall; open ufw if enabled."
  log "  3. After DNS cutover: sudo certbot renew --dry-run"
  log "  4. Verify https://ridescapes.fit"
  log ""
  log "The bundle contains secrets (TLS private key, RS_SECRET_KEY, DB verifier)."
  log "Delete the extracted bundle and the .tar.gz after verification."
  log "============================================================"

  (( FAIL == 0 ))
}

main "$@"
