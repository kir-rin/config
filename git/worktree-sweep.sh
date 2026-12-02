#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'TXT'
오래 안 쓴 T3 worktree 를 정리한다. 기본은 미리 보기, --yes 일 때만 지운다.
지우는 것: DAYS 일 동안 커밋·HEAD 이동·파일 수정이 없고, 커밋 안 한 변경이 없고,
           기본 브랜치가 아니고, 안에서 도는 프로세스가 없는 worktree. 브랜치·커밋은 남는다.
남기는 것: 커밋 안 한 변경이 있는 worktree(목록만).
쓰임: worktree-sweep.sh [--days N] [--yes] [--root DIR]
TXT
}

DAYS=2
YES=0
ROOT="$HOME/.t3/worktrees"
while [ $# -gt 0 ]; do
  case "$1" in
    --days) DAYS="$2"; shift 2 ;;
    --yes) YES=1; shift ;;
    --root) ROOT="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "모르는 옵션: $1" >&2; exit 1 ;;
  esac
done

[ -d "$ROOT" ] || { echo "없는 폴더: $ROOT" >&2; exit 1; }
CUTOFF=$(date -v-"$((DAYS - 1))"d +%F)
BUSY=$(lsof -nP -d cwd -Fn 2>/dev/null | sed -n 's/^n//p' | sort -u)

removed=0; kept_dirty=0; kept_recent=0; kept_busy=0; loose=0

latest() { printf '%s\n' "$@" | grep -v '^$' | sort | tail -1; }

for repo_dir in "$ROOT"/*/; do
  repo_dir="${repo_dir%/}"
  main_repo=""
  for wt in "$repo_dir"/*; do
    [ -e "$wt" ] || continue
    name=$(basename "$wt")

    if [ ! -e "$wt/.git" ]; then
      if [ -z "$(find "$wt" -maxdepth 0 -newermt "$CUTOFF" 2>/dev/null)" ]; then
        loose=$((loose + 1))
        echo "기타   $name ($(stat -f %Sm -t %F "$wt"))"
        if [ "$YES" = 1 ] && [ -n "$name" ] && [ "$wt" != "/" ]; then rm -rf -- "$wt"; fi
      fi
      continue
    fi

    gd=$(git -C "$wt" rev-parse --absolute-git-dir 2>/dev/null) || continue
    [ -n "$main_repo" ] || main_repo=$(git -C "$wt" rev-parse --path-format=absolute --git-common-dir)
    branch=$(git -C "$wt" branch --show-current)
    default=$(git -C "$wt" symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null | sed 's#^origin/##' || true)

    commit=$(git -C "$wt" log -1 --format=%cs 2>/dev/null || true)
    head_m=$(stat -f %Sm -t %F "$gd/HEAD" 2>/dev/null || true)
    log_m=$(stat -f %Sm -t %F "$gd/logs/HEAD" 2>/dev/null || true)
    last=$(latest "$commit" "$head_m" "$log_m")
    recent_file=$(find "$wt" -maxdepth 3 -type f -newermt "$CUTOFF" -not -path '*/node_modules/*' -not -path '*/.git/*' -print -quit 2>/dev/null || true)

    if [[ "$last" > "$CUTOFF" || "$last" == "$CUTOFF" || -n "$recent_file" ]]; then
      kept_recent=$((kept_recent + 1)); continue
    fi
    if [ "$branch" = "$default" ] || [ "$branch" = main ] || [ "$branch" = master ]; then
      echo "남김   $name — 기본 브랜치($branch)"; continue
    fi
    if printf '%s\n' "$BUSY" | grep -qF -- "$wt"; then
      kept_busy=$((kept_busy + 1)); echo "남김   $name — 안에서 도는 프로세스 있음"; continue
    fi
    dirty=$(git -C "$wt" status --porcelain --untracked-files=no | wc -l | tr -d ' ')
    if [ "$dirty" != 0 ]; then
      kept_dirty=$((kept_dirty + 1)); echo "남김   $name — 커밋 안 한 변경 ${dirty}개 ($last, $branch)"; continue
    fi

    removed=$((removed + 1))
    echo "지움   $name ($last, $branch)"
    if [ "$YES" = 1 ]; then git -C "$main_repo" worktree remove --force "$wt"; fi
  done
  if [ "$YES" = 1 ] && [ -n "$main_repo" ]; then git -C "$main_repo" worktree prune; fi
done

verb=$([ "$YES" = 1 ] && echo "지웠어요" || echo "지울 대상(미리 보기, --yes 로 실행)")
echo "---"
echo "worktree ${removed}개·기타 ${loose}개 $verb · 변경 있어 남김 ${kept_dirty} · 사용 중 ${kept_busy} · 최근 ${kept_recent}"
