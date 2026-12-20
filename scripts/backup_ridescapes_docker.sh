#!/usr/bin/env bash
# backup_ridescapes_docker.sh - build a complete, self-contained backup bundle
# of the Dockerized Ridescapes stack.
#
# The bundle contains everything needed to rebuild the *current* application
# state on a fresh machine:
#   payload/                     app source (no .venv/node_modules/.next/media) + .env
#   db/ridescapes.dump           pg_dump -Fc of the live `ridescapes` database
#   media/media.tar.gz           contents of the ridescapes_backend_media volume
#   redis/dump.rdb               Redis snapshot (only with --with-redis; optional)
#   host/etc/nginx/...           nginx vhosts (ridescapes.fit, 00-default, nginx.conf)
#   host/etc/letsencrypt/...     Let's Encrypt certs, account and renewal config
#   restore_ridescapes_docker.sh the restore script
#   RESTORE.md, MANIFEST.txt, SHA256SUMS
#
# Usage (must be root so it can read /etc/letsencrypt):
#   sudo ./scripts/backup_ridescapes_docker.sh
#   sudo ./scripts/backup_ridescapes_docker.sh --output /mnt/backup/ridescapes.tar.gz
#   sudo RIDESCAPES_PASSPHRASE=... ./scripts/backup_ridescapes_docker.sh --encrypt
#
# Options:
#   --output PATH     Output bundle path (default /home/ubuntu/ridescapes-docker-backup-<stamp>.tar.gz)
#   --encrypt         Encrypt output with AES-256-CBC/PBKDF2 (env RIDESCAPES_PASSPHRASE or prompt)
#   --with-redis      Also snapshot Redis (cache/rate-limits only; safe to omit)
#   --quiesce         Briefly stop backend+frontend during the dump for a fully
#                     consistent snapshot (short downtime; default is online)
#   --no-host-config  Skip nginx / Let's Encrypt files (stack-only bundle)
#   --force           Overwrite an existing output file
#   --dry-run         Print the plan and exit
#   -h, --help
#
# SECURITY: the bundle contains .env secrets (RS_SECRET_KEY, POSTGRES_PASSWORD,
# Google client secret) and the TLS private key. Keep it mode 0600 and prefer
# --encrypt when moving it off-host.
set -Eeuo pipefail

APP_DIR="/home/ubuntu/ridescape"
STAMP="$(date +%Y%m%d-%H%M%S)"
BUNDLE_NAME="ridescapes-docker-backup-${STAMP}"
OUTPUT="/home/ubuntu/${BUNDLE_NAME}.tar.gz"
OUTPUT_SET=0
ENCRYPT=0
WITH_REDIS=0
QUIESCE=0
HOST_CONFIG=1
FORCE=0
DRY_RUN=0

STAGE_PARENT=""
STAGE=""
TMP_OUT=""
SERVICES_STOPPED=0

log()  { printf '%s\n' "$*" >&2; }
warn() { printf 'WARN: %s\n' "$*" >&2; }
die()  { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

usage() {
    sed -n '2,34p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

cleanup() {
    local rc=$?
    if (( SERVICES_STOPPED )); then
        compose start backend frontend >/dev/null 2>&1 || warn "could not restart backend/frontend; run: docker compose up -d"
    fi
    [[ -n "$STAGE_PARENT" && -d "$STAGE_PARENT" ]] && rm -rf "$STAGE_PARENT"
    [[ -n "$TMP_OUT" && -f "$TMP_OUT" ]] && rm -f "$TMP_OUT"
    exit "$rc"
}
trap cleanup EXIT INT TERM

compose() {
    docker compose --project-directory "$APP_DIR" -f "$APP_DIR/docker-compose.yml" "$@"
}

parse_args() {
    while (( $# > 0 )); do
        case "$1" in
            --output) [[ $# -ge 2 ]] || die "--output needs a path"; OUTPUT="$2"; OUTPUT_SET=1; shift 2 ;;
            --encrypt) ENCRYPT=1; shift ;;
            --with-redis) WITH_REDIS=1; shift ;;
            --quiesce) QUIESCE=1; shift ;;
            --no-host-config) HOST_CONFIG=0; shift ;;
            --force) FORCE=1; shift ;;
            --dry-run) DRY_RUN=1; shift ;;
            -h|--help) usage; exit 0 ;;
            *) die "unknown option: $1 (see --help)" ;;
        esac
    done
    if (( ENCRYPT )); then
        OUTPUT="${OUTPUT%.tar.gz}.tar.gz.enc"
    fi
}

