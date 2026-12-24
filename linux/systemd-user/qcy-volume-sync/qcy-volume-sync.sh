#!/usr/bin/env bash
# qcy-volume-sync — mantém o volume do HFP (headset-head-unit) coerente com o
# A2DP do QCY H3S e segura o perfil HFP durante ligações.
#
# Por que existe:
#  - O WirePlumber guarda rotas separadas (headset-output vs headset-hf-output);
#    quando o perfil HFP nasce ele pode restaurar 100% e o volume "pula".
#  - O autoswitch do WirePlumber só considera streams de CAPTURA para manter o
#    HFP: se o app de ligação pausa o mic (ex.: ChatGPT enquanto fala), ele
#    restaura A2DP em 4 s, derruba o sink HFP no meio da ligação e o áudio
#    cai no sink padrão. Mantemos um parec dummy no mic BT enquanto a ligação
#    está ativa para o source bluetooth continuar linkado e o HFP ficar de pé.
#
# Regras:
#  - A2DP ativo: salva o volume escolhido pelo usuário em STATE_FILE.
#  - HFP em ligação: volume 100% e keeper ligado.
#  - HFP em ditado/transcrição: volume salvo do A2DP (sem pular p/ 100%).
set -u
CARD="bluez_card.84_AC_60_05_55_2C"
SINK_PREFIX="bluez_output.84_AC_60_05_55_2C"
MIC_SOURCE="bluez_input.84:AC:60:05:55:2C"
STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/qcy-volume-sync"
STATE_FILE="$STATE_DIR/volume"
CALL_SEEN="$STATE_DIR/call_seen"
CALL_GRACE=10

mkdir -p "$STATE_DIR"
log() { printf '%s qcy-volume-sync: %s\n' "$(date '+%F %T')" "$*"; }

get_profile() {
  pactl list cards 2>/dev/null | awk -v card="$CARD" '
    /^Card #/ { f=0 }
    index($0, "Name: " card) { f=1 }
    f && /Active Profile:/ { print $3; exit }
  '
}

get_sink() {
  pactl list short sinks 2>/dev/null | awk -v p="$SINK_PREFIX" 'substr($2,1,length(p))==p { print $2; exit }'
}

get_vol_pct() {
  local s="$1"
  pactl get-sink-volume "$s" 2>/dev/null | grep -oE '[0-9]+%' | head -1 | tr -d '%'
}

save_state() {
  local v="$1"
  [[ "$v" =~ ^[0-9]+$ ]] || return 0
  printf '%s\n' "$v" > "$STATE_FILE.tmp" && mv "$STATE_FILE.tmp" "$STATE_FILE"
}

