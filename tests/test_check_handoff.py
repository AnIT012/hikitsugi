"""Unit tests for hikitsugi skill structure and 0-token checker CLI."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from hikitsugi.scripts.check_handoff import check_card, main, read_handoff

ROOT = Path(__file__).resolve().parent.parent

VALID_CARD = """以下の引き継ぎカードを読み、`[確定]` と `[制約]` を守り、`[やめた]` を再提案せず、`[次]` の1番目からそのまま続けてください。

# 引き継ぎカード（LP公開準備）
- 目的：新サービスのLPを今日中に公開する
- 現在地：構成確定済み、ヒーロー文言の仕上げ前

## 状態
- [確定] ターゲットは非エンジニアのChatGPT/Claude利用者
- [確定] 料金は無料（MITライセンス）
- [仮定] プリセットは4種類が最適（外れる条件：スマホ画面で折り返しが崩れたら3種類に絞る）
- [やめた] 独自の圧縮記号を使う｜理由：別AIで誤読が増え、人間が目視確認できないため

## 制約と環境
- [制約] 丁寧語は控えめ、1文を短く、絵文字は使わない
- [制約] 外部ライブラリ不要の単一HTMLで書く

## 次にやること
- [次] ヒーロー見出し3案から1案を選び `docs/index.html` に反映する
- [次] スマホ幅（390px）で1タップコピーの動作を確認する
"""


def test_valid_card_passes_strict() -> None:
    res = check_card(VALID_CARD)
    assert res.ok
    assert res.issues == []
    assert res.card_lines <= 30
    assert res.tag_counts["確定"] == 2
    assert res.tag_counts["仮定"] == 1
    assert res.tag_counts["やめた"] == 1
    assert res.tag_counts["制約"] == 2
    assert res.tag_counts["次"] == 2


def test_fenced_card_is_unwrapped() -> None:
    fenced = f"```markdown\n{VALID_CARD}\n```"
    res = check_card(fenced)
    assert res.ok
    assert res.issues == []


def test_over_max_lines_is_warning_only_when_asked() -> None:
    long_card = VALID_CARD + "\n" + "\n".join(f"- [確定] 項目{i}" for i in range(25))
    res = check_card(long_card, max_lines=30)
    assert res.ok
    assert any(i.code == "too_many_lines" and i.severity == "warning" for i in res.issues)


def test_no_line_limit_by_default() -> None:
    long_card = VALID_CARD + "\n" + "\n".join(f"- [確定] 項目{i}" for i in range(60))
    res = check_card(long_card)
    assert res.ok
    assert not any(i.code == "too_many_lines" for i in res.issues)


def test_missing_next_is_error() -> None:
    card = "# 引き継ぎカード（テスト）\n- [確定] テスト済み\n"
    res = check_card(card)
    assert not res.ok
    assert any(i.code == "missing_next" for i in res.issues)


def test_missing_header_is_error() -> None:
    card = "- [確定] テスト済み\n- [次] 確認する\n"
    res = check_card(card)
    assert not res.ok
    assert any(i.code == "missing_header" for i in res.issues)


def test_rejected_without_reason_warns() -> None:
    card = """# 引き継ぎカード（テスト）
- [確定] 方針A
- [やめた] 方針B
- [次] 実装する
"""
    res = check_card(card)
    assert res.ok
    assert any(i.code == "rejected_missing_reason" for i in res.issues)


def test_assumption_without_condition_warns() -> None:
    card = """# 引き継ぎカード（テスト）
- [確定] 方針A
- [仮定] おそらくユーザーは100人くらい
- [次] 実装する
"""
    res = check_card(card)
    assert res.ok
    assert any(i.code == "assumption_missing_condition" for i in res.issues)


def test_secret_and_pii_detection() -> None:
    secret_samples = [
        "sk-proj-1234567890abcdef1234567890",
        "ghp_1234567890abcdef1234567890abcd",
        "yamada@example.co.jp",
        "090-1234-5678",
        "password=mySuperSecret123",
    ]
    for sample in secret_samples:
        card = f"# 引き継ぎカード（テスト）\n- [確定] 値: {sample}\n- [次] 続行\n"
        res = check_card(card)
        assert not res.ok, f"Failed to detect secret: {sample}"
        assert any(i.code == "secret_leak" for i in res.issues)


def test_filler_warns() -> None:
    card = """# 引き継ぎカード（テスト）
