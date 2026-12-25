"""Turns a RustDesk source tree into RusalkaRD.

Usage: python apply.py <rustdesk source folder>
       python apply.py --view-only <folder the changes were already applied to>

--view-only makes the Android app without the accessibility service: the screen can be seen
but not controlled. Play Protect blocks downloaded apps that declare that service.

Every edit must match exactly once. When a new RustDesk version moves the code,
the build stops here instead of shipping a client without a restriction.
"""
import shutil
import sys
from pathlib import Path

APP_NAME = "RusalkaRD"
SERVER = "rd.rusalkatech.eu"
ANDROID_ID = "eu.rusalkatech.rd"
SOURCE_URL = "https://github.com/mmollov/RusalkaRD"

here = Path(__file__).resolve().parent
src = Path(sys.argv[-1]).resolve()


def edit(path, *pairs):
    file = src / path
    text = file.read_bytes().decode("utf-8")
    crlf = "\r\n" in text
    text = text.replace("\r\n", "\n")
    for old, new in pairs:
        count = text.count(old)
        if count != 1:
            sys.exit(f"{path}: expected 1 match, found {count}: {old[:80]!r}")
        text = text.replace(old, new)
    if crlf:
        text = text.replace("\n", "\r\n")
    file.write_bytes(text.encode("utf-8"))
    print("patched", path)


if "--view-only" in sys.argv:
    edit(
        "flutter/android/app/src/main/AndroidManifest.xml",
        (
            f"""        <service
            android:name=".InputService"
            android:enabled="true"
            android:exported="false"
            android:label="{APP_NAME} Input"
            android:permission="android.permission.BIND_ACCESSIBILITY_SERVICE">
            <intent-filter>
                <action android:name="android.accessibilityservice.AccessibilityService" />
            </intent-filter>

            <meta-data
                android:name="android.accessibilityservice"
                android:resource="@xml/accessibility_service_config" />
        </service>

""",
            "",
        ),
    )
    edit(
        "flutter/lib/mobile/pages/server_page.dart",
        (
            """          PermissionRow(
            translate("Input Control"),
            serverModel.inputOk,
            serverModel.toggleInput,
          ),
""",
            "",
        ),
    )
    sys.exit()

# Settings: every process (UI, server, connection manager) goes through load_custom_client().
edit(
    "src/common.rs",
    (
        "pub fn load_custom_client() {\n",
        f"""/// RusalkaRD: a support client that can only be connected to, and only after the
/// person at the computer accepts. It carries no server key on purpose.
fn apply_rusalka_settings() {{
    *config::APP_NAME.write().unwrap() = "{APP_NAME}".to_owned();

    let mut hard = config::HARD_SETTINGS.write().unwrap();
    for (k, v) in [
        ("conn-type", "incoming"),
        ("disable-installation", "Y"),
        ("disable-account", "Y"),
        ("disable-ab", "Y"),
    ] {{
        hard.insert(k.to_owned(), v.to_owned());
    }}
    drop(hard);

    let mut overwrite = config::OVERWRITE_SETTINGS.write().unwrap();
    for (k, v) in [
        (keys::OPTION_CUSTOM_RENDEZVOUS_SERVER, "{SERVER}"),
        (keys::OPTION_APPROVE_MODE, "click"),
        (keys::OPTION_VERIFICATION_METHOD, "use-temporary-password"),
        (keys::OPTION_DIRECT_SERVER, "N"),
        (keys::OPTION_ALLOW_REMOTE_CONFIG_MODIFICATION, "N"),
    ] {{
        overwrite.insert(k.to_owned(), v.to_owned());
    }}
    drop(overwrite);

    let mut builtin = config::BUILTIN_SETTINGS.write().unwrap();
    for k in [
        keys::OPTION_HIDE_SERVER_SETTINGS,
        keys::OPTION_HIDE_WEBSOCKET_SETTINGS,
        keys::OPTION_HIDE_REMOTE_PRINTER_SETTINGS,
        keys::OPTION_DISABLE_CHANGE_PERMANENT_PASSWORD,
        keys::OPTION_DISABLE_CHANGE_ID,
    ] {{
        builtin.insert(k.to_owned(), "Y".to_owned());
    }}
    #[cfg(target_os = "android")]
    for k in [keys::OPTION_HIDE_SECURITY_SETTINGS, keys::OPTION_HIDE_PROXY_SETTINGS] {{
        builtin.insert(k.to_owned(), "Y".to_owned());
    }}
}}

pub fn load_custom_client() {{
    apply_rusalka_settings();
}}

#[allow(dead_code)]
fn load_custom_client_from_file() {{
""",
    ),
)