preflight() {
    [[ $EUID -eq 0 ]] || die "run as root (sudo) so /etc/letsencrypt can be read"
    [[ -f "$APP_DIR/docker-compose.yml" ]] || die "compose file not found at $APP_DIR/docker-compose.yml"
    [[ -f "$APP_DIR/.env" ]] || die ".env not found at $APP_DIR/.env"
    command -v docker >/dev/null || die "docker not installed"
    docker compose version >/dev/null 2>&1 || die "docker compose plugin not installed"
    command -v rsync >/dev/null || die "rsync not installed"
    command -v openssl >/dev/null || die "openssl not installed"

    local svc
    for svc in db backend; do
        compose ps --status running --services 2>/dev/null | grep -qx "$svc" \
            || die "service '$svc' is not running; start the stack with: docker compose up -d"
    done
    if (( WITH_REDIS )); then
        compose ps --status running --services 2>/dev/null | grep -qx redis \
            || die "--with-redis requires the redis service to be running"
    fi
    if (( OUTPUT_SET )) && [[ -e "$OUTPUT" ]] && (( ! FORCE )); then
        die "output exists: $OUTPUT (use --force to overwrite)"
    fi
}

print_plan() {
    log "Backup plan:"
    log "  app dir       : $APP_DIR"
    log "  output        : $OUTPUT"
    log "  encrypt       : $([[ $ENCRYPT -eq 1 ]] && echo yes || echo no)"
    log "  include redis : $([[ $WITH_REDIS -eq 1 ]] && echo yes || echo no)"
    log "  quiesce       : $([[ $QUIESCE -eq 1 ]] && echo "yes (brief backend/frontend stop)" || echo "no (online dump)")"
    log "  host config   : $([[ $HOST_CONFIG -eq 1 ]] && echo "nginx + /etc/letsencrypt" || echo skipped)"
}

backup_payload() {
    log "[1/5] Copying application files..."
    mkdir -p "$STAGE/payload"
    rsync -a \
        --exclude='/.git' \
        --exclude='/backend/.venv' \
        --exclude='/backend/media' \
        --exclude='/backend/.pytest_cache' \
        --exclude='/backend/.ruff_cache' \
        --exclude='/backend/*.egg-info' \
        --exclude='/backend/google_login.log' \
        --exclude='/frontend/node_modules' \
        --exclude='/frontend/.next' \
        --exclude='/frontend/test-results' \
        --exclude='/frontend/playwright-report' \
        --exclude='/frontend/tsconfig.tsbuildinfo' \
        --exclude='/out*.log' \
        --exclude='/output.log' \
        --exclude='__pycache__' \
        --exclude='*.pyc' \
        "$APP_DIR"/ "$STAGE/payload/"
}

backup_db() {
    log "[2/5] Dumping PostgreSQL database 'ridescapes'..."
    mkdir -p "$STAGE/db"
    if (( QUIESCE )); then
        compose stop backend frontend >/dev/null
        SERVICES_STOPPED=1
    fi
    compose exec -T db pg_dump -U ridescapes -d ridescapes -Fc --no-owner --no-acl \
        > "$STAGE/db/ridescapes.dump"
    [[ -s "$STAGE/db/ridescapes.dump" ]] || die "database dump is empty"

    ALEMBIC_REV="$(compose exec -T db psql -U ridescapes -d ridescapes -Atc \
        'SELECT version_num FROM alembic_version;' 2>/dev/null | tr -d '\r' | head -1 || true)"
    DB_COUNTS="$(compose exec -T db psql -U ridescapes -d ridescapes -Atc \
        "SELECT relname || '=' || n_live_tup FROM pg_stat_user_tables ORDER BY relname;" 2>/dev/null | tr -d '\r' || true)"
}