- [確定] 承知いたしました、方針Aで進めさせていただきます
- [次] 実装する
"""
    res = check_card(card)
    assert any(i.code == "filler_phrase" for i in res.issues)


def test_compression_ratio_calculation() -> None:
    source = "長い会話のテストです。" * 200
    res = check_card(VALID_CARD, source_text=source)
    assert res.compression_ratio is not None
    assert 0 < res.compression_ratio < 0.5


def test_cli_json_output_and_exit_codes(tmp_path: Path, capsys) -> None:
    card_path = tmp_path / "card.md"
    card_path.write_text(VALID_CARD, encoding="utf-8")
    code = main([str(card_path), "--json"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True

    bad_path = tmp_path / "bad.md"
    bad_path.write_text("# 引き継ぎカード（NG）\n- [確定] test@example.com\n- [次] 修正\n", encoding="utf-8")
    code_bad = main([str(bad_path)])
    assert code_bad == 2


def test_skill_files_version_and_structure() -> None:
    skill_md = (ROOT / "hikitsugi" / "SKILL.md").read_text(encoding="utf-8")
    always_md = (ROOT / "hikitsugi" / "ALWAYS.md").read_text(encoding="utf-8")
    web_md = (ROOT / "hikitsugi" / "WEB.md").read_text(encoding="utf-8")

    m = re.search(r'version:\s*"([0-9]+\.[0-9]+\.[0-9]+)"', skill_md)
    assert m, "SKILL.md must have version metadata"
    ver = m.group(1)
    assert f"hikitsugi Lite {ver}" in always_md.splitlines()[0]
    assert f"hikitsugi Web {ver}" in web_md.splitlines()[0]
    assert len(web_md.replace("\n", "\r\n")) <= 1500, "WEB.md must fit the ChatGPT custom instruction box (1,500 chars)"
    web_en = (ROOT / "hikitsugi" / "WEB.en.md").read_text(encoding="utf-8")
    assert f"hikitsugi Web {ver}" in web_en.splitlines()[0]
    assert len(web_en.replace("\n", "\r\n")) <= 1500, "WEB.en.md must fit the ChatGPT custom instruction box (1,500 chars)"
    for ref in ("formats.md", "folder-mode.md"):
        assert (ROOT / "hikitsugi" / "references" / ref).is_file()


def test_raw_section_is_not_line_limited() -> None:
    raw = "\n## 参照・成果物\n- docs/index.html（1-80行・変更済）：LP本体\n- [要再添付] spec.pdf（3ページ目の表）\n" + "\n".join(f"下書きの{i}行目" for i in range(40))
    res = check_card(VALID_CARD + raw, max_lines=30)
    assert res.ok
    assert res.card_lines <= 30


def test_source_reports_missing_anchors() -> None:
    source = "ブランチは `claude/release-1.0.1` で、締切は12月8日 12:00、上限は400字。資料は https://example.com/spec にある。"
    res = check_card(VALID_CARD, source_text=source)
    missing = {i.message for i in res.issues if i.code == "source_anchor_missing"}
    assert any("claude/release-1.0.1" in m for m in missing)
    assert any("12月8日" in m for m in missing)
    assert any("12:00" in m for m in missing)
    assert any("400字" in m for m in missing)
    assert any("https://example.com/spec" in m for m in missing)
    assert res.ok  # warnings only


def test_source_anchor_present_is_not_reported() -> None:
    source = "公開先は `docs/index.html`、確認は390px。"
    res = check_card(VALID_CARD, source_text=source)
    assert not any("docs/index.html" in i.message for i in res.issues if i.code == "source_anchor_missing")


def test_secret_query_url_is_error() -> None:
    card = VALID_CARD + "\n## 参照・成果物\n- https://example.com/share?token=abc123def456：共有ページ\n"
    res = check_card(card)
    assert not res.ok
    assert any(i.code == "secret_leak" and "秘密パラメータ付きURL" in i.message for i in res.issues)


def test_masked_or_plain_url_is_ok() -> None:
    card = VALID_CARD + "\n## 参照・成果物\n- https://example.com/docs?page=2：仕様\n- [伏せ字]：共有ページ\n"
    res = check_card(card)
    assert res.ok
    assert not any(i.code == "secret_leak" for i in res.issues)


def test_secret_in_reference_section_is_scanned() -> None:
    card = VALID_CARD + "\n## 参照・成果物\n- api_key = sk-ant-abcdefghijklmnopqrstuvwx\n"
    res = check_card(card)
    assert not res.ok


# ---- v2（INDEX と話題ごとの欄）----

V2 = """以下を読み、INDEXを守り、[やめた]を再提案せず、書かれていない進捗や事実は未確認として扱い、envに無い道具や未添付の[要再添付]があれば推測せず1行で伝え、resumeに従ってnextから始めてください。

