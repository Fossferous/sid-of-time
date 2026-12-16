"""
Inject packed_payload.b64 into both Generative UI HTML artifacts from the clean
templates in build/, and mirror the standalone 82-track workstation HTML into
the oot-c64-sid project folder.
"""

import os
import shutil

ROOT = r"C:\Users\zeuso\.gemini\antigravity\scratch\oot-c64-sid"
ART_DIR = r"C:\Users\zeuso\.gemini\antigravity\brain\34a6c936-472c-4da2-9e79-4e06694e4fca"

with open(os.path.join(ROOT, "build", "packed_payload.b64"), "r", encoding="ascii") as f:
    b64 = f.read().strip()

pairs = [
    (os.path.join(ART_DIR, "oot_c64_sid_studio.html"), os.path.join(ROOT, "build", "template_studio.html")),
    (os.path.join(ART_DIR, "oot_sid_jukebox_inline.html"), os.path.join(ROOT, "build", "template_inline.html")),
]

for art_path, tpl_path in pairs:
    with open(tpl_path, "r", encoding="utf-8") as tf:
        html = tf.read()
    assert "__SID_BUNDLE_GZIP_B64__" in html, f"Placeholder missing in {tpl_path}"
    patched = html.replace("__SID_BUNDLE_GZIP_B64__", b64)
    assert "__SID_BUNDLE_GZIP_B64__" not in patched
    with open(art_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(patched)
    print(f"Injected 82-track V2 payload into {os.path.basename(art_path)} ({len(patched)/1024:.1f} KB)")

