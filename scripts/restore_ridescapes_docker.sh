#!/usr/bin/env bash
# restore_ridescapes_docker.sh - rebuild the Dockerized Ridescapes stack on a
# fresh machine from a bundle created by backup_ridescapes_docker.sh.
#
# Usage (must be root):
#   sudo ./restore_ridescapes_docker.sh <bundle.tar.gz | bundle.tar.gz.enc | extracted-dir>
#
# Options:
#   --app-dir DIR       Where to install the app (default /home/ubuntu/ridescape)
#   --owner USER        Owner for the app dir (default ubuntu if that user exists, else root)
#   --with-redis        Also restore the Redis snapshot from the bundle (optional)
#   --skip-nginx        Do not install nginx vhost / Let's Encrypt files
#   --install-packages  Install docker.io, docker-compose-v2, nginx, certbot via apt
#   --force             Replace an existing non-empty app directory (old one is moved aside)
#   -h, --help
#
# External steps this script cannot perform (see docs/MIGRATION_DOCKER.md):
#   DNS A records for ridescapes.fit / www.ridescapes.fit, cloud firewall 80/443,
#   and (only if the domain changes) the Google OAuth console redirect URI.
set -Eeuo pipefail

APP_DIR="/home/ubuntu/ridescape"
OWNER=""
WITH_REDIS=0
SKIP_NGINX=0
INSTALL_PACKAGES=0
FORCE=0
BUNDLE_ARG=""
BUNDLE_DIR=""
TMP_DIR=""
STAMP="$(date +%Y%m%d-%H%M%S)"
BACKUP_DIR="/var/backups/ridescapes-restore-${STAMP}"

log()  { printf '%s\n' "$*" >&2; }
warn() { printf 'WARN: %s\n' "$*" >&2; }
die()  { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

usage() {
    sed -n '2,19p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

cleanup() {
    local rc=$?
    [[ -n "$TMP_DIR" && -d "$TMP_DIR" ]] && rm -rf "$TMP_DIR"
    exit "$rc"
}
trap cleanup EXIT INT TERM

compose() {
    docker compose --project-directory "$APP_DIR" -f "$APP_DIR/docker-compose.yml" "$@"
}

parse_args() {
    while (( $# > 0 )); do
        case "$1" in
            --app-dir) [[ $# -ge 2 ]] || die "--app-dir needs a path"; APP_DIR="$2"; shift 2 ;;
            --owner) [[ $# -ge 2 ]] || die "--owner needs a user"; OWNER="$2"; shift 2 ;;
            --with-redis) WITH_REDIS=1; shift ;;
            --skip-nginx) SKIP_NGINX=1; shift ;;
            --install-packages) INSTALL_PACKAGES=1; shift ;;
            --force) FORCE=1; shift ;;
            -h|--help) usage; exit 0 ;;
            -*) die "unknown option: $1 (see --help)" ;;
            *)
                [[ -z "$BUNDLE_ARG" ]] || die "only one bundle argument is allowed"
                BUNDLE_ARG="$1"; shift ;;
        esac
    done
    [[ -n "$BUNDLE_ARG" ]] || { usage; exit 1; }
    if [[ -z "$OWNER" ]]; then
        if id ubuntu >/dev/null 2>&1; then OWNER="ubuntu"; else OWNER="root"; fi
    fi
    id "$OWNER" >/dev/null 2>&1 || die "owner user does not exist: $OWNER"
}

install_packages() {
    command -v apt-get >/dev/null || die "--install-packages requires apt-get"
    log "Installing packages (docker.io docker-compose-v2 nginx certbot)..."
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -y
    apt-get install -y ca-certificates curl openssl tar rsync docker.io docker-compose-v2 nginx certbot
    systemctl enable --now docker
}

