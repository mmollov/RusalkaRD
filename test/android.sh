#!/usr/bin/env bash
# Usage: android.sh <apk>. Screenshots, UI trees, traffic and logs go to result/.
set -u
APK=$1; PKG=eu.rusalkatech.rd; OUT=result; N=0
mkdir -p $OUT

dump() { adb shell "rm -f /sdcard/ui.xml; uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; cat /sdcard/ui.xml" > "$OUT/ui.xml"; }
shot() {
  N=$((N + 1)); local name; name=$(printf '%02d-%s' $N "$1")
  adb exec-out screencap -p > "$OUT/$name.png"; dump; cp "$OUT/ui.xml" "$OUT/$name.xml"
}
# Prints the centre of the first element in the last dump that matches the regular expression.
find_ui() {
  python3 - "$1" "$OUT/ui.xml" <<'PY'
import re, sys, xml.etree.ElementTree as E
try: root = E.parse(sys.argv[2]).getroot()
except Exception: sys.exit()
for n in root.iter("node"):
    if re.search(sys.argv[1], n.get("text", "") + "\n" + n.get("content-desc", ""), re.M | re.I):
        a, b, c, d = map(int, re.findall(r"\d+", n.get("bounds")))
        print((a + c) // 2, (b + d) // 2); break
PY
}
tap() { local at; at=$(find_ui "$1"); [ -n "$at" ] || return 1; echo "tap $1 at $at"; adb shell input tap $at; sleep 2; }
# Answers every dialog on the way until nothing is left to answer.
dialogs() {
  for i in $(seq 1 12); do
    dump
    # The battery question belongs to the system settings too, but has an Allow button.
    if [ -z "$(find_ui '^Allow$')" ] && adb shell dumpsys activity activities | grep -m1 -E 'topResumedActivity|mResumedActivity' | grep -q com.android.settings; then
      shot "$1-system-settings"; adb shell appops set $PKG SYSTEM_ALERT_WINDOW allow; adb shell input keyevent BACK; sleep 2; continue
    fi
    [ -n "$(find_ui 'Избор на папка')" ] && { echo "LOG FOLDER QUESTION"; adb shell input keyevent BACK; sleep 2; continue; }
    if [ -n "$(find_ui 'single app')" ]; then
      shot "$1-capture"; tap 'single app'; dump; tap 'entire screen'; dump; shot "$1-capture-entire"; tap '^(Start now|Start)$'; continue
    fi
    if [ -n "$(find_ui 'Съгласен съм|^I agree|^Добре$|^Allow$|^OK$|^Start now$|^Start$|^ОК$')" ]; then
      shot "$1-dialog"
      tap 'Съгласен съм|^I agree' || tap '^Allow$' || tap '^(OK|ОК|Добре)$' || tap '^(Start now|Start)$'; continue
    fi
    break
  done
}
private() { adb shell "cat /data/data/$PKG/$1" 2>/dev/null; }
state() {
  echo "== $1: pid $(adb shell pidof $PKG)"
  adb shell dumpsys activity services $PKG | grep -E 'ServiceRecord\{|isForeground' | head -8
  adb shell "find /data/data/$PKG /data/media/0/Android/data/$PKG -name '*.toml' -o -name '*.log'" | tee $OUT/files.txt
  for f in $(grep '\.log$' $OUT/files.txt); do adb shell cat "$f"; done > "$OUT/$1-app.log"
  for f in $(grep '\.toml$' $OUT/files.txt); do echo "-- $f"; adb shell cat "$f" | grep -vE 'key|password|salt'; done > "$OUT/$1-config.txt"
}

adb root >/dev/null; sleep 3; adb wait-for-device
sudo tcpdump -n -l -i any 'udp port 53 or port 21115 or port 21116 or port 21117 or port 21114' > $OUT/net.txt 2>/dev/null &
adb install "$APK" || exit 1
adb shell cmd locale set-app-locales $PKG --locales bg-BG
adb shell am start -W -n $PKG/com.carriez.flutter_hbb.MainActivity
sleep 6; shot start
dump; tap 'Стартирай услуга|^Start service'
dialogs first
sleep 6; shot running; state running
dump; tap 'Настройки|^Settings'; sleep 1; shot settings
adb shell input swipe 500 1800 500 700 600; sleep 1; dump
tap 'Стартирайте при зареждане|^Start on boot'; dialogs boot; shot settings-boot
adb shell dumpsys deviceidle whitelist +$PKG >/dev/null
adb logcat -d > $OUT/logcat-1.txt
adb shell cat /data/data/$PKG/shared_prefs/KEY_SHARED_PREFERENCES.xml | tee $OUT/prefs.txt

echo "== reboot $(date +%T)" | tee -a $OUT/net.txt
adb shell svc power reboot; sleep 8; adb wait-for-device
until [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ]; do sleep 2; done
adb root >/dev/null; sleep 3; adb wait-for-device
sleep 25; shot after-reboot; dialogs reboot; sleep 5; shot after-reboot-allowed; state rebooted
adb logcat -d > $OUT/logcat-2.txt

echo "== crashes"; grep -hE 'FATAL EXCEPTION|E/flutter|E flutter' $OUT/logcat-*.txt | head
echo "== names asked"; grep -oE '(A|AAAA)\? [^ ]*(rusalka|rustdesk)[^ ]*' $OUT/net.txt | sort | uniq -c
echo "== server traffic"; sed -n '/== reboot/,$p' $OUT/net.txt | grep -E '\.2111[4-7]' | awk '{print $3,$4,$5,$6,$7}' | grep -oE '> [0-9.]+' | sort | uniq -c
sudo pkill tcpdump
exit 0