# What the customer reads above the ID.
edit(
    "src/lang/bg.rs",
    (
        '("desk_tip", "Вашата работна среда не може да бъде достъпена с този потребителски код и парола.")',
        '("desk_tip", "Продиктувайте ни този номер и натиснете „Приеми“, когато се свържем. Приемайте само ако вие сте ни се обадили.")',
    ),
    (
        '("android_start_service_tip", "Докоснете [Start service] или позволете [Screen Capture], за да започне услугата по споделяне на екрана.")',
        '("android_start_service_tip", "Натиснете бутона и разрешете споделянето на екрана. Правете го само ако вие сте ни се обадили.")',
    ),
)
edit(
    "src/lang/en.rs",
    (
        '("desk_tip", "Your desktop can be accessed with this ID and password.")',
        '("desk_tip", "Tell us this ID and press Accept when we connect. Accept only if you called us.")',
    ),
    (
        '("android_start_service_tip", "Tap [Start service] or enable [Screen capture] permission to start the screen sharing service.")',
        '("android_start_service_tip", "Tap the button and allow screen sharing. Do it only if you called us.")',
    ),
)

# "Powered by RustDesk" stays, and leads to this repository (AGPL: source for the users).
edit(
    "flutter/lib/common.dart",
    ("launchUrl(Uri.parse('https://rustdesk.com'));", f"launchUrl(Uri.parse('{SOURCE_URL}'));"),
)

# File properties. The original copyright notice is kept.
edit(
    "flutter/windows/runner/Runner.rc",
    ('"FileDescription", "RustDesk Remote Desktop"', f'"FileDescription", "{APP_NAME} (based on RustDesk)"'),
    ('"ProductName", "RustDesk"', f'"ProductName", "{APP_NAME}"'),
    ('"OriginalFilename", "rustdesk.exe"', f'"OriginalFilename", "{APP_NAME}.exe"'),
)
edit(
    "libs/portable/Cargo.toml",
    ('ProductName = "RustDesk"', f'ProductName = "{APP_NAME}"'),
    ('OriginalFilename = "rustdesk.exe"', f'OriginalFilename = "{APP_NAME}.exe"'),
    ('FileDescription = "RustDesk Remote Desktop"', f'FileDescription = "{APP_NAME} (based on RustDesk)"'),
)

# Android: when the service starts at boot there is no Flutter side, so RustDesk applies no
# custom client settings and would use its public servers and a password. Always apply ours.
edit(
    "src/flutter_ffi.rs",
    (
        """        #[cfg(not(debug_assertions))]
        crate::platform::android_log::initialize();
        if let Ok(custom_client_config) = env.get_string(&custom_client_config) {
            if !custom_client_config.is_empty() {
                let custom_client_config: String = custom_client_config.into();
                crate::read_custom_client(&custom_client_config);
            }
        }
        std::thread::spawn(move || start_server(true));
""",
        """        let _ = custom_client_config;
        crate::load_custom_client();
        #[cfg(not(debug_assertions))]
        crate::platform::android_log::initialize();
        std::thread::spawn(move || start_server(true));
""",
    ),
)

