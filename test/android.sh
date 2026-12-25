#!/usr/bin/env bash
# Usage: android.sh <apk>. Screenshots, UI trees and the log go to result/.
set -u
APK=$1; PKG=eu.rusalkatech.rd; OUT=result; N=0
mkdir -p $OUT

shot() {
  N=$((N + 1)); local name; name=$(printf '%02d-%s' $N "$1")
  adb exec-out screencap -p > "$OUT/$name.png"
  adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1 && adb exec-out cat /sdcard/ui.xml > "$OUT/$name.xml"
}
# Taps the first element whose text or description matches the regular expression.
tap() {
  adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1
  local at; at=$(adb exec-out cat /sdcard/ui.xml | python3 -c '
import re, sys, xml.etree.ElementTree as E
for n in E.fromstring(sys.stdin.read()).iter("node"):
    if re.search(sys.argv[1], n.get("text", "") + "\n" + n.get("content-desc", "")):
        a, b, c, d = map(int, re.findall(r"\d+", n.get("bounds")))
        print((a + c) // 2, (b + d) // 2); break' "$1" 2>/dev/null)
  if [ -n "$at" ]; then echo "tap $1 at $at"; adb shell input tap $at; sleep 3; else echo "NOT FOUND: $1"; return 1; fi
}

adb shell cmd locale set-app-locales $PKG --locales bg-BG 2>/dev/null
adb install "$APK" || exit 1
adb shell cmd locale set-app-locales $PKG --locales bg-BG
adb logcat -c
adb shell am start -W -n $PKG/com.carriez.flutter_hbb.MainActivity
sleep 12; shot start
tap 'Стартирай услуга|Start service'; shot after-start
for i in 1 2 3 4 5 6 7 8; do
  tap 'Съгласен съм|I Agree' || tap '^(Allow|Разрешаване|Разреши)' || tap '^(OK|Добре|ОК)$' \
    || tap '^(Start now|Start recording|Start)$' || tap 'A single app' || true
  adb shell dumpsys activity activities | grep -m1 topResumedActivity
  if adb shell dumpsys activity activities | grep -m1 topResumedActivity | grep -q com.android.settings; then
    adb shell appops set $PKG SYSTEM_ALERT_WINDOW allow; adb shell input keyevent BACK; sleep 3
  fi
  shot "step-$i"
done
sleep 10; shot running
tap 'Настройки|Settings'; shot settings
adb shell input swipe 500 1800 500 500; sleep 2; shot settings-2
adb logcat -d > $OUT/logcat.txt
echo "pid: $(adb shell pidof $PKG)"
grep -E 'FATAL|AndroidRuntime|E/flutter' $OUT/logcat.txt | head -30
adb shell dumpsys activity services $PKG | grep -E 'ServiceRecord|isForeground|types=' 
adb shell run-as $PKG true 2>&1 | head -1
adb shell "cat /proc/net/tcp /proc/net/udp" > $OUT/net.txt
grep -iE 'rusalka|rendezvous|register_pk|rs-(ny|sg|cn)|rustdesk\.com' $OUT/logcat.txt | cut -c1-220 | tail -30
exit 0