# INDEX
- rules：「結論を先に、最後に → で質問を1つ」「公開・送信は本人のOKの後」
- corrections：「×タメ口 → ○です・ます」
- env：前のAIは Claude Code（ファイル編集・テスト実行ができた）
- facts：公開は本人のOKの後
- topics：
  - LP公開（進行中）：ヒーロー文言の仕上げ前
  - 告知文（保留）：LPの後
- next：ヒーロー見出し3案から1案を選び `docs/index.html` に反映する
- resume：run_now

# topic: LP公開
- [確定] 料金は無料（MITライセンス）
- [仮定] プリセットは4種類（外れる条件：390pxで折り返しが崩れたら3種類）
- [やめた] 独自の圧縮記号｜理由：別AIで誤読が増えるため
- refs：`docs/index.html`（変更済）：LP本体 / [要再添付] spec.pdf（3ページ目）
- draft（未保存のみ原文）：
  どのAIにも、続きをそのまま渡せる。
"""


def test_v2_valid_passes_without_issues() -> None:
    res = check_card(V2)
    assert res.ok
    assert res.issues == []
    assert res.tag_counts["確定"] == 1


def test_v2_fenced_is_unwrapped() -> None:
    res = check_card(f"```markdown\n{V2}\n```")
    assert res.ok and res.issues == []


def test_v2_missing_index_field_is_error() -> None:
    res = check_card(V2.replace("- env：前のAIは Claude Code（ファイル編集・テスト実行ができた）\n", ""))
    assert not res.ok
    assert any(i.code == "index_field_missing" and "env" in i.message for i in res.issues)


def test_v2_nashi_is_accepted_and_empty_warns() -> None:
    assert check_card(V2.replace("「×タメ口 → ○です・ます」", "なし")).issues == []
    res = check_card(V2.replace("「×タメ口 → ○です・ます」", ""))
    assert res.ok
    assert any(i.code == "index_field_empty" for i in res.issues)


def test_v2_resume_must_be_known_value() -> None:
    res = check_card(V2.replace("- resume：run_now", "- resume：すぐ"))
    assert not res.ok
    assert any(i.code == "resume_invalid" for i in res.issues)


def test_v2_topic_without_status_warns() -> None:
    res = check_card(V2.replace("LP公開（進行中）", "LP公開"))
    assert res.ok
    assert any(i.code == "topic_missing_status" for i in res.issues)


def test_v2_topic_index_and_blocks_must_match() -> None:
    res = check_card(V2 + "\n# topic: 価格表\n- [確定] 無料\n")
    assert any(i.code == "topic_not_indexed" and "価格表" in i.message for i in res.issues)
    res2 = check_card(V2.replace("告知文（保留）", "告知文（進行中）"))
    assert any(i.code == "topic_block_missing" and "告知文" in i.message for i in res2.issues)


def test_v2_on_hold_topic_needs_no_block() -> None:
    assert not any(i.code == "topic_block_missing" for i in check_card(V2).issues)


def test_v2_missing_resume_line_warns() -> None:
    res = check_card(V2.split("\n", 2)[2])
    assert res.ok
    assert any(i.code == "missing_resume_line" for i in res.issues)


def test_v2_secret_and_rejected_reason_checks_still_apply() -> None:
    res = check_card(V2 + "\n# topic: 共有\n- refs：https://example.com/s?token=abc123def456\n")
    assert not res.ok
    assert any(i.code == "secret_leak" for i in res.issues)
    res2 = check_card(V2.replace("[やめた] 独自の圧縮記号｜理由：別AIで誤読が増えるため", "[やめた] 独自の圧縮記号"))
    assert any(i.code == "rejected_missing_reason" for i in res2.issues)


def test_v2_folder_mode_is_read_as_one(tmp_path: Path, capsys) -> None:
    head, topic = V2.split("# topic: LP公開")
    (tmp_path / "topics").mkdir()
    (tmp_path / "INDEX.md").write_text(head.replace("ヒーロー文言の仕上げ前", "ヒーロー文言の仕上げ前 → topics/lp.md"), encoding="utf-8")
    (tmp_path / "topics" / "lp.md").write_text("# topic: LP公開" + topic, encoding="utf-8")
    assert check_card(read_handoff(tmp_path)).issues == []
    assert main([str(tmp_path)]) == 0


def test_v2_field_with_indented_items_is_not_empty() -> None:
    card = V2.replace("- rules：「結論を先に、最後に → で質問を1つ」「公開・送信は本人のOKの後」", "- rules：\n  - 「結論を先に、最後に → で質問を1つ」\n  - 「公開・送信は本人のOKの後」")
    assert check_card(card).issues == []


def test_v2_missing_facts_is_error() -> None:
    res = check_card(V2.replace("- facts：公開は本人のOKの後\n", ""))
    assert any(i.code == "index_field_missing" and "facts" in i.message for i in res.issues)


SINGLE = """以下を読み、INDEXを守り、[やめた]を再提案せず、書かれていない進捗や事実は未確認として扱い、envに無い道具や未添付の[要再添付]があれば推測せず1行で伝え、resumeに従ってnextから始めてください。

