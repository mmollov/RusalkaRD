"""Turns a RustDesk source tree into RusalkaRD.

Usage: python apply.py <rustdesk source folder>

Every edit must match exactly once. When a new RustDesk version moves the code,
the build stops here instead of shipping a client without a restriction.
"""
import shutil
import sys
from pathlib import Path

APP_NAME = "RusalkaRD"
SERVER = "rd.rusalkatech.eu"
SOURCE_URL = "https://github.com/mmollov/RusalkaRD"

here = Path(__file__).resolve().parent
src = Path(sys.argv[1]).resolve()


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
)
edit(
    "src/lang/en.rs",
    (
        '("desk_tip", "Your desktop can be accessed with this ID and password.")',
        '("desk_tip", "Tell us this ID and press Accept when we connect. Accept only if you called us.")',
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
