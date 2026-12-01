#!/bin/bash
# 静坐 · 冥想引导 —— 不依赖 Gradle 的极简安卓构建（aapt2 + javac + d8 + zipalign + apksigner）
# 音频素材的获取见 README.md「从源码构建」一节；出于许可原因，本仓库不含音频文件。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
SDK="${ANDROID_HOME:-$HOME/Library/Android/sdk}"

if [ ! -x "${JAVA_HOME:-/nonexistent}/bin/javac" ]; then
  for c in "$HOME/Library/Java/jdk-17.0.21+9/Contents/Home" \
           "/tmp/androidsetup/jdk-17.0.21+9/Contents/Home"; do
    [ -x "$c/bin/javac" ] && { JAVA_HOME="$c"; break; }
  done
fi
if [ ! -x "${JAVA_HOME:-/nonexistent}/bin/javac" ]; then
  JAVA_HOME="$(/usr/libexec/java_home -v 17 2>/dev/null || true)"
fi
[ -x "${JAVA_HOME:-/nonexistent}/bin/javac" ] || {
  echo "找不到 JDK 17：请设置 JAVA_HOME"; exit 1; }

BT="$SDK/build-tools/34.0.0"
PLATFORM="$SDK/platforms/android-34/android.jar"
BUILD="$ROOT/build"
OUT="$ROOT/out"
APP="$ROOT/app"
ASSETS="$APP/assets"
KS="${KS_PATH:-$ROOT/keystore.jks}"
KS_PASS="${KS_PASSWORD:-}"
KS_ALIAS="${KS_ALIAS:-jingzuo}"
APK_NAME="${APK_NAME:-静坐-冥想引导.apk}"

for f in "$BT/aapt2" "$BT/d8" "$BT/zipalign" "$BT/apksigner" "$PLATFORM"; do
  [ -e "$f" ] || { echo "缺少: $f （请设置 ANDROID_HOME 指向 Android SDK）"; exit 1; }
done

[ -f "$ASSETS/index.html" ] || { echo "缺少 assets/index.html"; exit 1; }
[ -f "$ASSETS/cues.js" ] || { echo "缺少 assets/cues.js"; exit 1; }
[ -f "$ASSETS/audio/bell.mp3" ] || {
  echo "缺少音频素材：请先按 README.md 准备 app/assets/audio/ 下的音频文件"; exit 1; }

if [ -z "$KS_PASSWORD" ] && [ ! -f "$KS" ]; then
  echo "首次构建需要设置签名密码：KS_PASSWORD='你的密码' ./build.sh"
  echo "（密码只在本机内存中使用，不会写入仓库。请妥善保存 keystore.jks，丢失后无法为同名应用升级。）"
  exit 1
fi

export PATH="$JAVA_HOME/bin:$PATH"
rm -rf "$BUILD" "$OUT"
mkdir -p "$BUILD/gen" "$BUILD/obj" "$BUILD/dex" "$OUT"

echo "    内置页面与音频: $(find "$ASSETS" -type f | wc -l | tr -d ' ') 个文件，$(du -sh "$ASSETS" | cut -f1)"

echo "[1/6] 编译资源"
"$BT/aapt2" compile --dir "$APP/res" -o "$BUILD/res.zip"

echo "[2/6] 链接资源与清单"
"$BT/aapt2" link \
  -o "$BUILD/base.apk" \
  -I "$PLATFORM" \
  --manifest "$APP/AndroidManifest.xml" \
  -R "$BUILD/res.zip" \
  -A "$ASSETS" \
  --java "$BUILD/gen" \
  --auto-add-overlay

echo "[3/6] 编译 Java"
find "$APP/src" "$BUILD/gen" -name "*.java" > "$BUILD/sources.txt"
javac -encoding UTF-8 -nowarn -source 8 -target 8 \
  -bootclasspath "$PLATFORM" \
  -d "$BUILD/obj" \
  @"$BUILD/sources.txt"

echo "[4/6] 转 dex"
find "$BUILD/obj" -name "*.class" > "$BUILD/classes.txt"
"$BT/d8" --lib "$PLATFORM" --min-api 26 --output "$BUILD/dex" @"$BUILD/classes.txt"

echo "[5/6] 打包并对齐"
(cd "$BUILD/dex" && zip -q -u "$BUILD/base.apk" classes.dex)
"$BT/zipalign" -f 4 "$BUILD/base.apk" "$BUILD/aligned.apk"

echo "[6/6] 签名"
if [ ! -f "$KS" ]; then
  keytool -genkeypair -v \
    -keystore "$KS" -alias "$KS_ALIAS" \
    -keyalg RSA -keysize 2048 -validity 10000 \
    -storepass "$KS_PASSWORD" -keypass "$KS_PASSWORD" \
    -dname "CN=JingZuo, OU=Personal, O=Home, L=Shanghai, ST=Shanghai, C=CN" > /dev/null 2>&1
fi
"$BT/apksigner" sign \
  --ks "$KS" --ks-key-alias "$KS_ALIAS" \
  --ks-pass "pass:$KS_PASSWORD" --key-pass "pass:$KS_PASSWORD" \
  --out "$OUT/$APK_NAME" "$BUILD/aligned.apk"

"$BT/apksigner" verify --print-certs "$OUT/$APK_NAME" | head -4
echo ""
echo "构建完成: $OUT/$APK_NAME ($(du -h "$OUT/$APK_NAME" | cut -f1))"
