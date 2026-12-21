#!/usr/bin/env bash
set -e

echo "============================================"
echo "  Infinite Language v2.0.0 - Installer"
echo "============================================"

ROOT="$(cd "$(dirname "$0")" && pwd)"
python3 -m pip install --no-build-isolation -e "$ROOT" || {
  echo "[INFO] Creating ~/.local/bin/infinite wrapper..."
  mkdir -p "$HOME/.local/bin"
  cat > "$HOME/.local/bin/infinite" <<EOF
#!/usr/bin/env bash
exec python3 "$ROOT/inf.py" "\$@"
EOF
  chmod +x "$HOME/.local/bin/infinite"
  ln -sf "$HOME/.local/bin/infinite" "$HOME/.local/bin/inf"
}

echo ""
echo "SUCCESS! Run anywhere:"
echo "  infinite --version"
echo "  infinite --playground"