check_prereqs() {
    [[ $EUID -eq 0 ]] || die "run as root (sudo)"
    local missing=0
    if ! command -v docker >/dev/null || ! docker compose version >/dev/null 2>&1; then
        if (( INSTALL_PACKAGES )); then
            :
        else
            warn "docker and/or 'docker compose' plugin not installed (use --install-packages)"
            missing=1
        fi
    fi
    if (( ! SKIP_NGINX )) && ! command -v nginx >/dev/null; then
        if (( ! INSTALL_PACKAGES )); then
            warn "nginx not installed (use --install-packages or --skip-nginx)"
            missing=1
        fi
    fi
    (( missing == 0 )) || die "missing prerequisites; install them or rerun with --install-packages"
}

prepare_bundle() {
    [[ -e "$BUNDLE_ARG" ]] || die "bundle not found: $BUNDLE_ARG"
    if [[ -f "$BUNDLE_ARG" && "$BUNDLE_ARG" == *.enc ]]; then
        TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/ridescapes-restore.XXXXXX")"
        local plain="$TMP_DIR/bundle.tar.gz"
        local pass="${RIDESCAPES_PASSPHRASE:-}"
        if [[ -z "$pass" ]]; then
            [[ -t 0 ]] || die "set RIDESCAPES_PASSPHRASE to decrypt $BUNDLE_ARG"
            read -r -s -p "Passphrase: " pass; echo >&2
        fi
        log "Decrypting bundle..."
        RIDESCAPES_PASSPHRASE="$pass" openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 \
            -pass env:RIDESCAPES_PASSPHRASE -in "$BUNDLE_ARG" -out "$plain"
        BUNDLE_ARG="$plain"
    fi
    if [[ -d "$BUNDLE_ARG" ]]; then
        BUNDLE_DIR="$(cd "$BUNDLE_ARG" && pwd)"
    else
        log "Extracting bundle..."
        TMP_DIR="${TMP_DIR:-$(mktemp -d "${TMPDIR:-/tmp}/ridescapes-restore.XXXXXX")}"
        tar -xzf "$BUNDLE_ARG" -C "$TMP_DIR"
        local found
        found="$(find "$TMP_DIR" -maxdepth 2 -name MANIFEST.txt -printf '%h\n' | head -1)"
        [[ -n "$found" ]] || die "bundle does not contain MANIFEST.txt"
        BUNDLE_DIR="$found"
    fi
    [[ -f "$BUNDLE_DIR/SHA256SUMS" ]] || die "bundle missing SHA256SUMS"
    log "Verifying bundle checksums..."
    ( cd "$BUNDLE_DIR" && sha256sum -c --quiet SHA256SUMS ) || die "checksum verification failed"
}

install_app() {
    [[ -d "$BUNDLE_DIR/payload" ]] || die "bundle missing payload/"
    [[ -f "$BUNDLE_DIR/payload/docker-compose.yml" ]] || die "payload missing docker-compose.yml"
    [[ -f "$BUNDLE_DIR/payload/.env" ]] || die "payload missing .env"

    if [[ -e "$APP_DIR" && -n "$(ls -A "$APP_DIR" 2>/dev/null)" ]]; then
        if (( FORCE )); then
            mkdir -p "$BACKUP_DIR"
            log "Moving existing $APP_DIR to $BACKUP_DIR/app"
            mv "$APP_DIR" "$BACKUP_DIR/app"
        else
            die "$APP_DIR already exists and is not empty (use --force to move it aside)"
        fi
    fi
    log "Installing application files to $APP_DIR..."
    mkdir -p "$APP_DIR"
    cp -a "$BUNDLE_DIR/payload/." "$APP_DIR/"
    chown -R "$OWNER":"$(id -gn "$OWNER")" "$APP_DIR"
    chmod 600 "$APP_DIR/.env"
    chown "$OWNER":"$(id -gn "$OWNER")" "$APP_DIR/.env"
}

wait_db() {
    local i
    for i in $(seq 1 60); do
        compose exec -T db pg_isready -U ridescapes -d ridescapes >/dev/null 2>&1 && return 0
        sleep 2
    done
    die "database did not become ready"
}

wait_redis() {
    local i
    for i in $(seq 1 60); do
        [[ "$(compose exec -T redis redis-cli ping 2>/dev/null | tr -d '\r')" == "PONG" ]] && return 0
        sleep 1
    done
    die "redis did not become ready"
}

