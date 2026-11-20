#!/usr/bin/env bash
# Article D2, measurement [O] 2 (docs/article_d2/protocol_o1.md, section 10; decision 14 of the author): the holder of
# the connections, nginx 1.24.0 in user space. Own prefix (-p) and configuration (-c) under PREFIX, worker_processes 1,
# worker_connections 200000 (not less than 2*10^5), keepalive_timeout 600s so that the connections live through a whole
# block of cells: a deviation from the package file for the measurement. Listens on 127.0.0.1:SERVICE_PORT (8000, the
# port the agent watches) and on 127.0.0.1:OTHER_PORT (8010, placement "other port"); every request gets 204 without a
# body (the clients of o2_agent.py send one GET per connection, which then idles in keep-alive). No access log; an empty
# logs/access.log is left for a collector that tails one. Run as the normal user, in the network namespace where the
# connections are wanted (o2_measure.sh runs it through `ip netns exec` for the part with sudo). It never touches the
# system nginx service (masked on this machine).
#
#   bash stand/scripts/o2_hold.sh conf   PREFIX [SERVICE_PORT [OTHER_PORT]]   print the configuration
#   bash stand/scripts/o2_hold.sh test   PREFIX [SERVICE_PORT [OTHER_PORT]]   write it and check it with nginx -t
#   bash stand/scripts/o2_hold.sh start  PREFIX [SERVICE_PORT [OTHER_PORT]]   write, check, start, wait for LISTEN
#   bash stand/scripts/o2_hold.sh stop   PREFIX                               SIGTERM, SIGKILL after 10 s
#   bash stand/scripts/o2_hold.sh status PREFIX [SERVICE_PORT [OTHER_PORT]]
#
# Environment: NGINX [/usr/sbin/nginx].
set -uo pipefail
NGINX=${NGINX:-/usr/sbin/nginx}
VERSION=1.24.0
WORKER_CONNECTIONS=200000
NOFILE=1048576
die() { echo "o2_hold: $*" >&2; exit 1; }