# INDEX
- rules：「です・ます」
- corrections：なし
- env：なし
- facts：なし
- topics：
  - ES の推敲（進行中）：400字に収める所
- next：2段落目を削る
- resume：run_now

- [確定] 上限は400字
- [やめた] 結論を最後に置く｜理由：読み手が途中で離れるため
- draft（未保存のみ原文）：
  私は〜
"""


def test_v2_single_topic_without_heading_is_ok() -> None:
    res = check_card(SINGLE)
    assert res.ok
    assert res.issues == []


def test_v2_two_topics_still_need_blocks() -> None:
    two = SINGLE.replace("  - ES の推敲（進行中）：400字に収める所", "  - ES の推敲（進行中）：400字に収める所\n  - 面接準備（進行中）：未着手")
    assert any(i.code == "topic_block_missing" for i in check_card(two).issues)


def test_v2_accepts_common_variations() -> None:
    card = SINGLE.replace("- next：2段落目を削る\n- resume：run_now", "- next：2段落目を削る。resume：run_now")
    card = card.replace("  - ES の推敲（進行中）：400字に収める所", "  - ES の推敲：進行中。400字に収める所")
    card = card.replace("- [確定] 上限は400字", "- [確定]\n  - 上限は400字")
    card = card.replace("- rules：「です・ます」", "- rules：「『させていただきます』は禁止」")
    assert check_card(card).issues == []


def test_v2_inline_topics_split_by_fullwidth_slash() -> None:
    card = SINGLE.replace("- topics：\n  - ES の推敲（進行中）：400字に収める所", "- topics：ES の推敲（進行中）／写真の背景（保留）")
    assert check_card(card).issues == []


EN = """Read the following, follow the INDEX, do not re-propose anything under [rejected], treat progress or facts not written here as unverified, say in one line if a tool in env or a [re-attach] file is missing instead of guessing, and start from next according to resume.

# INDEX
- rules: "Answer first, then at most 3 bullets"
- corrections: none
- env: previous AI was Claude Code (could edit files and run tests)
- facts: launch needs the user's OK
- topics:
  - Landing page (active): hero copy not final
  - Announcement (on hold): after the page
- next: pick one of three hero headlines and apply it to `docs/index.html`
- resume: run_now

# topic: Landing page
- [decided] Free, MIT license
- [assumed] Four presets (overturned if: they wrap at 390px)
- [rejected] Custom compression symbols | reason: other AIs misread them
- refs: `docs/index.html` (changed): the page / [re-attach] spec.pdf (page 3)
- draft (unsaved only, verbatim):
  Hand off to any AI and keep going.
