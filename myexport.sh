# ▐▛███▛█   Claude Code v2.1.331
#▝▜██████▀  deepseek-flash · API Usage Billing
# ▝▝   ▝▝   ~/ridescape
#
#
#❯ write a script to export the entire application running from this directory   
#  ./ to another machine.   other than docker container, there is a redis server 
#  and an postgresql server running correct, and then a webserver with reverse   
#  proxy configuration, correct?  is that all?    can we export everything as    
#  one file to be recreated in another Ubuntu of the same version (24.04) and    
#  using the same userid "ubuntu"?                                               
#
#  Thought for 1s (ctrl+o to expand)
#
#● I'll start by reading what I already know about this deployment, then verify
#  the actual state of the machine.
#
#  Thought for 1s, listed 1 directory, recalled 2 memories (ctrl+o to expand)
#
#● Now let me verify the actual runtime topology rather than trusting the memory
#  notes alone.
#
#  Thought for 4s, ran 2 shell commands (ctrl+o to expand)
#
#● Key finding already: this app is not running in Docker at all. The compose
#  file is unused; the real stack is host services. Let me map the rest
#  precisely.
#
#  Thought for 6s, listed 1 directory, ran 2 shell commands · 1 failed (ctrl+o to expand)
#
#● Stack is clearer now. Let me capture the remaining moving parts: sizes,
#  Node/Python toolchains, certs, cron, firewall, and database connection
#  details.
#
#  Thought for 1m 13s, ran 4 shell commands (ctrl+o to expand)
#
#● Let me inspect the app config, database ownership/tables, and check for any
#  other processes tied to the app.
#
#  Thought for 6s, ran 4 shell commands (ctrl+o to expand)
#
#● One oddity to resolve: the default nginx vhost has certbot-managed TLS lines.
#  Let me see exactly what else nginx is serving and confirm the DB password
#  path.
#
#  Thought for 1m 5s, ran 3 shell commands (ctrl+o to expand)
#
#● The picture is nearly complete. Two things to settle before writing the
#  scripts: a restore rehearsal into a scratch database (to prove the
#  dump/restore path), and whether the app shells out to system binaries not in
#  the apt list.
#
#  Thought for 15s, ran 2 shell commands (ctrl+o to expand)
#
#● Two critical facts surfaced: the root disk is 99% full (534 MB free), so a
#  local ~1 GB bundle may not fit; and the app calls no external system binaries
#  beyond Python. I'll test the exact restore path in a scratch database and
#  measure what can be trimmed.
#
#  Thought for 40s, ran 2 shell commands (ctrl+o to expand)
#
#● Restore rehearsal caught a real bug: COMMENT ON EXTENSION fails when restoring
#  as the app role. I'll verify the fix (--no-comments) end-to-end, and check
#  the tar transform approach.
#
#  Thought for 10s, ran 2 shell commands (ctrl+o to expand)
#
#● Another real PostGIS trap: spatial_ref_sys is an extension config table,
#  dumped as data but not writable by the app role. Let me verify whether
#  production's copy is stock (safe to exclude) and rehearse again.
#
#  Thought for 1m 22s, ran 1 shell command (ctrl+o to expand)
#
#● Restore path is now proven: dump with --no-comments, exclude the stock
#  spatial_ref_sys data, restore as postgres with SET ROLE ridescapes, and all 86
#  routes / 194 nature stops / 10 users restore cleanly. Let me check file
#  ownership/symlinks and then write the two scripts.
#
#  Thought for 1m 33s, ran 2 shell commands (ctrl+o to expand)
#
#● Everything needed is now verified. I'll write two scripts: one exporter (with
#  local-file, SSH-stream, and stdout modes, plus optional encryption) and one
#  restore script that runs on the target. The bundle includes the app (minus
#  rebuildable caches), the Node 20 toolchain, database dumps, Redis RDB,
#  nginx/systemd units, and the ridescapes Let's Encrypt material.
#
#● Write(scripts/export_ridescapes.sh)
#  ⎿  Wrote 728 lines to scripts/export_ridescapes.sh
#       1 #!/usr/bin/env bash
#       2 # export_ridescapes.sh - build a single-file migration bundle fo
#         r Ridescapes.
#       3 #
#       4 # What is exported:
#       5 #   - /home/ubuntu/ridescape            (code, .venv, node_modul
#         es, .next, media, data)
#       6 #   - /home/ubuntu/.nvm                 (Node 20.20.1 used by ri
#         descapes-web.service)
#       7 #   - PostgreSQL 16 dumps               (ridescapes, ridescapes_
#     … +722 lines (~27 KB) (ctrl+o to expand)
#
#  Thought for 31s (ctrl+o to expand)
#
#● Before writing the restore script, two portability details to pin down: the
#  database's encoding/collation (the target may not have the same locale
#  generated), and whether the exclude flag is safe on databases without PostGIS.
#
#  Thought for 24s, ran 1 shell command (ctrl+o to expand)
#
#● Now the restore script for the target machine.
#
#● Write(scripts/restore_ridescapes.sh)
#  ⎿  Wrote 565 lines to scripts/restore_ridescapes.sh
#       1 #!/usr/bin/env bash
#       2 # restore_ridescapes.sh - rebuild the Ridescapes stack from a mi
#         gration bundle.
#       3 #
#       4 # Run on a fresh Ubuntu 24.04 x86_64 machine as root:
#       5 #   tar -xzf ridescapes-migration-<timestamp>.tar.gz
#       6 #   cd ridescapes-migration-<timestamp>
#       7 #   sudo ./restore.sh
#       8 #
#       9 # The bundle's payload is MOVED into place when possible (same f
#     … +557 lines (~19 KB) (ctrl+o to expand)
#
#  Thought for 1m 8s (ctrl+o to expand)
#
#● Now I'll make a few correctness fixes: record DB encoding/locale for the
#  target, harden the export exit trap, and add restore-side command checks.
#
#● Update(scripts/export_ridescapes.sh)
#  ⎿  Added 1 line
#      90          "rm -f -- '$REMOTE_PARTIAL'" >/dev/null 2>&1 || true
#      91      fi
#      92    fi
#      93 +  exit "$rc"                                                   
#      94  }
#      95  trap cleanup EXIT
#      96 
#
#  Thought for 1s (ctrl+o to expand)
#● Update(scripts/export_ridescapes.sh)
#  ⎿  Added 7 lines, removed 1 line
#      390  SQL
#      391    sudo -u postgres psql -d ridescapes -Atc 'SELECT version_num
#            FROM alembic_version' \
#      392      > "$ROOT/db/alembic_version.txt"
#      393 -  sudo -u postgres psql -d ridescapes -At -F '|' > "$ROOT/db/s
#          -patial_ref_sys.txt" <<'SQL'                                   
#      393 +  sudo -u postgres psql -At -F '|' > "$ROOT/db/spatial_ref_sys
#          +.txt" <<'SQL'                                                 
#      394  SELECT count(*),
#      395         md5(string_agg(srid::text || '|' || coalesce(auth_name,
#           '') || '|' ||
#      396             coalesce(auth_srid::text,'') || '|' || coalesce(srt
#           ext,'') || '|' ||
#      397             coalesce(proj4text,''), E'\n' ORDER BY srid))
#      398  FROM spatial_ref_sys;
#      399  SQL
#      400 +  sudo -u postgres psql -At -F '|' > "$ROOT/db/database_proper
#          +ties.txt" <<'SQL'                                             
#      401 +SELECT datname, pg_encoding_to_char(encoding), datcollate, dat
#          +ctype                                                         
#      402 +FROM pg_database                                              
#      403 +WHERE datname IN ('ridescapes', 'ridescapes_test')            
#      404 +ORDER BY datname;                                             
#      405 +SQL                                                           
#      406  }
#      407 
#      408  copy_config_material() {
#
#  Thought for 1s (ctrl+o to expand)
#
#● Update(scripts/export_ridescapes.sh)
#  ⎿  Added 1 line, removed 1 line
#      390  SQL
#      391    sudo -u postgres psql -d ridescapes -Atc 'SELECT version_num
#            FROM alembic_version' \
#      392      > "$ROOT/db/alembic_version.txt"
#      393 -  sudo -u postgres psql -At -F '|' > "$ROOT/db/spatial_ref_sys
#          -.txt" <<'SQL'                                                 
#      393 +  sudo -u postgres psql -d ridescapes -At -F '|' > "$ROOT/db/s
#          +patial_ref_sys.txt" <<'SQL'                                   
#      394  SELECT count(*),
#      395         md5(string_agg(srid::text || '|' || coalesce(auth_name,
#           '') || '|' ||
#      396             coalesce(auth_srid::text,'') || '|' || coalesce(srt
#           ext,'') || '|' ||
#
#  Thought for 2s, searched for 1 pattern (ctrl+o to expand)
#
#● Update(scripts/export_ridescapes.sh)
#  ⎿  Added 1 line, removed 1 line
#      540  - ridescapes-web.service : Next.js 127.0.0.1:3000
#      541  - nginx                  : TLS termination + reverse proxy 443
#            -> 127.0.0.1:3000
#      542  - PostgreSQL             : $(psql --version 2>/dev/null || ech
#           o unknown)
#      543 -- PostGIS                : $(sudo -u postgres psql -d ridescap
#          -es -Atc 'select extversion from pg_extension where extname=$$p
#          -ostgis$$')                                                    
#      543 +- PostGIS                : $(sudo -u postgres psql -d ridescap
#          +es -Atc "select extversion from pg_extension where extname = '
#          +postgis'")                                                    
#      544  - Redis                  : $(redis-server --version 2>/dev/nul
#           l | cut -d' ' -f1-3 || echo unknown)
#      545  - certbot                : $(certbot --version 2>&1 || echo un
#           known)
#      546  - Python venv            : $("$APP_DIR/backend/.venv/bin/pytho
#           n" --version 2>&1)
#
#● Update(scripts/export_ridescapes.sh)
#  ⎿  Added 8 lines, removed 7 lines
#      720    restart_services
#      721    log ""
#      722    log "Done. On the target:"
#      723 -  log "  tar -xzf $(basename -- "${OUTPUT:-$REMOTE_PATH}")"   
#      724 -  if [[ "$MODE" == stdout ]]; then                            
#      725 -    log "  (pipe the stream to a file, then extract it)"      
#      726 -    log "  cd ${BUNDLE_NAME} && sudo ./restore.sh"            
#      727 -  else                                                        
#      728 -    log "  cd ${BUNDLE_NAME} && sudo ./restore.sh"            
#      729 -  fi                                                          
#      723 +  local dest_name                                             
#      724 +  case "$MODE" in                                             
#      725 +    local)  dest_name="$(basename -- "$OUTPUT")" ;;           
#      726 +    remote) dest_name="$(basename -- "$REMOTE_PATH")" ;;      
#      727 +    stdout) dest_name="${BUNDLE_NAME}.tar.gz" ;;              
#      728 +  esac                                                        
#      729 +  log "  tar -xzf ${dest_name}"                               
#      730 +  log "  cd ${BUNDLE_NAME} && sudo ./restore.sh"              
#      731    if (( ENCRYPT == 1 )); then
#      732      log "Decrypt first: openssl enc -d -aes-256-cbc -pbkdf2 -i
#           ter 200000 -md sha256 -in <file>.enc | tar -xzf -"
#      733    fi
#
#  Thought for 2s (ctrl+o to expand)
#
#● Update(scripts/restore_ridescapes.sh)
#  ⎿  Added 1 line, removed 1 line
#      117    getent passwd "$APP_USER" >/dev/null || die "user '$APP_USER
#           ' does not exist; create it first"
#      118 
#      119    local cmd
#      120 -  for cmd in tar gzip sha256sum apt-get systemctl psql pg_rest
#          -ore pg_dump redis-cli nginx certbot curl install cp mv stat df
#          - getent locale realpath sed awk grep; do                      
#      120 +  for cmd in tar gzip sha256sum apt-get systemctl sudo psql pg
#          +_restore pg_dump redis-cli nginx certbot curl install cp mv st
#          +at df getent locale realpath sed awk grep cut; do             
#      121      command -v "$cmd" >/dev/null 2>&1 || {
#      122        if [[ "$cmd" == "psql" || "$cmd" == "pg_restore" || "$cm
#           d" == "pg_dump" || "$cmd" == "redis-cli" || "$cmd" == "nginx"
#           || "$cmd" == "certbot" ]]; then
#      123          # Installed by apt below.
#
#● Update(scripts/restore_ridescapes.sh)
#  ⎿  Added 2 lines, removed 1 line
#      242 
#      243    backup_existing_files
#      244 
#      245 -  systemctl stop ridescapes-web.service ridescapes-api.service
#          - 2>/dev/null || true                                          
#      245 +  systemctl stop ridescapes-web.service 2>/dev/null || true   
#      246 +  systemctl stop ridescapes-api.service 2>/dev/null || true   
#      247 
#      248    if [[ -e "$APP_DIR" || -L "$APP_DIR" ]]; then
#      249      local app_backup="$HOME_DIR/ridescape.pre-restore-${STAMP}
#           "
#
#  Thought for 5s, ran 1 shell command (ctrl+o to expand)
#
#● Update(scripts/export_ridescapes.sh)
#  ⎿  Added 2 lines
#      246      if (( avail_mb < est_mb )); then
#      247        if (( TIGHT_DISK == 1 )); then
#      248          warn "free space is tight; continuing because --allow-
#           tight-disk was given"
#      249 +      elif (( DRY_RUN == 1 )); then                           
#      250 +        warn "dry run: a local bundle would need about ${est_m
#          +b} MB, only ${avail_mb} MB free"                              
#      251        else
#      252          die "not enough free space for a local bundle. Use --r
#           emote HOST:PATH or --stdout, point --output at larger storage,
#            or pass --allow-tight-disk."
#      253        fi
#
#  Thought for 1s (ctrl+o to expand)
#
#● Now a dry run to validate the preflight, manifest inputs, and plan without
#  stopping anything.
#
#  Thought for 5s, ran 1 shell command (ctrl+o to expand)
#
#● Dry run passes. Now I'll run a full export to stdout, validate the gzip stream
#  with gzip -t, and measure the exact bundle size — without needing local disk
#  space.
#
#  Thought for 1s, ran 1 shell command (ctrl+o to expand)
#
#● A bug in the manifest generation ($1 unbound). Let me locate and fix it.
#
#  Thought for 1s, searched for 1 pattern, ran 1 shell command (ctrl+o to expand)
#
#● Update(scripts/export_ridescapes.sh)
#  ⎿  Added 1 line, removed 1 line
#      707    done
#      708    dump_redis "$ROOT/db/redis-dump.rdb"
#      709    write_role_sql "$ROOT/db/ridescapes_role.sql"
#      710 -  write_db_metadata                                           
#      710 +  write_db_metadata "$ROOT/db/expected_counts.txt"            
#      711    copy_config_material
#      712 
#      713    install -m 755 "$(dirname -- "${BASH_SOURCE[0]}")/restore_ri
#           descapes.sh" "$ROOT/restore.sh"
#
#  Thought for 22s, ran 1 shell command (ctrl+o to expand)
#
#● Full export validated: 419 MiB, gzip checksum clean, 2m19s. Now I'll inspect
#  the archive structure and capture the generated manifest/metadata in one pass
#  (without saving the 419 MiB bundle).
#
#● Write(/tmp/tar-capture.sh)
#  ⎿  Wrote 12 lines to /tmp/tar-capture.sh
#       1 #!/bin/sh
#       2 # GNU tar --to-command helper: record every member name, capture
#          small metadata.
#       3 echo "$TAR_FILENAME" >> /tmp/ridescapes-bundle-list.txt
#       4 case "$TAR_FILENAME" in
#       5   */MANIFEST.txt|*/RESTORE.md|*/SHA256SUMS|*/db/expected_counts.
#         txt|*/db/database_properties.txt|*/db/alembic_version.txt|*/db/s
#         patial_ref_sys.txt|*/db/expected_redis_dbsize.txt|*/db/payload_b
#         ytes.txt|*/db/ridescapes_role.sql|*/restore.sh)
#       6     out="/tmp/captured-$(printf '%s' "$TAR_FILENAME" | tr '/' '_
#     … +7 lines (ctrl+o to expand)
#
#  Thought for 7s, read 1 file, ran 1 shell command (ctrl+o to expand)
#
#● Archive structure is correct and caches/other site are excluded. Let me
#  inspect the captured manifest and metadata, and confirm the sensitive service
#  files are present.
#
#  Thought for 11s, ran 2 shell commands (ctrl+o to expand)
#
#● The member list only covers regular files; symlinks and empty dirs are handled
#  internally. Let me verify those in the scratch extraction tree.
#
#  Thought for 50s, searched for 1 pattern, ran 3 shell commands (ctrl+o to expand)
#
#● Structure and TLS symlinks verified. I found three hardening fixes: create the
#  backup dir before DB backups, allow curl to be installed by apt, and back up
#  any Redis AOF before replacing it. I'll also polish the manifest.
#
#● Update(scripts/restore_ridescapes.sh)
#  ⎿  Added 1 line, removed 1 line
#      119    local cmd
#      120    for cmd in tar gzip sha256sum apt-get systemctl sudo psql pg
#           _restore pg_dump redis-cli nginx certbot curl install cp mv st
#           at df getent locale realpath sed awk grep cut; do
#      121      command -v "$cmd" >/dev/null 2>&1 || {
#      122 -      if [[ "$cmd" == "psql" || "$cmd" == "pg_restore" || "$cm
#          -d" == "pg_dump" || "$cmd" == "redis-cli" || "$cmd" == "nginx" 
#          -|| "$cmd" == "certbot" ]]; then                               
#      122 +      if [[ "$cmd" == "psql" || "$cmd" == "pg_restore" || "$cm
#          +d" == "pg_dump" || "$cmd" == "redis-cli" || "$cmd" == "nginx" 
#          +|| "$cmd" == "certbot" || "$cmd" == "curl" ]]; then           
#      123          # Installed by apt below.
#      124          continue
#      125        fi
#
#● Update(scripts/restore_ridescapes.sh)  ⎿  Added 1 line
#      233 
#      234  prepare_existing_install() {
#      235    local db
#      236 +  install -d -m 700 "$BACKUP_DIR"                             
#      237    for db in "${RESTORE_DBS[@]}"; do
#      238      if db_exists "$db"; then
#      239        (( FORCE == 1 )) || die "database '$db' already exists; 
#           re-run with --force to back it up and replace it"
#
#● Update(scripts/restore_ridescapes.sh)
#  ⎿  Added 3 lines
#      389    if [[ -f /var/lib/redis/dump.rdb ]]; then
#      390      cp -a -- /var/lib/redis/dump.rdb "$BACKUP_DIR/redis-dump.r
#           db.pre-restore" || true
#      391    fi
#      392 +  if [[ -d /var/lib/redis/appendonlydir ]]; then              
#      393 +    cp -a -- /var/lib/redis/appendonlydir "$BACKUP_DIR/redis-a
#          +ppendonlydir.pre-restore" || true                             
#      394 +  fi                                                          
#      395    rm -f -- /var/lib/redis/dump.rdb
#      396    rm -rf -- /var/lib/redis/appendonlydir
#      397 
#
#● Update(scripts/export_ridescapes.sh)
#  ⎿  Added 1 line, removed 1 line
#      521 
#      522  write_manifest() {
#      523    local db_sizes
#      524 -  db_sizes="$(sudo -u postgres psql -At -F '|' -c "select datn
#          -ame, pg_size_pretty(pg_database_size(datname)) from pg_databas
#          -e where datname in ('ridescapes','ridescapes_test') order by 1
#          -" | paste -sd', ' -)"                                         
#      524 +  db_sizes="$(sudo -u postgres psql -At -F '|' -c "select datn
#          +ame, pg_size_pretty(pg_database_size(datname)) from pg_databas
#          +e where datname in ('ridescapes','ridescapes_test') order by 1
#          +" | paste -sd, - | sed 's/,/, /g')"                           
#      525    cat > "$ROOT/MANIFEST.txt" <<EOF
#      526  RIDESCAPES MIGRATION BUNDLE
#      527  ===========================
#
#  Thought for 2s (ctrl+o to expand)
#
#● Update(scripts/export_ridescapes.sh)
#  ⎿  Added 2 lines
#      548  - Python venv            : $("$APP_DIR/backend/.venv/bin/pytho
#           n" --version 2>&1)
#      549  - Node (nvm)             : $("$NVM_DIR/versions/node/v20.20.1/
#           bin/node" --version 2>&1)
#      550  - Next.js                : $(sed -n 's/.*"next": "\([^"]*\)".*
#           /\1/p' "$APP_DIR/frontend/package.json" | head -1)
#      551 +- ClamAV                 : not installed; with RS_MEDIA_SKIP_S
#          +CAN=false uploads are                                         
#      552 +                           recorded as pending/no_scanner and 
#          +still served (same as source)                                 
#      553 
#      554  SERVICE STATE AT EXPORT
#      555  -----------------------
#
#  Thought for 38s, ran 1 shell command (ctrl+o to expand)
#
#● Update(scripts/export_ridescapes.sh)
#  ⎿  Added 2 lines, removed 1 line
#      304    done
#      305    if (( any == 1 )); then
#      306      log "Stopping ${APP_SERVICES[*]} for a consistent snapshot
#            (brief downtime)..."
#      307 -    systemctl stop ridescapes-web.service ridescapes-api.servi
#          -ce                                                            
#      307 +    systemctl stop ridescapes-web.service                     
#      308 +    systemctl stop ridescapes-api.service                     
#      309      SERVICES_STOPPED=1
#      310      log "Application services stopped."
#      311    else
#
#  Thought for 13s (ctrl+o to expand)
#
#● Both scripts pass syntax checks. Let me run the help paths and the final dry
#  run, then clean up test artifacts.
#
#  Thought for 18s, ran 1 shell command (ctrl+o to expand)
#
#● Update(scripts/restore_ridescapes.sh)
#  ⎿  Added 4 lines
#      115      warn "target architecture is $(uname -m), bundle was built
#            on x86_64"
#      116    fi
#      117    getent passwd "$APP_USER" >/dev/null || die "user '$APP_USER
#           ' does not exist; create it first"
#      118 +  local app_home                                              
#      119 +  app_home="$(getent passwd "$APP_USER" | cut -d: -f6)"       
#      120 +  [[ "$app_home" == "$HOME_DIR" ]] \                          
#      121 +    || die "user '$APP_USER' has home '$app_home'; this bundle
#          + expects $HOME_DIR"                                           
#      122 
#      123    local cmd
#      124    for cmd in tar gzip sha256sum apt-get systemctl sudo psql pg
#           _restore pg_dump redis-cli nginx certbot curl install cp mv st
#           at df getent locale realpath sed awk grep cut; do
#
#  Thought for 9s (ctrl+o to expand)
#
#● Update(scripts/export_ridescapes.sh)
#  ⎿  Added 4 lines, removed 3 lines
#      38  # PostgreSQL SCRAM verifier. Keep it mode 0600 and prefer --enc
#          rypt.
#      39  set -Eeuo pipefail
#      40 
#      41 -APP_USER="${APP_USER:-ubuntu}"                                 
#      42 -APP_DIR="${APP_DIR:-/home/ubuntu/ridescape}"                   
#      43 -NVM_DIR="${NVM_DIR:-/home/ubuntu/.nvm}"                        
#      41 +# The systemd units and restore path are hardcoded to these loc
#         +ations.                                                        
#      42 +APP_USER="ubuntu"                                              
#      43 +APP_DIR="/home/ubuntu/ridescape"                               
#      44 +NVM_DIR="/home/ubuntu/.nvm"                                    
#      45  APP_SERVICES=(ridescapes-api.service ridescapes-web.service)
#      46  STAMP="$(date +%Y%m%d-%H%M%S)"
#      47  BUNDLE_NAME="ridescapes-migration-${STAMP}"
#
#  Thought for 12s (ctrl+o to expand)
#
#● The scripts are complete and validated. Let me clean up the test artifacts and
#  do a final syntax check.
#
#  Thought for 11s, ran 1 shell command, wrote 1 memory (ctrl+o to expand)
#
#● Final end-to-end check of the finished scripts, including the encryption path:
#  stream an encrypted bundle, decrypt it, and validate the gzip archive.
#
#  Thought for 3s, ran 1 shell command (ctrl+o to expand)
#
#● One last polish: the success message should show the decrypt command instead
#  of a bare tar command when encryption is on.
#
#● Update(scripts/export_ridescapes.sh)
#  ⎿  Added 5 lines, removed 1 line
#      733      stdout) dest_name="${BUNDLE_NAME}.tar.gz" ;;
#      734    esac
#      735    log "  tar -xzf ${dest_name}"
#      736 +  if (( ENCRYPT == 1 )); then                                 
#      737 +    log "  (or decrypt first: openssl enc -d -aes-256-cbc -pbk
#          +df2 -iter 200000 -md sha256 -in ${dest_name} | tar -xzf -)"   
#      738 +  fi                                                          
#      739    log "  cd ${BUNDLE_NAME} && sudo ./restore.sh"
#      740    if (( ENCRYPT == 1 )); then
#      738 -    log "Decrypt first: openssl enc -d -aes-256-cbc -pbkdf2 -i
#          -ter 200000 -md sha256 -in <file>.enc | tar -xzf -"            
#      741 +    log ""                                                    
#      742 +    log "Bundle is encrypted; RESTORE.md contains the exact de
#          +cryption command."                                            
#      743    fi
#      744  }
#      745 
#
#  Thought for 1s (ctrl+o to expand)
#
#● Update(scripts/export_ridescapes.sh)
#  ⎿  Added 3 lines, removed 2 lines
#      732      remote) dest_name="$(basename -- "$REMOTE_PATH")" ;;
#      733      stdout) dest_name="${BUNDLE_NAME}.tar.gz" ;;
#      734    esac
#      735 -  log "  tar -xzf ${dest_name}"                               
#      735    if (( ENCRYPT == 1 )); then
#      737 -    log "  (or decrypt first: openssl enc -d -aes-256-cbc -pbk
#          -df2 -iter 200000 -md sha256 -in ${dest_name} | tar -xzf -)"   
#      736 +    log "  openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -m
#          +d sha256 -in ${dest_name} | tar -xzf -"                       
#      737 +  else                                                        
#      738 +    log "  tar -xzf ${dest_name}"                             
#      739    fi
#      740    log "  cd ${BUNDLE_NAME} && sudo ./restore.sh"
#      741    if (( ENCRYPT == 1 )); then
#
#  Thought for 22s (ctrl+o to expand)
#
#● One important fix: the user extracts the tar as ubuntu, so /etc files in the
#  payload would otherwise be owned by ubuntu. The restore script must force root
#  ownership on systemd/nginx/Let's Encrypt files.
#
#● Update(scripts/restore_ridescapes.sh)
#  ⎿  Added 13 lines
#      301      tar -C "$PAYLOAD" -cf - var | tar -C / -xpf - --same-owner
#      302    fi
#      303 
#      304 +  # The tarball is normally extracted by the 'ubuntu' user, so
#          + files copied out                                             
#      305 +  # of payload/etc inherit that ownership. Root-owned service/
#          +key files must be                                             
#      306 +  # root-owned on the target.                                 
#      307 +  chown -Rh root:root \                                       
#      308 +    /etc/systemd/system/ridescapes-api.service \              
#      309 +    /etc/systemd/system/ridescapes-web.service \              
#      310 +    /etc/nginx/sites-available/ridescapes.fit \               
#      311 +    /etc/letsencrypt                                          
#      312 +  chmod 644 \                                                 
#      313 +    /etc/systemd/system/ridescapes-api.service \              
#      314 +    /etc/systemd/system/ridescapes-web.service \              
#      315 +    /etc/nginx/sites-available/ridescapes.fit                 
#      316 +                                                              
#      317    chown -R "$APP_USER:$APP_USER" "$APP_DIR" "$NVM_DIR"
#      318    install -d -o www-data -g www-data -m 755 /var/www/certbot
#      319    chown -R www-data:www-data /var/www/certbot
#
#  Thought for 36s, ran 2 shell commands (ctrl+o to expand)
#
#● Correction: Ridescapes is not running in Docker
#
#  Docker is installed on this host, but docker ps shows only unrelated projects
#  (sg-health-explorer, lldap, a PHP container). The repo's docker-compose.yml is
#  not the production runtime. The live app is host-native.
#
#  What is actually running
#
#  ┌───────────────────────────┬─────────────────────────────────────────────┐
#  │         Component         │                   Details                   │
#  ├───────────────────────────┼─────────────────────────────────────────────┤
#  │ PostgreSQL 16.15 +        │ 127.0.0.1:5432; DBs ridescapes (34 MB) and  │
#  │ PostGIS 3.4.2             │ ridescapes_test (18 MB); role ridescapes    │
#  ├───────────────────────────┼─────────────────────────────────────────────┤
#  │ Redis 7.0.15              │ 127.0.0.1:6379; 808 keys; RDB persistence,  │
#  │                           │ AOF off, no password                        │
#  ├───────────────────────────┼─────────────────────────────────────────────┤
#  │                           │ ports 80/443; Let's Encrypt cert for        │
#  │ nginx 1.24.0              │ ridescapes.fit; reverse proxy to            │
#  │                           │ 127.0.0.1:3000                              │
#  ├───────────────────────────┼─────────────────────────────────────────────┤
#  │ ridescapes-api.service    │ FastAPI/uvicorn on 127.0.0.1:8000, runs as  │
#  │                           │ ubuntu, enabled                             │
#  ├───────────────────────────┼─────────────────────────────────────────────┤
#  │ ridescapes-web.service    │ Next.js 15.1.6 on 127.0.0.1:3000, runs as   │
#  │                           │ ubuntu, enabled                             │
#  ├───────────────────────────┼─────────────────────────────────────────────┤
#  │ Toolchain                 │ Node 20.20.1 via nvm (/home/ubuntu/.nvm),   │
#  │                           │ Python 3.12.3 venv in backend/.venv         │
#  ├───────────────────────────┼─────────────────────────────────────────────┤
#  │ App data                  │ backend/media = 60 MB, backend/data = 8 MB  │
#  ├───────────────────────────┼─────────────────────────────────────────────┤
#  │ TLS automation            │ certbot 2.9.0, certbot.timer, deploy hook   │
#  │                           │ reloads nginx, webroot /var/www/certbot     │
#  └───────────────────────────┴─────────────────────────────────────────────┘
#
#  There is no separate background/ARQ worker process and no user crontab. Also
#  not part of Ridescapes: the cybersecai.cloud nginx vhost and its /discussion
#  proxy to :8080, the app on :8090, and all Docker containers/images.
#
#  External things a bundle cannot move: DNS A records for ridescapes.fit / www,
#  cloud security-group/firewall rules (UFW is inactive here), and the public IP.
#
#  The scripts
#
#  I wrote:
#
#  - scripts/export_ridescapes.sh — builds the one-file bundle
#  - scripts/restore_ridescapes.sh — embedded in the bundle as restore.sh
#
#  The bundle includes the app directory, Node toolchain, both PostgreSQL dumps
#  plus the role verifier, the Redis RDB, systemd units, nginx vhost, and only
#  the ridescapes.fit Let's Encrypt material. It excludes Docker, the
#  cybersecai.cloud vhost, rebuildable caches, and database service configs.
#
#  Recommended command (your disk is 99% full)
#
#  The root filesystem has only 530 MB free; the bundle measures 419 MiB. The
#  exporter therefore defaults to streaming directly to the new machine:

  cd /home/ubuntu/ridescape
  sudo ./scripts/export_ridescapes.sh --encrypt \
    --remote ubuntu@peterride:/home/ubuntu/ridescapes-migration.tar.gz