# kind|corked|pid|app|binary|media|role
list_streams() {
  local kind="$1" what="$2"
  pactl list "$what" 2>/dev/null | awk -v kind="$kind" '
    function val(line,   v) {
      v = line
      sub(/^[^=]*= "/, "", v)
      sub(/"$/, "", v)
      return v
    }
    function flush() {
      if (have)
        printf "%s|%s|%s|%s|%s|%s|%s\n", kind, corked, pid, app, bin, media, role
    }
    /^(Sink Input|Source Output) #[0-9]+/ { flush(); have=1; corked="no"; pid=""; app=""; bin=""; media=""; role=""; next }
    /^\tCorked:/ { corked=$2; next }
    /^\t\tapplication\.name = / { app=val($0); next }
    /^\t\tapplication\.process\.binary = / { bin=val($0); next }
    /^\t\tapplication\.process\.id = / { pid=val($0); next }
    /^\t\tmedia\.name = / { media=val($0); next }
    /^\t\tmedia\.role = / { role=val($0); next }
    END { flush() }
  '
}

# 0 = ligação ativa, 1 = não
call_active_now() {
  local all
  all="$(
    list_streams OUT sink-inputs
    list_streams IN source-outputs
  )"
  [[ -z "$all" ]] && return 1
  printf '%s\n' "$all" | awk -F'|' '
    {
      kind=$1; corked=$2; pid=$3; app=$4; bin=$5; media=$6; role=$7
      if (corked == "yes") next
      l = tolower(app " | " bin " | " media " | " role)
      if (l ~ /(^|[^a-z])(hex|groq|openwhispr|whisper|dictat|parec|pacat|keepalive|pw-record|arecord|ffmpeg|lavf)([^a-z]|$)/) next
      if (l ~ /(^|[^a-z])(phone|communication)([^a-z]|$)/) call=1
      if (l ~ /agentcall|phone|call|voice/) call=1
      if (l ~ /telegram|whatsapp|discord|zoom|slack|skype|signal|element|teams|chatgpt|openbot/) call=1
      if (pid != "") seen[kind ":" pid]=1
    }
    END {
      if (!call) {
        for (k in seen) {
          if (k ~ /^OUT:/) {
            p = substr(k, 5)
            if (("IN:" p) in seen) { call=1; break }
          }
        }
      }
      exit call ? 0 : 1
    }
  '
}

bt_capture_active() {
  local src_id
  src_id=$(pactl list short sources 2>/dev/null | awk -v s="$MIC_SOURCE" '$2==s{print $1; exit}')
  [[ -n "$src_id" ]] || return 1
  pactl list source-outputs 2>/dev/null | awk -v sid="$src_id" '
    /^Source Output #[0-9]+/ { src=""; app=""; mon="" }
    /^\tSource: / { src=$2 }
    /^\t\tapplication\.name = / { v=$0; sub(/.*= "/,"",v); sub(/"$/,"",v); app=tolower(v) }
    /^\t\tstream\.monitor = / { mon=tolower($0) }
    { if (src==sid && mon !~ /"true"/ && app != "" && app != "qcy-call-keepalive") found=1 }
    END { exit(found?0:1) }
  '
}

KEEPER_PID=""
keeper_start() {
  [[ -n "$KEEPER_PID" ]] && kill -0 "$KEEPER_PID" 2>/dev/null && return 0
  pactl list short sources 2>/dev/null | awk -v s="$MIC_SOURCE" '$2==s{found=1} END{exit found?0:1}' || return 0
  parec --device="$MIC_SOURCE" --rate=16000 --channels=1 --format=s16le \
        --client-name=qcy-call-keepalive --stream-name=qcy-call-keepalive \
        >/dev/null 2>&1 &
  KEEPER_PID=$!
}

keeper_stop() {
  if [[ -n "$KEEPER_PID" ]] && kill -0 "$KEEPER_PID" 2>/dev/null; then
    kill "$KEEPER_PID" 2>/dev/null
    wait "$KEEPER_PID" 2>/dev/null
  fi
  KEEPER_PID=""
}

prev_profile=""
prev_call=""
prev_bt_cap=0
headset_ticks=0
cap_seen=0

sync_once() {
  local prof sink cur target active_now in_call now last bt_cap
  prof=$(get_profile)
  [[ -z "$prof" ]] && { prev_profile=""; prev_call=""; keeper_stop; return 0; }

  active_now=0
  call_active_now && active_now=1
  now=$(date +%s)
  if [[ "$active_now" == 1 ]]; then
    printf '%s\n' "$now" > "$CALL_SEEN"
  fi
  last=$(cat "$CALL_SEEN" 2>/dev/null || true)
  in_call=0
  if [[ "$active_now" == 1 ]]; then
    in_call=1
  elif [[ -n "$last" && "$last" =~ ^[0-9]+$ ]] && (( now - last <= CALL_GRACE )); then
    in_call=1
  fi

  case "$prof" in
    headset-head-unit*)
      bt_cap=0
      bt_capture_active && bt_cap=1
      if [[ "$bt_cap" == 1 ]]; then headset_ticks=0; cap_seen=1; else headset_ticks=$((headset_ticks+1)); fi
      if [[ "$in_call" == 1 ]]; then
        keeper_start
      else
        keeper_stop
        if [[ "$bt_cap" == 0 && "$headset_ticks" -ge 3 ]] && { [[ "$cap_seen" == 1 || "$prev_call" == 1 ]] || (( headset_ticks >= 90 )); }; then
          cap_seen=0
          if pactl set-card-profile "$CARD" a2dp-sink 2>/dev/null; then
            log "HFP -> A2DP restaurado (captura BT encerrada)"
          fi
        fi
      fi
      prev_bt_cap="$bt_cap"
      ;;
    *)
      keeper_stop
      headset_ticks=0
      prev_bt_cap=0
      cap_seen=0
      ;;
  esac

  sink=$(get_sink)
  [[ -z "$sink" ]] && { prev_profile=""; prev_call=""; return 0; }

  cur=$(get_vol_pct "$sink")
  [[ -z "$cur" ]] && return 0

  case "$prof" in
    a2dp-sink)
      target=$(cat "$STATE_FILE" 2>/dev/null || true)
      if [[ "$cur" != "$target" ]]; then
        save_state "$cur"
        log "A2DP ${cur}% salvo"
      fi
      prev_profile="$prof"
      prev_call="$in_call"
      ;;
    headset-head-unit*)
      if [[ "$in_call" == 1 ]]; then target=100; else target=$(cat "$STATE_FILE" 2>/dev/null || true); fi
      if [[ "$prev_profile" != "$prof" || "$prev_call" != "$in_call" ]]; then
        if [[ -n "$target" && "$cur" != "$target" ]]; then
          pactl set-sink-volume "$sink" "${target}%" 2>/dev/null && log "HFP ${cur}% -> ${target}% (call=${in_call})"
        fi
      fi
      prev_profile="$prof"
      prev_call="$in_call"
      ;;
    *)
      prev_profile="$prof"
      prev_call="$in_call"
      ;;
  esac
}

# limpa keeper órfão de execução anterior
pkill -f -- '--client-name=qcy-call-keepalive' 2>/dev/null || true

FIFO="$STATE_DIR/events.fifo"
rm -f "$FIFO"; mkfifo "$FIFO"
exec 3<>"$FIFO"
pactl subscribe >&3 2>/dev/null &
SUB_PID=$!
cleanup() {
  kill "$SUB_PID" 2>/dev/null
  keeper_stop
  rm -f "$FIFO"
}
trap cleanup EXIT INT TERM

sync_once
while :; do
  if IFS= read -r -t 2 ev <&3; then
    case "$ev" in
      *" on card "*|*" on sink "*|*" on sink-input "*|*" on source-output "*) sync_once ;;
    esac
  else
    sync_once
  fi
done
