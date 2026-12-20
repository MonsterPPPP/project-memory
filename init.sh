#!/bin/sh
# 用法：sh init.sh [目标仓库路径]
exec python3 "$(dirname "$0")/scripts/init.py" "$@"