ANDROID = "flutter/android/app/"
KOTLIN = ANDROID + "src/main/kotlin/com/carriez/flutter_hbb/"
edit(
    ANDROID + "build.gradle",
    ('applicationId "com.carriez.flutter_hbb"', f'applicationId "{ANDROID_ID}"'),
)
edit(
    ANDROID + "src/main/AndroidManifest.xml",
    ('android:label="RustDesk"', f'android:label="{APP_NAME}"'),
    ('android:label="RustDesk Input"', f'android:label="{APP_NAME} Input"'),
    # rustdesk:// links start outgoing connections; they stay with the official app.
    (
        """
            <!-- Intent for deep linking-->
            <intent-filter>
                <action android:name="android.intent.action.VIEW" />
                <category android:name="android.intent.category.DEFAULT" />
                <category android:name="android.intent.category.BROWSABLE" />
                <data android:scheme="rustdesk" />
            </intent-filter>
""",
        "",
    ),
)
edit(
    ANDROID + "src/main/res/values/strings.xml",
    ('<string name="app_name">RustDesk</string>', f'<string name="app_name">{APP_NAME}</string>'),
    ("when RustDesk screen sharing is established", f"when {APP_NAME} screen sharing is established"),
    ("Keeps the RustDesk remote desktop host", f"Keeps the {APP_NAME} remote desktop host"),
)
edit(KOTLIN + "BootReceiver.kt", ('"RustDesk is Open"', f'"{APP_NAME} is Open"'))
edit(
    KOTLIN + "MainService.kt",
    ('DEFAULT_NOTIFY_TITLE = "RustDesk"', f'DEFAULT_NOTIFY_TITLE = "{APP_NAME}"'),
    ('channelId = "RustDesk"', f'channelId = "{APP_NAME}"'),
    ('channelName = "RustDesk Service"', f'channelName = "{APP_NAME}"'),
    ('description = "RustDesk Service Channel"', f'description = "{APP_NAME}"'),
)

# The app opens on the ID, not on the empty chat. The chat button on a connection opens page 1.
edit(
    "flutter/lib/mobile/pages/home_page.dart",
    (
        """      _chatPageTabIndex = _pages.length;
      _pages.addAll([ChatPage(type: ChatPageType.mobileMain), ServerPage()]);
""",
        """      _pages.addAll([ServerPage(), ChatPage(type: ChatPageType.mobileMain)]);
      _chatPageTabIndex = _pages.length - 1;
""",
    ),
)
# No password, so no empty password field; what to do with the ID instead.
edit(
    "flutter/lib/mobile/pages/server_page.dart",
    (
        """            // Password
            Row(children: [
""",
        """            if (!showOneTime)
              Text(translate('desk_tip')).marginOnly(left: 39, bottom: 15),
            // Password
            if (showOneTime) Row(children: [
""",
    ),
    (
        """            Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
              Text(
                !showOneTime ? '-' : model.serverPasswd.value.text,
""",
        """            if (showOneTime)
              Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
              Text(
                !showOneTime ? '-' : model.serverPasswd.value.text,
""",
    ),
)
# Logs stay in the app's own folder; without this the first start asks to choose Android/media.
edit(
    "flutter/lib/models/server_model.dart",
    ("          await AndroidDocuments.requireLogFolder();\n", ""),
    ("import '../utils/android_documents.dart';\n", ""),
)
# The security settings are hidden, but start on boot and battery optimization stay reachable.
edit(
    "flutter/lib/mobile/pages/settings_page.dart",
    (
        """            !outgoingOnly &&
            !hideSecuritySettings)
          SettingsSection(
            title: Text(translate("Enhancements")),
""",
        """            !outgoingOnly)
          SettingsSection(
            title: Text(translate("Enhancements")),
""",
    ),
    (
        """          if (isAndroid && !bind.isOutgoingOnly())
            SettingsTile(
                title: Text(translate('Deploy')),
""",
        """          if (!bind.isCustomClient())
            SettingsTile(
                title: Text(translate('Deploy')),
""",
    ),
)

for name, target in [
    ("icon.ico", "res/icon.ico"),
    ("icon.ico", "res/tray-icon.ico"),
    ("icon.ico", "flutter/windows/runner/resources/app_icon.ico"),
    ("icon.png", "res/icon.png"),
    ("icon.png", "flutter/assets/icon.png"),
    ("icon.svg", "flutter/assets/icon.svg"),
    ("logo_light.png", "flutter/assets/logo_light.png"),
    ("logo_dark.png", "flutter/assets/logo_dark.png"),
]:
    shutil.copyfile(here / "assets" / name, src / target)
    print("copied", target)

shutil.copytree(here / "assets" / "android", src / ANDROID / "src/main/res", dirs_exist_ok=True)
print("copied Android icons")