backup_media() {
    log "[3/5] Archiving media volume..."
    mkdir -p "$STAGE/media"
    MEDIA_COUNT="$(compose exec -T backend sh -c 'find /data/media -type f | wc -l' | tr -d '[:space:]')"
    compose exec -T backend tar -C /data/media -czf - . > "$STAGE/media/media.tar.gz"
    [[ -s "$STAGE/media/media.tar.gz" ]] || die "media archive is empty"
}

backup_redis() {
    if (( ! WITH_REDIS )); then
        return 0
    fi
    log "[4/5] Snapshotting Redis..."
    mkdir -p "$STAGE/redis"
    compose exec -T redis redis-cli SAVE >/dev/null
    compose exec -T redis cat /data/dump.rdb > "$STAGE/redis/dump.rdb"
    [[ -s "$STAGE/redis/dump.rdb" ]] || die "redis snapshot is empty"
}

backup_host() {
    if (( ! HOST_CONFIG )); then
        return 0
    fi
    log "[5/5] Copying nginx config and Let's Encrypt material..."
    mkdir -p "$STAGE/host/etc/nginx/sites-available"
    local f
    for f in /etc/nginx/sites-available/ridescapes.fit /etc/nginx/sites-available/00-default; do
        if [[ -f "$f" ]]; then
            cp -a "$f" "$STAGE/host/etc/nginx/sites-available/"
        else
            warn "missing $f (skipped)"
        fi
    done
    if [[ -f /etc/nginx/nginx.conf ]]; then
        cp -a /etc/nginx/nginx.conf "$STAGE/host/etc/nginx/nginx.conf"
    fi
    if [[ -d /etc/letsencrypt ]]; then
        mkdir -p "$STAGE/host/etc/letsencrypt"
        cp -a /etc/letsencrypt/. "$STAGE/host/etc/letsencrypt/"
    else
        warn "/etc/letsencrypt not found; TLS certs not included"
    fi
    if [[ ! -f "$STAGE/host/etc/nginx/sites-available/ridescapes.fit" ]]; then
        warn "nginx vhost ridescapes.fit not found; restoring will need a vhost configured manually"
    fi
}

write_metadata() {
    log "Writing MANIFEST, RESTORE.md and checksums..."
    {
        echo "Ridescapes Docker backup"
        echo "Created: $(date -Is)"
        echo "Hostname: $(hostname)"
        echo "Source app dir: $APP_DIR"
        echo "Docker: $(docker --version)"
        echo "Compose: $(docker compose version)"
        echo "Alembic revision: ${ALEMBIC_REV:-unknown}"
        echo "Media files: ${MEDIA_COUNT:-unknown}"
        echo "Redis included: $([[ $WITH_REDIS -eq 1 ]] && echo yes || echo no)"
        echo
        echo "Database row counts (pg_stat_user_tables):"
        printf '%s\n' "${DB_COUNTS:-unavailable}"
        echo
        echo "External state NOT in this bundle (must be recreated on the new host):"
        echo " - DNS A records for ridescapes.fit and www.ridescapes.fit"
        echo " - Cloud firewall / security group rules allowing 80 and 443"
        echo " - Google OAuth console redirect URI (https://ridescapes.fit/auth/callback/google)"
    } > "$STAGE/MANIFEST.txt"

    if [[ -f "$APP_DIR/scripts/restore_ridescapes_docker.sh" ]]; then
        cp -a "$APP_DIR/scripts/restore_ridescapes_docker.sh" "$STAGE/restore_ridescapes_docker.sh"
        chmod 755 "$STAGE/restore_ridescapes_docker.sh"
    fi

    cat > "$STAGE/RESTORE.md" <<'EOF'
# Restoring this Ridescapes backup on a fresh machine

Prerequisites: Ubuntu 24.04 (or similar) with root/sudo and internet access.

1. Copy this backup file to the new machine (any directory, mode 0600).
2. Extract it (or decrypt first if it ends in `.enc`):

   ```bash
   openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -in backup.tar.gz.enc -out backup.tar.gz
   tar -xzf backup.tar.gz
   cd ridescapes-docker-backup-*
   ```

3. Run the restore script as root:

   ```bash
   sudo ./restore_ridescapes_docker.sh .
   # or let it extract the tarball itself:
   sudo ./restore_ridescapes_docker.sh ../backup.tar.gz
   ```

   Useful options:
   - `--install-packages` install Docker, Compose, nginx, certbot via apt (fresh machine)
   - `--with-redis` also restore the Redis snapshot (optional; cache/rate limits only)
   - `--skip-nginx` stack only, no host nginx/TLS changes
   - `--force` replace an existing app directory at /home/ubuntu/ridescape

4. After the script succeeds, point DNS for `ridescapes.fit` and
   `www.ridescapes.fit` at the new server's public IP and allow ports 80/443 in
   the cloud firewall. The Google OAuth redirect URI stays
   `https://ridescapes.fit/auth/callback/google` (no change needed if the
   domain is unchanged).

5. Verify:
   - `https://ridescapes.fit` loads and `/login` shows "Continue with Google"
   - `curl -fsS https://ridescapes.fit/api/v1/health`
   - `sudo certbot renew --dry-run`
   - log in as the admin account and spot-check routes/media

See docs/MIGRATION_DOCKER.md in the app repo for the full inventory and
troubleshooting notes.
EOF

    (
        cd "$STAGE"
        find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
    )
}

