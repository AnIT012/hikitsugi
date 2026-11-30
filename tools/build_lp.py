"""docs/index.html を tools/lp_template.html から作る。

WEB.md・WEB.en.md・examples/ の引き継ぎ例・版番号を埋め込む。
WEB.md を直したら `python tools/build_lp.py` を流し直す（tests が食い違いを見つける）。
"""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build() -> str:
    tpl = (ROOT / "tools" / "lp_template.html").read_text(encoding="utf-8")
    skill = (ROOT / "hikitsugi" / "SKILL.md").read_text(encoding="utf-8")
    version = re.search(r'version:\s*"([0-9.]+)"', skill).group(1)
    web_ja = (ROOT / "hikitsugi" / "WEB.md").read_text(encoding="utf-8")
    web_en = (ROOT / "hikitsugi" / "WEB.en.md").read_text(encoding="utf-8")
    for name, text in (("WEB.md", web_ja), ("WEB.en.md", web_en)):
        if "</script" in text.lower():
            raise SystemExit(f"{name} に </script が含まれていて埋め込めません")
    ex_ja = (ROOT / "examples" / "handoff.ja.md").read_text(encoding="utf-8").rstrip("\n")
    ex_en = (ROOT / "examples" / "handoff.en.md").read_text(encoding="utf-8").rstrip("\n")
    out = (
        tpl.replace("{{VERSION}}", version)
        .replace("{{WEB_JA_LEN}}", f"{len(web_ja):,}")
        .replace("{{WEB_EN_LEN}}", f"{len(web_en):,}")
        .replace("{{EXAMPLE_JA}}", html.escape(ex_ja, quote=False))
        .replace("{{EXAMPLE_EN}}", html.escape(ex_en, quote=False))
        .replace("{{WEB_JA}}", "\n" + web_ja)
        .replace("{{WEB_EN}}", "\n" + web_en)
    )
    if "{{" in out:
        raise SystemExit("埋め込み忘れの {{...}} が残っています")
    return out


def main(argv: list[str]) -> int:
    out = build()
    target = ROOT / "docs" / "index.html"
    if "--check" in argv:
        if target.read_text(encoding="utf-8") != out:
            print("docs/index.html が古いままです。python tools/build_lp.py を流してください")
            return 1
        print("docs/index.html は最新です")
        return 0
    target.parent.mkdir(exist_ok=True)
    target.write_text(out, encoding="utf-8", newline="\n")
    print(f"wrote {target.relative_to(ROOT)} ({len(out):,} chars)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
