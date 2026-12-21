#!/bin/sh
# Generate autoexec.bat, upload a copy without comments to the device, check it, then reboot.
# Usage: ./deploy.sh <device IP>      DEPLOY_NO_RESTART=1 to skip the reboot.
set -eu
IP=${1:?usage: ./deploy.sh <device IP>}
DIR=$(cd "$(dirname "$0")" && pwd)
TMP=$(mktemp -d)
python3 "$DIR/gen_autoexec.py"
grep -v -E '^\s*//' "$DIR/autoexec.bat" | grep -v -E '^\s*$' > "$TMP/autoexec.bat"
echo "upload size: $(wc -c < "$TMP/autoexec.bat") bytes (practical limit ~10 KB)"
python3 "$DIR/tools/obk_upload.py" "$IP" "$TMP/autoexec.bat" autoexec.bat
[ "${DEPLOY_NO_RESTART:-0}" = 1 ] || { curl -s -m3 "http://$IP/cm?cmnd=restart" >/dev/null; echo "reboot requested"; }
rm -rf "$TMP"
