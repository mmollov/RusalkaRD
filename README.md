# RusalkaRD

Клиент за отдалечена помощ на Русалка Тех, базиран на [RustDesk](https://github.com/rustdesk/rustdesk).
Това не е официален продукт на RustDesk.

A remote support client based on RustDesk. Not an official RustDesk product.

## Какво е променено / Changes to RustDesk

- само входящи връзки, винаги с приемане от човека пред компютъра / incoming connections only, always accepted by the user
- без инсталация, без парола за постоянен достъп / no installation, no permanent password
- вграден сървър `rd.rusalkatech.eu` / built-in server
- за Android: Windows настройките важат и когато услугата тръгне при рестарт; без `rustdesk://` връзки; собствен подпис / Android: the same restrictions, also when started at boot; no `rustdesk://` links; own signature
- `RusalkaRD-view-*.apk`: само гледане, без услугата за достъпност, която Play Protect блокира при сваляне / view only, without the accessibility service that Play Protect blocks
- име, икона и лого / name, icon and logo
- без драйверите за виртуален екран, принтер и скриване на екрана / virtual display, printer and privacy screen drivers left out

Всички промени са в [`apply.py`](apply.py) и `assets/`. Прилагат се върху официалния код на RustDesk
от [`build.yml`](.github/workflows/build.yml). Пълният променен код е към всяка версия в Releases
(`RusalkaRD-source.tar.gz`).

## Нова версия

1. Смени `RUSTDESK_REF` в `build.yml` и сравни версиите на инструментите с `flutter-build.yml` и `bridge.yml` на RustDesk за същия таг.
2. Actions → Build RusalkaRD → Run workflow (`platform`: all, windows или android).

Ако RustDesk е преместил променян код, `apply.py` спира компилацията с името на файла.

## Лиценз / License

[AGPL-3.0](LICENSE), както RustDesk. Copyright © Purslane Tech Pte. Ltd. и сътрудниците на RustDesk; промените © Русалка Тех.
Името и логото на Русалка Тех не са част от лиценза.
