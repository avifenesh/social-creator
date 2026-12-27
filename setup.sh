#!/bin/sh
set -eu
src=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if command -v uv >/dev/null 2>&1; then
    uvbin=$(command -v uv)
else
    case "$(uname -s):$(uname -m)" in
        Darwin:arm64) url='https://files.pythonhosted.org/packages/f4/14/77230cc4f6a73a31578cb8070a5f67f58a76946ead643ae8a4155620d6da/uv-0.13.6-py3-none-macosx_11_0_arm64.whl'; hash='51361029b7cf91185d0092c4b356d110b4ad629e9cb11593f1e006ac72a72ca9' ;;
        Darwin:x86_64) url='https://files.pythonhosted.org/packages/33/55/ff10d3f756c39a239e492e57262bd22fcda412a9f85a268175447cf33b09/uv-0.13.6-py3-none-macosx_10_12_x86_64.whl'; hash='95f042b95e67ef8c3d3569bb6e9d895e592002c5e871cf3f1afe407c9d77a294' ;;
        Linux:x86_64) url='https://files.pythonhosted.org/packages/5c/43/0688ff5142934238f2812e348f4a24e09b57d48bfb38dd8f850325a0d9de/uv-0.13.6-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl'; hash='22759b8895e1103578de6fb4cd27e94b4399d021023378d29f01333717751fba' ;;
        Linux:aarch64|Linux:arm64) url='https://files.pythonhosted.org/packages/05/3b/f78583af6504f1270da95fd0d0935e381f58330c007260f450e81a1e5e1b/uv-0.13.6-py3-none-manylinux_2_17_aarch64.manylinux2014_aarch64.musllinux_1_1_aarch64.whl'; hash='7ec5486476d67a4214c460b5492393ee2300d84e1de17b293100a019b413568b' ;;
        *) echo 'Unsupported CPU or operating system' >&2; exit 1 ;;
    esac
    folder=$(mktemp -d)
    trap 'rm -f "$folder/uv.zip" "$folder/uv"; rmdir "$folder"' EXIT
    curl --fail --max-time 200 --retry 2 --location --silent --show-error --proto '=https' --proto-redir '=https' "$url" -o "$folder/uv.zip"
    if command -v sha256sum >/dev/null 2>&1; then check=sha256sum; else check="shasum -a 256"; fi
    actual=$($check "$folder/uv.zip" | awk '{print $1}')
    [ "$hash" = "$actual" ] || { echo 'Bootstrap hash mismatch' >&2; exit 1; }
    unzip -p "$folder/uv.zip" '*/scripts/uv' > "$folder/uv"
    chmod 700 "$folder/uv"
    uvbin="$folder/uv"
fi
unset UV_PYTHON_PREFERENCE
export PYTHONUTF8=1
"$uvbin" run --no-config --no-project --managed-python --python 3.12 "$src/install.py" --uv "$uvbin" "$@"