"""


def test_english_handoff_passes() -> None:
    res = check_card(EN)
    assert res.ok
    assert res.issues == []
    assert res.tag_counts["確定"] == 1 and res.tag_counts["やめた"] == 1


def test_english_tag_checks_apply() -> None:
    res = check_card(EN.replace("Custom compression symbols | reason: other AIs misread them", "Custom compression symbols"))
    assert any(i.code == "rejected_missing_reason" for i in res.issues)
    res2 = check_card(EN.replace("Landing page (active)", "Landing page"))
    assert any(i.code == "topic_missing_status" for i in res2.issues)
    res3 = check_card(EN.replace("Announcement (on hold)", "Announcement (active)"))
    assert any(i.code == "topic_block_missing" for i in res3.issues)


def test_landing_page_is_built_from_current_files() -> None:
    import subprocess

    res = subprocess.run([sys.executable, str(ROOT / "tools" / "build_lp.py"), "--check"], capture_output=True, text=True, encoding="utf-8")
    assert res.returncode == 0, res.stdout + res.stderr
    page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    for name in ("WEB.md", "WEB.en.md"):
        assert (ROOT / "hikitsugi" / name).read_text(encoding="utf-8") in page


def test_readme_examples_pass_the_checker() -> None:
    for name in ("handoff.ja.md", "handoff.en.md"):
        res = check_card((ROOT / "examples" / name).read_text(encoding="utf-8"))
        assert res.ok and not res.issues, (name, res.issues)


def test_v2_index_fields_without_leading_dash() -> None:
    text = """以下を読み、INDEXを守り、[やめた]を再提案せず、nextから始めてください。

# INDEX
rules:
- 「です・ます」
corrections: なし
env: Claude Code
facts:
- ピン留めの6件は残す
topics:
- 告知文：進行中
- 機材：保留
next: 告知文を出す
resume: run_now

# topic: 告知文
- [確定] 参加費は無料
"""
    res = check_card(text)
    assert res.ok
    assert not [i for i in res.issues if i.code in ("index_field_missing", "topic_not_indexed", "topic_missing_status")]


MULTI_RULES = """以下を読み、INDEXを守り、[やめた]を再提案せず、nextから始めてください。

# INDEX
- rules：
  - 「結論を先に太字で、最後に❓を1つ」
  - 「です・ます」
  - 「見出しに絵文字を使わない」
- corrections：
  - 「×イベント → ○LT会」
  - 「×ユーザー → ○参加者」
- env：Claude Code
- facts：開催は12/19
- topics：
  - 告知文（進行中）：LINE用の本文
- next：告知文を出す
- resume：run_now
- [確定] 参加費は無料
"""


def test_v2_multiline_rules_and_corrections_pass() -> None:
    res = check_card(MULTI_RULES)
    assert res.ok and not res.issues, [i.code for i in res.issues]


def test_v2_multiline_rules_dashless_pass() -> None:
    text = MULTI_RULES.replace("- rules：\n  - ", "rules：\n- ").replace("\n  - 「です・ます」", "\n- 「です・ます」")
    text = text.replace("\n  - 「見出しに絵文字を使わない」", "\n- 「見出しに絵文字を使わない」")
    res = check_card(text)
    assert not [i for i in res.issues if i.code in ("index_field_missing", "index_field_empty")]


def test_v2_rule_item_starting_with_field_name_is_not_a_field() -> None:
    # rules の1件が「next: …」で始まっても、next の欄とは読まない
    text = MULTI_RULES.replace("  - 「です・ます」", "  - next: の欄は1行で書く").replace("- next：告知文を出す\n", "")
    res = check_card(text)
    assert any(i.code == "index_field_missing" and "`next`" in i.message for i in res.issues)


def test_drift_line_points_back_to_rules() -> None:
    root = Path(__file__).resolve().parents[1] / "hikitsugi"
    ja = "この会話の最初に貼ったINDEXのrulesを守り直して"
    en = "Re-read the rules in the INDEX at the start of this chat"
    for name in ("WEB.md", "SKILL.md", "ALWAYS.md"):
        assert ja in (root / name).read_text(encoding="utf-8"), name
    for name in ("WEB.en.md", "SKILL.md", "ALWAYS.md"):
        assert en in (root / name).read_text(encoding="utf-8"), name