build_bundle() {
    local out_dir out_base
    out_dir="$(dirname "$OUTPUT")"
    out_base="$(basename "$OUTPUT")"
    mkdir -p "$out_dir"

    local free_mb need_mb
    free_mb="$(df -Pm "$out_dir" | awk 'NR==2 {print $4}')"
    need_mb="$(du -sm "$STAGE" | awk '{print $1}')"
    if (( free_mb < need_mb + (ENCRYPT ? need_mb : 0) + 50 )); then
        die "not enough free space in $out_dir: need ~$((need_mb * (ENCRYPT ? 2 : 1) + 50)) MB, have ${free_mb} MB"
    fi

    TMP_OUT="$out_dir/.${BUNDLE_NAME}.partial"
    tar -C "$STAGE_PARENT" -czf "$TMP_OUT" "$(basename "$STAGE")"

    if (( ENCRYPT )); then
        if [[ -z "${RIDESCAPES_PASSPHRASE:-}" ]]; then
            [[ -t 0 ]] || die "set RIDESCAPES_PASSPHRASE or run interactively for --encrypt"
            read -r -s -p "Passphrase: " RIDESCAPES_PASSPHRASE; echo >&2
            read -r -s -p "Confirm passphrase: " confirm; echo >&2
            [[ "$RIDESCAPES_PASSPHRASE" == "$confirm" ]] || die "passphrases do not match"
        fi
        export RIDESCAPES_PASSPHRASE
        local plain="$out_dir/.${BUNDLE_NAME}.plain.tar.gz"
        mv "$TMP_OUT" "$plain"
        TMP_OUT="$out_dir/.${BUNDLE_NAME}.enc.partial"
        openssl enc -aes-256-cbc -salt -pbkdf2 -iter 200000 \
            -pass env:RIDESCAPES_PASSPHRASE -in "$plain" -out "$TMP_OUT"
        rm -f "$plain"
    fi

    chmod 600 "$TMP_OUT"
    mv "$TMP_OUT" "$OUTPUT"
    TMP_OUT=""
    if [[ -n "${SUDO_USER:-}" ]] && id "$SUDO_USER" >/dev/null 2>&1; then
        chown "$SUDO_USER": "$OUTPUT"
    fi
    log "Backup written: $OUTPUT"
    log "Size: $(du -h "$OUTPUT" | awk '{print $1}')"
    log "Keep this file private (mode 0600) - it contains secrets and the TLS private key."
}

main() {
    umask 077
    parse_args "$@"
    preflight
    print_plan
    if (( DRY_RUN )); then
        exit 0
    fi
    STAGE_PARENT="$(mktemp -d "${TMPDIR:-/tmp}/ridescapes-backup.XXXXXX")"
    chmod 700 "$STAGE_PARENT"
    STAGE="$STAGE_PARENT/$BUNDLE_NAME"
    mkdir -p "$STAGE"

    backup_payload
    backup_db
    backup_media
    backup_redis
    backup_host
    write_metadata

    if (( SERVICES_STOPPED )); then
        compose start backend frontend >/dev/null
        SERVICES_STOPPED=0
    fi

    build_bundle
}

main "$@"
