#!/usr/bin/env bash
# Monta o Prumo.app para Mac (Apple Silicon e Intel) a partir do Electron oficial.
# Funciona no Linux ou no Mac. Precisa de: curl, unzip, zip, python3 e rcodesign
# (https://github.com/indygreg/apple-platform-rs, para assinar o app).
# Uso: bash construir.sh            -> gera saida/Prumo-mac-apple-silicon.zip e saida/Prumo-mac-intel.zip
set -euo pipefail
cd "$(dirname "$0")"

ELECTRON=45.8.2
VERSAO=$(python3 -c "import json; print(json.load(open('package.json'))['version'])")
RCODESIGN=${RCODESIGN:-rcodesign}
TRABALHO=$(mktemp -d)
trap 'rm -rf "$TRABALHO"' EXIT
mkdir -p saida cache

curl -fsSL -o cache/SHASUMS256.txt "https://github.com/electron/electron/releases/download/v$ELECTRON/SHASUMS256.txt"

montar() {
  local arq=$1 nome=$2
  local zipe="cache/electron-v$ELECTRON-darwin-$arq.zip"
  [ -f "$zipe" ] || curl -fsSL -o "$zipe" "https://github.com/electron/electron/releases/download/v$ELECTRON/electron-v$ELECTRON-darwin-$arq.zip"
  (cd cache && grep " \*electron-v$ELECTRON-darwin-$arq.zip\$" SHASUMS256.txt | sed 's/ \*/  /' | sha256sum -c --quiet)

  local pasta="$TRABALHO/$arq"
  mkdir -p "$pasta"
  unzip -q "$zipe" -d "$pasta"
  mv "$pasta/Electron.app" "$pasta/Prumo.app"
  local rec="$pasta/Prumo.app/Contents/Resources"
  rm -f "$rec/default_app.asar"
  mkdir -p "$rec/app"
  cp -R package.json main.js preload.js paginas "$rec/app/"
  cp recursos/icone.icns "$rec/electron.icns"

  python3 - "$pasta/Prumo.app/Contents/Info.plist" "$VERSAO" <<'PY'
import plistlib, sys
caminho, versao = sys.argv[1], sys.argv[2]
with open(caminho, 'rb') as f:
    p = plistlib.load(f)
p.update({
    'CFBundleName': 'Prumo',
    'CFBundleDisplayName': 'Prumo',
    'CFBundleIdentifier': 'com.prumo.mac',
    'CFBundleShortVersionString': versao,
    'CFBundleVersion': versao,
    'CFBundleDevelopmentRegion': 'pt-BR',
    'LSApplicationCategoryType': 'public.app-category.productivity',
    'NSMicrophoneUsageDescription': 'O Prumo usa o microfone para gravar o seu despejo da cabeça e montar o plano do dia.',
    'NSHumanReadableCopyright': 'Prumo',
})
with open(caminho, 'wb') as f:
    plistlib.dump(p, f)
print('  macOS mínimo:', p.get('LSMinimumSystemVersion'))
PY

  # Assinatura "ad hoc": sem ela o macOS em Mac com chip Apple nem abre o app.
  "$RCODESIGN" sign "$pasta/Prumo.app" >/dev/null 2>&1
  local total=0 assinados=0
  while IFS= read -r -d '' f; do
    if head -c 4 "$f" | od -An -tx1 | grep -Eq 'cf fa ed fe|ca fe ba be'; then
      total=$((total + 1))
      "$RCODESIGN" print-signature-info "$f" 2>/dev/null | grep -q ADHOC && assinados=$((assinados + 1))
    fi
  done < <(find "$pasta/Prumo.app" -type f -print0)
  [ "$total" -gt 0 ] && [ "$total" = "$assinados" ] || { echo "  ERRO: $assinados de $total binários assinados"; exit 1; }
  echo "  assinatura ok ($assinados binários)"

  cp "Como instalar.txt" "$pasta/"
  rm -f "saida/Prumo-mac-$nome.zip"
  (cd "$pasta" && zip -qry "$OLDPWD/saida/Prumo-mac-$nome.zip" Prumo.app "Como instalar.txt")
  echo "  saida/Prumo-mac-$nome.zip ($(du -h "saida/Prumo-mac-$nome.zip" | cut -f1))"
}

echo "Mac com chip Apple (M1, M2, M3, M4):"; montar arm64 apple-silicon
echo "Mac com Intel:"; montar x64 intel
