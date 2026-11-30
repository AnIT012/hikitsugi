"""0-token deterministic checker for hikitsugi handoffs.

v2 (2.x) handoffs start with `# INDEX` and split the rest into `# topic:` blocks.
v1 cards (`# 引き継ぎカード`) are still accepted.

Pure Python 3.10+ standard library. Zero external dependencies.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Sequence

DEFAULT_MAX_LINES: int | None = None  # 行数は既定では見ない。--max-lines を付けた時だけ警告する

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("APIキー（OpenAI / Anthropic系）", re.compile(r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_-]{16,}\b")),
    ("GitHubトークン", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b|\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("AWSアクセスキー", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Google APIキー", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Slackトークン", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("秘密鍵ブロック", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("パスワード・シークレット直書き", re.compile(r"(?i)\b(?:password|passwd|api[_-]?key|secret[_-]?key|access[_-]?token)\s*[:=]\s*['\"]?[^\s'\"\[\]]{6,}")),
    ("メールアドレス", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("電話番号（日本形式）", re.compile(r"(?<!\d)(?:0[789]0[- ]?\d{4}[- ]?\d{4}|0\d{1,3}-\d{2,4}-\d{4})(?!\d)")),
    ("カード番号らしき16桁", re.compile(r"(?<!\d)(?:\d{4}[- ]?){3}\d{4}(?!\d)")),
    ("秘密パラメータ付きURL", re.compile(
        r"https?://\S*[?&#](?:token|access_token|id_token|refresh_token|auth|authorization|key|api_key|apikey|"
        r"secret|client_secret|password|passwd|pwd|sig|signature|code|session|sessionid|sid|jwt|"
        r"X-Amz-Signature|X-Amz-Credential|X-Goog-Signature)=[^&\s#]+", re.IGNORECASE)),
]

FILLER_PATTERNS: list[str] = [
    "承知いたしました",
    "承知しました",
    "させていただきます",
    "よろしくお願いいたします",
    "よろしくお願いします",
    "お気軽に",
    "以上となります",
    "お疲れさまです",
    "お疲れ様です",
]

TAG_RE = re.compile(r"^\s*(?:[-*]\s*)?\[(確定|仮定|やめた|制約|次|未確認|decided|assumed|rejected|unverified)\]\s*(.*)$", re.IGNORECASE)
TAG_ALIASES = {"decided": "確定", "assumed": "仮定", "rejected": "やめた", "unverified": "未確認"}
HEADER_RE = re.compile(r"^#\s*引き継ぎカード")
INDEX_RE = re.compile(r"^#\s*INDEX\s*$")
TOPIC_RE = re.compile(r"^#\s*topic\s*[:：]\s*(.+?)\s*$", re.IGNORECASE)
INDEX_FIELD_RE = re.compile(r"^\s*([-*]\s*)?(rules|corrections|env|facts|topics|next|resume)\s*[：:]\s*(.*)$")
BULLET_RE = re.compile(r"^\s*[-*]\s*(.+)$")
INDEX_FIELDS = ("rules", "corrections", "env", "facts", "topics", "next", "resume")
TOPIC_LINE_RE = re.compile(r"^\s+[-*]\s*(.+)$")
STATUS_RE = re.compile(r"(進行中|保留|active|on hold)", re.IGNORECASE)
ON_HOLD = ("保留", "on hold")
RESUME_ANY_RE = re.compile(r"resume\s*[：:]\s*(run_now|wait_approval)")
QUOTE_RE = re.compile(r"「[^」]*」")
RESUME_VALUES = ("run_now", "wait_approval")
RAW_HEADER_RE = re.compile(r"^##\s*(?:参照・成果物|参照と成果物|生データ|References?|raw data|Raw data)\s*$")

# --source で「元の会話にあってカードに無い」物を拾うための目印
ANCHOR_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("URL", re.compile(r"https?://[^\s)>\]」』`]+")),
    ("コード・パス", re.compile(r"`([^`\n]{2,80})`")),
    ("日付", re.compile(r"\d{4}-\d{2}-\d{2}|\d{1,2}月\d{1,2}日")),
    ("時刻", re.compile(r"(?<!\d)\d{1,2}:\d{2}(?!\d)")),
    ("数値", re.compile(r"\d[\d,.]*\s?(?:字|件|名|人|円|ms|秒|分|行|%|％|GB|MB|KB|px|★)")),
]


def split_raw_section(body: str) -> tuple[str, str]:
    """Split a card into (card part, `## 参照・成果物` part). The reference part is not line-limited."""
    lines = body.splitlines()
    for i, ln in enumerate(lines):
        if RAW_HEADER_RE.match(ln.strip()):
            return "\n".join(lines[:i]), "\n".join(lines[i:])
    return body, ""


def _norm(s: str) -> str:
    return re.sub(r"[\s,`]", "", s)


def find_missing_anchors(card_text: str, source_text: str, limit: int = 20) -> list[tuple[str, str]]:
    """Return (kind, token) found in the source but absent from the card (whitespace/comma-insensitive)."""
    card_norm = _norm(card_text)
    seen: set[str] = set()
    missing: list[tuple[str, str]] = []
    for kind, pat in ANCHOR_PATTERNS:
        for m in pat.finditer(source_text):
            token = (m.group(1) if pat.groups else m.group(0)).strip()
            key = _norm(token)
            if len(key) < 2 or key in seen:
                continue
            seen.add(key)
            if key not in card_norm:
                missing.append((kind, token))
    return missing[:limit]


@dataclass
class Issue:
    severity: str  # "error" | "warn"
    code: str
    message: str
    line: int | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "severity": self.severity,
            "code": self.code,
            "message": self.message,
            "line": self.line,
        }


@dataclass
class CheckResult:
    card_lines: int
    total_chars: int
    approx_tokens: int
    tag_counts: dict[str, int] = field(default_factory=dict)
    issues: list[Issue] = field(default_factory=list)
    compression_ratio: float | None = None

    @property
    def ok(self) -> bool:
        return not any(i.severity == "error" for i in self.issues)

    def to_dict(self) -> dict[str, object]:
        return {
            "ok": self.ok,
            "card_lines": self.card_lines,
            "total_chars": self.total_chars,
            "approx_tokens": self.approx_tokens,
            "compression_ratio": self.compression_ratio,
            "tag_counts": self.tag_counts,
            "issues": [i.to_dict() for i in self.issues],
        }


def estimate_tokens(text: str) -> int:
    """Rough cross-model token estimate (Japanese ~0.75 tok/char, ASCII ~0.25 tok/char)."""
    if not text:
        return 0
    ascii_chars = sum(1 for c in text if ord(c) < 128)
    non_ascii = len(text) - ascii_chars
    return max(1, int(round(ascii_chars * 0.25 + non_ascii * 0.75)))


def extract_card_block(text: str) -> str:
    """If the input is wrapped in a single fenced markdown block, unwrap it."""
    stripped = text.strip()
    m = re.match(r"^```[a-zA-Z0-9_-]*\r?\n(.*?)\r?\n```$", stripped, flags=re.DOTALL)
    if m:
        return m.group(1)
    return stripped


def _topic_name(entry: str) -> str:
    """`名前（進行中）：状態 → topics/x.md` から名前だけを取り出す。"""
    name = re.split(r"[（(：:]", entry, maxsplit=1)[0]
    return name.strip().strip("`*")


def _same_topic(a: str, b: str) -> bool:
    na, nb = _norm(a), _norm(b)
    return bool(na and nb) and (na == nb or na in nb or nb in na)


def is_v2(body: str) -> bool:
    return any(INDEX_RE.match(ln.strip()) for ln in body.splitlines())


def _check_v2_structure(lines: list[str], issues: list[Issue]) -> None:
    index_at = next(i for i, ln in enumerate(lines) if INDEX_RE.match(ln.strip()))
    if not any(ln.strip() for ln in lines[:index_at]):
        issues.append(Issue(
            severity="warn", code="missing_resume_line",
            message="`# INDEX` の前に1行目の再開指示がありません。スキルを入れていない受け手でも動くよう、SKILL.md の1行目を入れてください。",
        ))

    fields: dict[str, tuple[str, int]] = {}
    topic_entries: list[tuple[str, int]] = []
    current = None
    dashless = False  # 「rules:」のように行頭の - を付けずに欄を書く形
    field_indent = 0
    for i in range(index_at + 1, len(lines)):
        ln = lines[i]
        if TOPIC_RE.match(ln.strip()) or (ln.startswith("#") and not ln.startswith("##")):
            break
        indent = len(ln) - len(ln.lstrip())
        # 欄の行より深く字下げした箇条書きは、その欄の1件（rules・corrections・topics を1件1行で書く形）。
        # 中身が「next: …」のように欄の名前で始まっていても、欄の見出しとは読まない。
        nested = current is not None and indent > field_indent and BULLET_RE.match(ln)
        m = None if nested else INDEX_FIELD_RE.match(ln)
        if m:
            current = m.group(2)
            dashless = not m.group(1)
            field_indent = len(ln) - len(ln.lstrip())
            fields[current] = (m.group(3).strip(), i + 1)
            continue
        tm = nested or (BULLET_RE if dashless else TOPIC_LINE_RE).match(ln)
        if tm and current == "topics":
            topic_entries.append((tm.group(1).strip(), i + 1))
        elif tm and current and not fields[current][0]:
            # 「- rules：」の下に字下げで続く書き方も、中身ありとして扱う
            fields[current] = (tm.group(1).strip(), fields[current][1])

    index_text = "\n".join(lines[index_at:])
    if "resume" not in fields:
        m_any = RESUME_ANY_RE.search(index_text)
        if m_any:
            fields["resume"] = (m_any.group(1), None)  # next の行の中に書かれていても認める
    for name in INDEX_FIELDS:
        if name not in fields:
            issues.append(Issue(
                severity="error", code="index_field_missing",
                message=f"INDEX に `{name}` がありません。該当が無くても「なし」と書いてください（黙って落ちたのか、無いのかを区別するため）。",
            ))
        elif name not in ("topics",) and not fields[name][0]:
            issues.append(Issue(
                severity="warn", code="index_field_empty",
                message=f"INDEX の `{name}` が空です。無いなら「なし」と書いてください。",
                line=fields[name][1],
            ))

    if "resume" in fields:
        value, line_no = fields["resume"]
        if not any(v in value for v in RESUME_VALUES):
            issues.append(Issue(
                severity="error", code="resume_invalid",
                message="`resume` は `run_now`（すぐ実行）か `wait_approval`（確認待ち）のどちらかにしてください。",
                line=line_no,
            ))

    if "topics" in fields:
        inline = fields["topics"][0]
        if inline and inline not in ("なし", "none", "None"):
            for part in reversed([x.strip() for x in re.split(r"／| \| ", inline) if x.strip()]):
                topic_entries.insert(0, (part, fields["topics"][1]))
        for entry, line_no in topic_entries:
            if not STATUS_RE.search(entry):
                issues.append(Issue(
                    severity="warn", code="topic_missing_status",
                    message=f"話題「{_topic_name(entry)}」に（進行中）か（保留）（英語なら active / on hold）がありません。受け手が保留の話題に手を出さないよう添えてください。",
                    line=line_no,
                ))

    blocks = [(TOPIC_RE.match(ln.strip()).group(1), i + 1) for i, ln in enumerate(lines) if TOPIC_RE.match(ln.strip())]
    indexed = [(_topic_name(e), STATUS_RE.search(e), n) for e, n in topic_entries]
    active = [x for x in indexed if not (x[1] and x[1].group(1).lower() in ON_HOLD)]
    if not blocks and len(active) <= 1:
        return  # 進めている話題が1つなら `# topic:` の見出しは省いてよい
    for name, status, line_no in indexed:
        is_hold = bool(status and status.group(1).lower() in ON_HOLD)
        if name and not is_hold and not any(_same_topic(name, b) for b, _ in blocks):
            issues.append(Issue(
                severity="warn", code="topic_block_missing",
                message=f"INDEX の話題「{name}」に `# topic:` の欄がありません。",
                line=line_no,
            ))
    for b, line_no in blocks:
        if not any(_same_topic(name, b) for name, _, _ in indexed):
            issues.append(Issue(
                severity="warn", code="topic_not_indexed",
                message=f"`# topic: {b}` が INDEX の topics にありません。受け手は INDEX から話題を探すので1行足してください。",
                line=line_no,
            ))


def read_handoff(path: Path) -> str:
    """ファイル1枚、またはフォルダ（`handoff/INDEX.md` と `topics/*.md`）を1つの文にして返す。"""
    if path.is_dir():
        index = path / "INDEX.md"
        if not index.is_file():
            raise FileNotFoundError(f"{path} に INDEX.md がありません")
        parts = [index.read_text(encoding="utf-8")]
        topics_dir = path / "topics"
        if topics_dir.is_dir():
            parts += [p.read_text(encoding="utf-8") for p in sorted(topics_dir.glob("*.md"))]
        return "\n\n".join(parts)
    return path.read_text(encoding="utf-8")


def check_card(
    text: str,
    *,
    max_lines: int | None = DEFAULT_MAX_LINES,
    source_text: str | None = None,
) -> CheckResult:
    body = extract_card_block(text)
    card_part, _ref_part = split_raw_section(body)
    raw_lines = body.splitlines()  # 秘密の検査は参照・成果物の欄まで含める
    non_empty_lines = [ln for ln in card_part.splitlines() if ln.strip()]  # 行数は欄の手前まで

    tag_counts: dict[str, int] = {
        "確定": 0,
        "仮定": 0,
        "やめた": 0,
        "制約": 0,
        "次": 0,
        "未確認": 0,
    }
    issues: list[Issue] = []

    v2 = is_v2(body)
    has_header = v2
    if v2:
        card_part = body
        non_empty_lines = [ln for ln in body.splitlines() if ln.strip()]
        _check_v2_structure(raw_lines, issues)

    for idx, line in enumerate(raw_lines, start=1):
        if HEADER_RE.match(line.strip()):
            has_header = True

        # Secret / PII scan (never allow raw secrets even on non-tag lines)
        for label, pat in SECRET_PATTERNS:
            if pat.search(line):
                issues.append(
                    Issue(
                        severity="error",
                        code="secret_leak",
                        message=f"{label}の混入を検出しました。[伏せ字]に置き換えてください。",
                        line=idx,
                    )
                )

        # Filler scan
        unquoted = QUOTE_RE.sub("", line)  # 「」で引いた禁止語の例は数えない
        for filler in FILLER_PATTERNS:
            if filler in unquoted:
                issues.append(
                    Issue(
                        severity="warn",
                        code="filler_phrase",
                        message=f"冗長な挨拶・丁寧語「{filler}」が含まれています。削るとトークンを減らせます。",
                        line=idx,
                    )
                )

        # Tag parsing
        m = TAG_RE.match(line)
        if m:
            tag, content = TAG_ALIASES.get(m.group(1).lower(), m.group(1)), m.group(2).strip()
            tag_counts[tag] = tag_counts.get(tag, 0) + 1
            if not content:
                continue  # 「- [確定]」の下に字下げで並べる書き方

            if tag == "やめた":
                has_reason = any(sep in content.lower() for sep in ("｜", "|", "理由", "→", "：", "reason", "because"))
                if not has_reason:
                    issues.append(
                        Issue(
                            severity="warn",
                            code="rejected_missing_reason",
                            message="[やめた] に理由がありません。「案｜理由：…」の形で1行添えると再提案を防げます。",
                            line=idx,
                        )
                    )

            if tag == "仮定":
                has_condition = any(
                    kw in content.lower() for kw in ("外れる条件", "条件", "確認", "次第", "（", "(", "if ", "unless")
                )
                if not has_condition:
                    issues.append(
                        Issue(
                            severity="warn",
                            code="assumption_missing_condition",
                            message="[仮定] に外れる条件がありません。「（外れる条件：…）」を添えると確定事実と混ざりません。",
                            line=idx,
                        )
                    )

    if not has_header:
        issues.append(
            Issue(
                severity="error",
                code="missing_header",
                message="`# INDEX` の欄がありません（v1 のカードなら「# 引き継ぎカード（…）」の見出し）。",
            )
        )

    if max_lines is not None and len(non_empty_lines) > max_lines:
        issues.append(
            Issue(
                severity="warning",
                code="too_many_lines",
                message=f"カードが {len(non_empty_lines)} 行あります（目安 {max_lines} 行）。挨拶・経緯の重複を削れるか見てください。決定・やめた理由・禁止事項・直前の依頼・パスは削らないでください。",
            )
        )

    if tag_counts["確定"] == 0:
        issues.append(
            Issue(
                severity="warn",
                code="missing_confirmed",
                message="[確定] が0件です。決まっている事実や方針が1つ以上あれば明記してください。",
            )
        )

    if tag_counts["次"] == 0 and not v2 and has_header:
        issues.append(
            Issue(
                severity="error",
                code="missing_next",
                message="[次] がありません。新しいチャットで最初にやる作業を1〜3件書いてください。",
            )
        )

    approx_tokens = estimate_tokens(body)
    compression_ratio: float | None = None
    if source_text is not None and len(source_text.strip()) > 0:
        for kind, token in find_missing_anchors(body, source_text):
            issues.append(
                Issue(
                    severity="warn",
                    code="source_anchor_missing",
                    message=f"元の会話にある{kind}「{token}」が引き継ぎにありません。必要なら [確定] か refs に残してください。",
                )
            )
        src_tokens = estimate_tokens(source_text)
        if src_tokens > 0:
            compression_ratio = round(approx_tokens / src_tokens, 3)

    return CheckResult(
        card_lines=len(non_empty_lines),
        total_chars=len(body),
        approx_tokens=approx_tokens,
        tag_counts=tag_counts,
        issues=issues,
        compression_ratio=compression_ratio,
    )


def format_report(result: CheckResult) -> str:
    status = "OK" if result.ok else "NG"
    lines = [
        f"hikitsugi-check: {status} ({result.card_lines}行 / {result.total_chars}字 / 約{result.approx_tokens}トークン)"
    ]
    if result.compression_ratio is not None:
        pct = round((1.0 - result.compression_ratio) * 100, 1)
        lines.append(f"  圧縮率: 元会話比 {pct}% 削減（{round(result.compression_ratio * 100, 1)}% に圧縮）")
    tag_summary = " / ".join(f"{k}:{v}" for k, v in result.tag_counts.items() if v > 0)
    if tag_summary:
        lines.append(f"  タグ内訳: {tag_summary}")
    for issue in result.issues:
        loc = f"L{issue.line}: " if issue.line is not None else ""
        mark = "ERROR" if issue.severity == "error" else "WARN"
        lines.append(f"  - [{mark}] {loc}{issue.message}")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="hikitsugi-check",
        description="hikitsugi の引き継ぎを0トークンで検査します（INDEX の必須欄・話題の対応・個人情報/APIキー混入・元の会話との抜け・任意で行数）。",
    )
    parser.add_argument("card", nargs="?", help="検査する引き継ぎ（.md）か handoff/ フォルダ。省略時は標準入力。")
    parser.add_argument("--source", help="元の会話ログ（圧縮率を計算する場合に指定）。")
    parser.add_argument("--max-lines", type=int, default=DEFAULT_MAX_LINES, help="この行数を超えたら警告する（既定: 行数は見ない）。")
    parser.add_argument("--json", action="store_true", help="JSON形式で出力する。")
    parser.add_argument("--strict", action="store_true", help="警告（WARN）でも終了コード2を返す。")
    args = parser.parse_args(argv)

    if args.card:
        text = read_handoff(Path(args.card))
    else:
        text = sys.stdin.read()

    source_text = Path(args.source).read_text(encoding="utf-8") if args.source else None
    result = check_card(text, max_lines=args.max_lines, source_text=source_text)

    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(format_report(result))

    if not result.ok:
        return 2
    if args.strict and result.issues:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