restore_db() {
    [[ -f "$BUNDLE_DIR/db/ridescapes.dump" ]] || die "bundle missing db/ridescapes.dump"
    log "Restoring PostgreSQL database..."
    compose exec -T db psql -U ridescapes -d postgres -v ON_ERROR_STOP=1 \
        -c "DROP DATABASE IF EXISTS ridescapes WITH (FORCE);"
    compose exec -T db psql -U ridescapes -d postgres -v ON_ERROR_STOP=1 \
        -c "CREATE DATABASE ridescapes OWNER ridescapes;"
    compose exec -T db psql -U ridescapes -d ridescapes -v ON_ERROR_STOP=1 \
        -c "CREATE EXTENSION IF NOT EXISTS postgis;"
    compose exec -T db pg_restore -U ridescapes -d ridescapes \
        --no-owner --no-acl --exit-on-error < "$BUNDLE_DIR/db/ridescapes.dump"
}

restore_media() {
    [[ -f "$BUNDLE_DIR/media/media.tar.gz" ]] || die "bundle missing media/media.tar.gz"
    log "Restoring media files into the backend_media volume..."
    compose run --rm --no-deps -T backend tar -C /data/media -xzf - < "$BUNDLE_DIR/media/media.tar.gz"
}

restore_redis() {
    (( WITH_REDIS )) || return 0
    local snap="$BUNDLE_DIR/redis/dump.rdb"
    if [[ ! -f "$snap" ]]; then
        warn "bundle has no redis/dump.rdb; skipping Redis restore"
        return 0
    fi
    log "Restoring Redis snapshot..."
    compose stop redis >/dev/null
    compose run --rm --no-deps -T --entrypoint sh redis \
        -c 'rm -rf /data/appendonlydir /data/dump.rdb'
    compose run --rm --no-deps -T --entrypoint sh redis \
        -c 'cat > /data/dump.rdb && chown -R redis:redis /data' < "$snap"
    compose up -d redis
    wait_redis
}

restore_host_config() {
    (( SKIP_NGINX )) && { log "Skipping nginx/TLS restore (--skip-nginx)"; return 0; }
    local src="$BUNDLE_DIR/host"
    if [[ ! -d "$src/etc/nginx/sites-available" ]]; then
        warn "bundle has no host nginx config; skipping nginx/TLS restore"
        return 0
    fi
    command -v nginx >/dev/null || die "nginx is not installed; rerun with --install-packages or --skip-nginx"

    log "Restoring nginx config and Let's Encrypt material..."
    mkdir -p "$BACKUP_DIR/nginx" "$BACKUP_DIR/letsencrypt"
    local f
    for f in /etc/nginx/sites-available/ridescapes.fit /etc/nginx/sites-available/00-default \
             /etc/nginx/sites-enabled/ridescapes.fit /etc/nginx/sites-enabled/00-default; do
        [[ -e "$f" || -L "$f" ]] && cp -a "$f" "$BACKUP_DIR/nginx/" 2>/dev/null || true
    done
    if [[ -d /etc/letsencrypt ]]; then
        cp -a /etc/letsencrypt/. "$BACKUP_DIR/letsencrypt/" 2>/dev/null || true
    fi

    mkdir -p /etc/nginx/sites-available /etc/nginx/sites-enabled
    cp -a "$src"/etc/nginx/sites-available/. /etc/nginx/sites-available/
    chown root:root /etc/nginx/sites-available/ridescapes.fit /etc/nginx/sites-available/00-default 2>/dev/null || true
    chmod 644 /etc/nginx/sites-available/ridescapes.fit /etc/nginx/sites-available/00-default 2>/dev/null || true

    # Stock Ubuntu enables /etc/nginx/sites-enabled/default which also claims
    # default_server on :80/:443 and conflicts with 00-default.
    rm -f /etc/nginx/sites-enabled/default
    ln -sfn /etc/nginx/sites-available/ridescapes.fit /etc/nginx/sites-enabled/ridescapes.fit
    if [[ -f /etc/nginx/sites-available/00-default ]]; then
        ln -sfn /etc/nginx/sites-available/00-default /etc/nginx/sites-enabled/00-default
    fi

    mkdir -p /var/www/certbot/.well-known/acme-challenge
    chown -R www-data:www-data /var/www/certbot

    if [[ -d "$src/etc/letsencrypt" ]]; then
        mkdir -p /etc/letsencrypt
        cp -a "$src"/etc/letsencrypt/. /etc/letsencrypt/
        chown -R root:root /etc/letsencrypt
        chmod 700 /etc/letsencrypt/accounts /etc/letsencrypt/archive /etc/letsencrypt/keys 2>/dev/null || true
    else
        warn "bundle has no /etc/letsencrypt copy; nginx -t will fail until certificates are issued"
    fi

    nginx -t || die "nginx configuration test failed (check /etc/nginx/sites-available/ridescapes.fit and /etc/letsencrypt)"
    systemctl enable nginx
    if systemctl is-active --quiet nginx; then
        systemctl reload nginx
    else
        systemctl start nginx
    fi
    if systemctl list-unit-files 2>/dev/null | grep -q '^certbot\.timer'; then
        systemctl enable --now certbot.timer || true
    fi
}