CMD=${1:-}
P=${2:-}
[ -n "$CMD" ] && [ -n "$P" ] || die "usage: o2_hold.sh conf|test|start|stop|status PREFIX [SERVICE_PORT [OTHER_PORT]]"
case "$P" in /*) ;; *) P=$(pwd)/$P ;; esac
P=${P%/}
SP=${3:-8000}
OP=${4:-8010}
case "$SP$OP" in *[!0-9]*) die "ports must be numbers: $SP $OP" ;; esac
[ "$SP" != "$OP" ] || die "the service port and the other port must differ"
PIDF=$P/logs/nginx.pid

conf() {
  cat <<EOF
# written by stand/scripts/o2_hold.sh: holder of idle connections for measurement [O] 2 of article D2
# (docs/article_d2/protocol_o1.md, section 10); deviation from the package file for the measurement
worker_processes 1;
worker_rlimit_nofile $NOFILE;
pid "$PIDF";
error_log "$P/logs/error.log";

events {
    worker_connections $WORKER_CONNECTIONS;
}

http {
    access_log off;
    keepalive_timeout 600s;
    client_body_temp_path "$P/tmp/client_body";
    proxy_temp_path "$P/tmp/proxy";
    fastcgi_temp_path "$P/tmp/fastcgi";
    uwsgi_temp_path "$P/tmp/uwsgi";
    scgi_temp_path "$P/tmp/scgi";

    server {
        listen 127.0.0.1:$SP;
        listen 127.0.0.1:$OP;
        location / {
            return 204;
        }
    }
}
EOF
}

write_conf() {
  mkdir -p "$P/conf" "$P/logs" "$P/tmp" || die "cannot create $P"
  conf > "$P/conf/nginx.conf" || die "cannot write $P/conf/nginx.conf"
  [ -e "$P/logs/access.log" ] || : > "$P/logs/access.log"
}

# set_e_args <output of nginx -v>: E_ARGS=(-e <error log>) for nginx 1.19.5 and later, else empty. An older nginx (1.18 on
# Ubuntu 22.04, e.g. a CI runner) rejects -e, opens its compiled-in error log and only warns when it cannot; an
# unreadable version counts as new; the same threshold as stand/mininet/realsrv.nginx_has_e. start() wants $VERSION
# (1.24.0), which has -e.
E_ARGS=()
set_e_args() {
  local ver
  ver=$(printf '%s\n' "$1" | sed -n 's#.*nginx/\([0-9][0-9.]*\).*#\1#p' | head -n 1)
  if [ -z "$ver" ] || [ "$(printf '%s\n' 1.19.5 "$ver" | sort -V | head -n 1)" = 1.19.5 ]; then
    E_ARGS=(-e "$P/logs/error.log")
  else
    E_ARGS=()
  fi
}

nginx_t() { "$NGINX" -t -q -p "$P/" -c "$P/conf/nginx.conf" "${E_ARGS[@]}"; }

master_alive() {      # the pid file names a live nginx master of this prefix
  local pid title
  [ -s "$PIDF" ] || return 1
  pid=$(cat "$PIDF")
  [ -r "/proc/$pid/cmdline" ] || return 1
  title=$(tr '\0' ' ' < "/proc/$pid/cmdline")
  case "$title" in "nginx: master process"*"-p $P/ "*) return 0 ;; esac
  return 1
}

listening() { [ -n "$(ss -Hltn "( sport = :$1 )" 2>/dev/null)" ]; }

start() {
  local v i port
  v=$("$NGINX" -v 2>&1) || die "cannot run $NGINX"
  case "$v" in *"nginx/$VERSION"*) ;; *) die "nginx $VERSION is wanted, found: $v" ;; esac
  E_ARGS=(-e "$P/logs/error.log")      # the measurement runs nginx $VERSION (1.24.0), which has -e
  master_alive && die "a holder runs at $P already (pid $(cat "$PIDF"))"
  for port in "$SP" "$OP"; do
    listening "$port" && die "port $port is taken in this namespace: $(ss -Hltn "( sport = :$port )" | head -1)"
  done
  write_conf
  ulimit -n "$NOFILE" 2>/dev/null || die "cannot set ulimit -n $NOFILE (hard limit $(ulimit -Hn))"
  nginx_t || die "nginx -t failed for $P/conf/nginx.conf (see $P/logs/error.log)"
  "$NGINX" -p "$P/" -c "$P/conf/nginx.conf" "${E_ARGS[@]}" || die "nginx did not start (see $P/logs/error.log)"
  for i in $(seq 1 100); do
    if master_alive && listening "$SP" && listening "$OP"; then
      echo "holder: $v, pid $(cat "$PIDF"), 127.0.0.1:$SP and 127.0.0.1:$OP, worker_connections $WORKER_CONNECTIONS," \
           "keepalive_timeout 600s, ulimit -n $(ulimit -n), prefix $P"
      return 0
    fi
    sleep 0.1
  done
  die "nginx is not listening on $SP and $OP after 10 s (see $P/logs/error.log)"
}

stop() {
  local pid i
  if ! master_alive; then echo "holder: not running at $P"; return 0; fi
  pid=$(cat "$PIDF")
  kill -TERM "$pid" 2>/dev/null
  for i in $(seq 1 100); do
    kill -0 "$pid" 2>/dev/null || { echo "holder: stopped (pid $pid)"; return 0; }
    sleep 0.1
  done
  pkill -KILL -P "$pid" 2>/dev/null
  kill -KILL "$pid" 2>/dev/null
  echo "holder: killed after 10 s (pid $pid)"
}

status() {
  local est
  if master_alive; then echo "holder: running, pid $(cat "$PIDF"), prefix $P"; else echo "holder: not running at $P"; fi
  for port in "$SP" "$OP"; do
    est=$(ss -Htn state established "( sport = :$port )" 2>/dev/null | wc -l)
    echo "port $port: $(listening "$port" && echo listening || echo 'not listening'), $est established"
  done
}

case "$CMD" in
  conf) conf ;;
  test) master_alive && die "a holder runs at $P (nginx -t would empty its pid file)"
        nv=$("$NGINX" -v 2>&1) || die "cannot run $NGINX"
        set_e_args "$nv"; write_conf; nginx_t && echo "holder: $P/conf/nginx.conf passes nginx -t" ;;
  start) start ;;
  stop) stop ;;
  status) status ;;
  *) die "unknown command $CMD (conf, test, start, stop, status)" ;;
esac