#  This writes one file on the target as
#  /home/ubuntu/ridescapes-migration.tar.gz.enc and briefly stops/restarts the
#  two app services for a consistent snapshot. Add --no-quiesce if you cannot
#  take the ~2–3 minute outage (uploads during export may be missed). SSH key
#  auth is recommended.
#
#  On the target:
#
#  ssh ubuntu@NEW_HOST
#  cd /home/ubuntu
#  openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -md sha256 \
#    -in ridescapes-migration.tar.gz.enc | tar -xzf -
#  cd ridescapes-migration-*
#  sudo ./restore.sh
#
#  The restore script installs postgresql-16, PostGIS, Redis, nginx, certbot,
#  curl, and locales; restores the role, databases (with source
#  encoding/collation), and Redis; places files with correct ownership; starts
#  services; and runs health checks. It refuses to overwrite an existing install
#  unless you pass --force, and it backs up existing data first.
#
#  A local file is possible with --output /mnt/backup/... (needs ~1 GB free), or
#  --stdout. Docker images show 11.27 GB reclaimable, but they belong to other
#  projects — don't prune blindly.
#
#  External steps after restore
#
#  1. Point ridescapes.fit and www.ridescapes.fit A records at the new host.
#  2. Allow inbound TCP 80/443 (and 22) in the cloud firewall; open UFW if
#     enabled.
#  3. After DNS cutover: sudo certbot renew --dry-run.
#  4. Verify https://ridescapes.fit/api/v1/health.
#
#  The copied certificate is valid until Feb 20, 2027; renewal needs DNS and port
#  80 pointed at the new host.
#
#  What I verified
#
#  - Full export ran end-to-end, including encryption/decryption: 440,022,560 
#    bytes (~419 MiB), gzip-validated, 37,488 regular-file members plus
#    directories/symlinks; exclusions and TLS symlinks checked.
#  - Database restore was rehearsed into a scratch DB: 86 routes, 194 nature 
#    stops, 68 heritage stops, 10 users, 204 media assets, tables owned by
#    ridescapes, app role write test passed, PostGIS fingerprint matches stock.
#  - Not run end-to-end on a second physical host (none was available); the
#    restore script is syntax-checked and the critical DB path is proven.
#
#  The bundle contains the TLS private key, RS_SECRET_KEY, and the DB SCRAM
#  verifier. Keep it mode 0600, use --encrypt, and delete it after a successful
#  migration. The target must use the same ubuntu user with home /home/ubuntu,
#  Ubuntu 24.04, and x86_64 — the restore script checks all three.
#
#✻ Worked for 27m 11s · done 1:42 PM
#
#※ recap: Goal: migrate Ridescapes to another Ubuntu 24.04 host as one file. The exporter and restore scripts are written and validated, and the full 419 MiB bundle test passed. Next: run the encrypted export to the new host. (turn off recaps in /config)