start_stack() {
    log "Starting stack..."
    compose up -d

    local i
    for i in $(seq 1 90); do
        if curl -fsS --max-time 3 http://127.0.0.1:8000/api/v1/health >/dev/null 2>&1; then
            break
        fi
        sleep 2
        (( i == 90 )) && die "backend did not become healthy; check: docker compose logs backend"
    done
    for i in $(seq 1 60); do
        if curl -fsS --max-time 3 http://127.0.0.1:3000/ >/dev/null 2>&1; then
            break
        fi
        sleep 2
        (( i == 60 )) && die "frontend did not become healthy; check: docker compose logs frontend"
    done
}

verify() {
    log "Verifying restored stack..."
    curl -fsS http://127.0.0.1:8000/readyz >/dev/null || die "/readyz failed"
    local rev media_count user_count
    rev="$(compose exec -T db psql -U ridescapes -d ridescapes -Atc 'SELECT version_num FROM alembic_version;' | tr -d '\r')"
    media_count="$(compose exec -T backend sh -c 'find /data/media -type f | wc -l' | tr -d '[:space:]')"
    user_count="$(compose exec -T db psql -U ridescapes -d ridescapes -Atc 'SELECT count(*) FROM users;' | tr -d '\r')"

    log ""
    log "Restore complete:"
    log "  compose services : $(compose ps --status running --services | tr '\n' ' ')"
    log "  alembic revision : $rev"
    log "  users            : $user_count"
    log "  media files      : $media_count"
    log "  api health       : http://127.0.0.1:8000/api/v1/health OK"
    log "  web              : http://127.0.0.1:3000 OK"
    (( SKIP_NGINX )) || log "  nginx            : reloaded, TLS from /etc/letsencrypt"
    log ""
    log "Remaining manual steps:"
    log "  1. Point DNS A records for ridescapes.fit and www.ridescapes.fit to this server's public IP."
    log "  2. Allow inbound TCP 80 and 443 in the cloud firewall / security group."
    log "  3. Verify https://ridescapes.fit and https://ridescapes.fit/api/v1/health once DNS resolves."
    log "  4. Run 'certbot renew --dry-run' (renewals fail until DNS points here)."
    log "  5. Google sign-in redirect URI stays https://ridescapes.fit/auth/callback/google (no change if domain is unchanged)."
    log "  6. If restoring Redis was skipped, cache/rate-limit state rebuilds automatically."
}

main() {
    umask 077
    parse_args "$@"
    if (( INSTALL_PACKAGES )); then
        install_packages
    fi
    check_prereqs
    prepare_bundle
    install_app
    log "Building backend/frontend images..."
    compose build
    log "Starting database and Redis..."
    compose up -d db redis
    wait_db
    wait_redis
    restore_db
    restore_media
    restore_redis
    restore_host_config
    start_stack
    verify
}

main "$@"
