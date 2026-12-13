#!/bin/sh
# Mirror the local working tree to g0 (no GitHub, no commit needed) and
# build, test or benchmark it there. Run from anywhere inside the repo.
#
#   bench/g0.sh sync                 copy working tree to g0 once
#   bench/g0.sh watch                copy again whenever a file changes (Ctrl-C to stop)
#   bench/g0.sh test                 sync, build, run the 27 app tests
#   bench/g0.sh baseline [REF]       build REF (default: main) separately on g0 and benchmark it
#   bench/g0.sh bench LABEL [ARGS]   sync, build, benchmark the working tree, fetch results
#   bench/g0.sh ssh                  open a shell on g0 in the mirrored tree
#
# Settings (environment variables):
#   G0_HOST   ssh host or alias          (default: g0, see ~/.ssh/config)
#   G0_DIR    mirror of the working tree (default: qqwing-dev, relative to g0 home)
#   G0_BASE   baseline build directory   (default: qqwing-base)

set -e

HOST=${G0_HOST:-g0}
DIR=${G0_DIR:-qqwing-dev}
BASE=${G0_BASE:-qqwing-base}
REPO=$(git rev-parse --show-toplevel)
cd "$REPO"

# .git is copied too, so benchmark results on g0 record the real commit and
# whether there were uncommitted changes. Build output and results stay on g0.
sync_tree() {
	rsync -az --delete \
		--exclude /target/ \
		--exclude /bench/results/ \
		--exclude __pycache__/ \
		--exclude .DS_Store \
		"$@" ./ "$HOST:$DIR/"
}

remote() {
	ssh "$HOST" "cd $DIR && $1"
}

fetch_results() {
	mkdir -p bench/results
	rsync -az "$HOST:$DIR/bench/results/" bench/results/
	echo "results copied to bench/results/"
}

cmd=${1:-}
[ $# -gt 0 ] && shift

case $cmd in
	sync)
		sync_tree
		echo "synced to $HOST:$DIR"
		;;
	watch)
		echo "watching for changes, syncing to $HOST:$DIR (Ctrl-C to stop)"
		while true; do
			changes=$(sync_tree --itemize-changes | grep -v '/$' || true)
			if [ -n "$changes" ]; then
				echo "$(date +%H:%M:%S) synced:"
				echo "$changes" | sed 's/^[^ ]* /  /'
			fi
			sleep 2
		done
		;;
	test)
		sync_tree
		remote "make cppcompile && make cpptest"
		;;
	baseline)
		ref=${1:-main}
		commit=$(git rev-parse --short "$ref")
		echo "building baseline $ref ($commit) in $HOST:$BASE"
		git archive --format=tar "$commit" | ssh "$HOST" \
			"rm -rf $BASE && mkdir -p $BASE && tar -x -C $BASE && cd $BASE && make cppcompile && make cpptest"
		sync_tree
		[ $# -gt 0 ] && shift
		remote "python3 bench/bench.py --label baseline-$commit --commit $commit --binary ../$BASE/target/qqwing $*"
		fetch_results
		;;
	bench)
		[ $# -ge 1 ] || { echo "usage: bench/g0.sh bench LABEL [bench.py options]"; exit 1; }
		label=$1; shift
		sync_tree
		remote "make cppcompile && python3 bench/bench.py --label $label $*"
		fetch_results
		;;
	ssh)
		ssh -t "$HOST" "cd $DIR && exec \$SHELL -l"
		;;
	*)
		sed -n '2,17p' "$0" | sed 's/^# \{0,1\}//'
		exit 1
		;;
esac
