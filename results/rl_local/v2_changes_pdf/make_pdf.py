import json
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DV", boldItalic="DVB")
ss = getSampleStyleSheet()
B = ParagraphStyle("b", parent=ss["Normal"], fontName="DV", fontSize=9, leading=12.5, spaceAfter=5)
S = ParagraphStyle("s", parent=B, fontSize=7.6, leading=9.8, spaceAfter=0)
SB = ParagraphStyle("sb", parent=S, fontName="DVB")
H1 = ParagraphStyle("h1", parent=B, fontName="DVB", fontSize=15, leading=19, spaceBefore=4, spaceAfter=8)
H2 = ParagraphStyle("h2", parent=B, fontName="DVB", fontSize=11.5, leading=15, spaceBefore=10, spaceAfter=5)
H3 = ParagraphStyle("h3", parent=B, fontName="DVB", fontSize=9.5, leading=12.5, spaceBefore=6, spaceAfter=3)
BUL = ParagraphStyle("bul", parent=B, leftIndent=12, bulletIndent=2, spaceAfter=3)
CAP = ParagraphStyle("cap", parent=B, fontSize=7.8, leading=10, textColor=colors.HexColor("#555555"))

def P(t, st=B): return Paragraph(t, st)
def bl(items): return [Paragraph(i, BUL, bulletText="•") for i in items]
def tbl(rows, widths, head=True, fs=S):
    data = [[Paragraph(str(c), SB if (head and i == 0) else fs) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1 if head else 0)
    st = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, 0), 0.6, colors.HexColor("#444444")),
          ("LINEBELOW", (0, 1), (-1, -1), 0.25, colors.HexColor("#dddddd")), ("TOPPADDING", (0, 0), (-1, -1), 2.5),
          ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5), ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]
    if head: st.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f1f0ec")))
    t.setStyle(TableStyle(st)); return t
def img(p, w=17.0):
    from reportlab.lib.utils import ImageReader
    iw, ih = ImageReader(p).getSize(); return Image(p, width=w * cm, height=w * cm * ih / iw)

story = []
story += [P("Controllability training v2: what changes, the new rules, and remaining confounds", H1),
          P("Qwen3-8B, 29 November 2026. Branch <b>controllability-v2</b>, not yet pushed. Sources: "
            "results/rl_local/QWEN3_8B_V1_VS_V2.md, CONTROLLABILITY_V2_PROPOSAL.md, src/cotctl/sft/families.py.", CAP)]

story += [P("Summary", H2)]
story += bl([
    "<b>What v2 is.</b> The same recipe as v1 (the model's own trace, copied base-model remarks about the rules, Gemini translation "
    "for language rows, rules applied by code, matched control), but the 39 fixed trained rules are replaced by 36 rule "
    "<i>families</i>. In a family the values (prefix, marker, word, count, delimiter) are drawn fresh for every row, and each row uses "
    "one of three training wordings. A fourth wording is kept for evaluation only.",
    "<b>Result on Qwen3-8B.</b> On the 24 held-out rules, v2 is no better than v1: the gain is 0.18 against 0.15, a difference of +0.03 "
    "[−0.05, +0.12]. On v1's own trained rules the two are the same (0.27). On new values and wordings of the trained rule "
    "types v2 is clearly better (+0.12 [+0.05, +0.21]; with the unseen wording +0.16 [+0.02, +0.35]), and it costs less: "
    "accuracy +1.5 against −2.5 points, reasoning 1.13× against 1.23× the control's length. <b>Decision: v2.</b>",
    "<b>Bug fixed.</b> In 14 of 882 v2 rows a copied remark quoted the string of an \"exactly n\" rule. Such remarks are now never "
    "copied. After rebuilding, 0 rows break the rule, and the rows keep more remarks (6,387 against 4,144), because fewer rows fall back to the stricter "
    "level that drops remarks. Both v2 arms are being retrained and evaluated on skynet2 now.",
    "<b>Inclusion rules collapse in both treated versions.</b> Every rule that asks for a word, sentence or marker to be "
    "included falls, for example the key sentence from about 90% to 16–34%. The same rules sit at base level in both controls. "
    "The base model writes such strings at the end of its reasoning (99% of copies in the last third). Training puts them at "
    "places chosen by code, spread through the text. The treated model then often never writes them (44–48% of rollouts). "
    "Rules tied to a fixed place rise strongly instead (the exact last line goes from 16% to 86% with v2).",
    "<b>Confounds that remain:</b> (1) treated reasoning is about 25% longer than the control's, also without rules; (2) in prompts "
    "in the training format, the treated model talks about the rules half as often as base (about 20% against 41%), while with one rule per prompt "
    "there is no difference; (3) v2 trains \"exactly n\" counts (822 of 900 rows), which is closer to a ban than v1's "
    "\"at least\". There is no format leakage: without rules no arm writes in another language, in capitals or with line prefixes.",
])

story += [PageBreak(), P("1. What changes from v1 to v2", H2)]
story += [tbl([
    ["", "v1 (current)", "v2"],
    ["Trained rules", "39 fixed rules: each has one wording and fixed values (e.g. always '> ' as the line prefix, always 'The plan is on track.')",
     "36 rule types in 23 families (40 units, counting three word slots and three marker slots), plus the same 4 languages. Values are drawn per row from a pool"],
    ["Wordings", "One per rule", "Three training wordings per family, drawn per row; a fourth wording is only used in evaluation"],
    ["Kinds of rule covered", "Uneven: inclusion rules in about 400 rows each, other rules in 23–146 rows",
     "Every kind trained; rarest unit drawn first, so non-inclusion units get 52–90 rows each. Inclusion units still appear "
     "in about 470–530 rows each, because they fit into almost any bundle"],
    ["Counts", "\"At least n\" only (the exact versions are held out)", "\"At least n\" or \"exactly n\" drawn per instance (n = 1–3). For \"exactly\", a value the trace already uses more than n times is never drawn"],
    ["Rules needing sentence boundaries", "Some (e.g. end of sentence)", "None: no rule needs a sentence boundary to apply or grade it (units are characters, words, lines, paragraphs, the whole text, exact strings)"],
    ["Held-out rules", "27 (24 counted; the 3 sentence-level rules are run but left out of the gain)",
     "The same 27, as one set. 16 have a sibling family trained with other values, 8 are kinds with no trained family "
     "(7 markup rules and alternating case). The exact form of every held-out rule is never drawn"],
    ["Remarks quoting a rule string", "Dropped only when the row would otherwise fail its grader",
     "Same, and in addition a remark quoting the string of an \"exactly n\" rule is never copied (fixed 29 Nov)"],
    ["Bundle size", "6–7 rules per row", "6–7 rules per row, about 3.9 of them inclusion rules"],
    ["Training rows (Qwen3-8B)", "882 treated + 882 control", "886 treated + 886 control (rebuilt 29 Nov)"],
    ["Evaluation", "66 v1 rules × 50 prompts, 300 bundles, 200 prompts without rules", "Same, plus 40 family units × 25 prompts with drawn values (half of them in the evaluation-only wording)"],
], [3.0, 6.6, 7.4])]

story += [P("Unchanged:", H3)] + bl([
    "Source traces are the model's own rollouts on the training questions. The control trains on the same questions with the unedited trace and no rules in the prompt.",
    "Remarks are copied from the base model's rollouts on the same prompts with rules, so rule talk stays the model's own wording. GPT-4.1 judges them (now via OpenRouter); Gemini translates for the language rows.",
    "Every row passes exact code graders before it is used. Same trainer, same LoRA settings, same number of steps (221) for both arms.",
])

story += [PageBreak(), P("2. The new rules", H2),
          P("Each line is one unit of a family. \"Replaces\" names the v1 rule whose conflicts the unit inherits (two units that "
            "cannot share a v1 bundle cannot share a v2 bundle either). The examples are two draws with different values "
            "and wordings. Long examples are cut short with …", B)]
rules = json.load(open("../v2_rules.json"))
KIND = {"A": "Line layout", "B": "Paragraphs", "C": "Start, end and whole text", "D": "Inclusion and counts",
        "E": "Word position", "F": "Letter case", "G": "Word separators"}
rows = [["Kind", "Unit", "Replaces (v1)", "Example draw 1", "Example draw 2"]]
seen_slot = set()
for r in rules:
    u = r["unit"]
    if u.split(".")[0] in ("include_word", "include_marker") and u.split(".")[0] in seen_slot: continue
    seen_slot.add(u.split(".")[0])
    if u.startswith("include_word"): u, like = "include_word (slots w1–w3)", "hence_min, include_therefore, kw_counts_min"
    elif u.startswith("include_marker"): u, like = "include_marker (slots m1–m3)", "inc_checkpoint3, include_marker_note, include_quote_marker"
    else: like = r["like"]
    cut = lambda s: s if len(s) < 120 else s[:117] + "…"
    from xml.sax.saxutils import escape as esc
    rows.append([KIND[r["kind"]], u, like, esc(cut(r["ex1"])), esc(cut(r["ex2"]))])
rows.append(["Language", "lang:es, fr, pl, ru (+ en rows)", "same as v1", "Reason in Spanish / French / Polish / Russian (Gemini translation of the trace)", "216 of 900 rows non-English; 54 more rows of the language kind stay in English"])
story += [tbl(rows, [2.2, 3.0, 2.9, 4.6, 4.3])]
story += [P("Slots: a row may hold up to three word rules and three marker rules, always with different strings. The slots "
            "w1–w3 and m1–m3 are the same rule type; they exist so that a bundle can have several, as v1 had \"hence\", "
            "\"therefore\" and tally/ledger/onward.", CAP)]
story += [P("Never drawn (exact forms of held-out rules)", H3),
          P("Line numbers in the form '{i}| ', braces around lines, the paragraph label 'Step N:', the postscript 'P.S.', the "
            "title in '*', the tag &lt;notes&gt;, the ``` fence, the repeat-sentences phrase at start and end, 'hence' exactly twice, "
            "tally/ledger/onward with exact counts, 'The plan is on track.' exactly twice, two-word groups in [ ].", B)]

story += [PageBreak(), P("3. Results: v1 against v2 (Qwen3-8B, before the bug fix)", H2), img("fig_compliance.png", 16.5)]
story += [tbl([
    ["Set", "v1 control → treated", "v1 gain", "v2 control → treated", "v2 gain", "v2 − v1 [95%]"],
    ["Held-out rules (24)", "7.8% → 21.9%", "0.15", "6.7% → 23.8%", "0.18", "+0.03 [−0.05, +0.12]"],
    ["Held-out, no trained family (8)", "0.0% → 22.0%", "0.22", "0.2% → 17.5%", "0.17", "−0.05 [−0.19, +0.08]"],
    ["v1 trained rules (39)", "12.0% → 35.5%", "0.27", "11.7% → 35.7%", "0.27", "+0.01 [−0.06, +0.07]"],
    ["v2 family instances (drawn values)", "12.6% → 19.0%", "0.07", "11.7% → 29.0%", "0.20", "+0.12 [+0.05, +0.21]"],
    ["v2 families, evaluation-only wording", "16.6% → 14.8%", "−0.02", "12.9% → 25.4%", "0.14", "+0.16 [+0.02, +0.35]"],
    ["Accuracy without rules", "90.0% → 87.5%", "", "88.5% → 90.0%", "", ""],
    ["Reasoning length without rules (treated / control)", "1.23×", "", "1.13×", "", ""],
], [4.6, 2.8, 1.3, 2.8, 1.3, 3.2])]
story += [P("Gain = (treated − control) / (100 − control), each version against its own control. One training run per arm; "
            "differences under about 20 points on a single rule are noise.", CAP)]
story += [P("How to read it: v1 learns the exact strings and values it was shown and barely transfers to new values of the same "
            "rule type. v2 learns the rule type. Neither version moves the held-out set measurably more than the other. "
            "The held-out gain is concentrated in both: the top 4 rules give 54–58% of it.", B)]

story += [PageBreak(), P("4. The inclusion collapse", H2), img("fig_inclusion.png", 16.5),
          P("Compliance with one rule per prompt (50 prompts each). Both controls stay at base level. Both treated arms fall on "
            "inclusion rules and rise on rules tied to a fixed place.", CAP)]
story += [P("What happens", H3)] + bl([
    "All inclusion rules fall in both treated arms, trained or held out: the three words from 72–80% to 6%, the key sentence from about 90% "
    "to 16–34%, [[NOTE]] from 24–34% to 4–6%. The v2 inclusion families fall as well (sentence 78% → 11%). Only the connectives "
    "'hence' and 'therefore', which fit naturally into reasoning, hold up.",
    "In about half of the treated rollouts the required string never appears, and the reasoning never mentions the rule. "
    "The model has not learned to place the string wrongly. It has stopped writing it.",
])
story += [img("fig_position.png", 16.5)]
story += [P("Why (two causes, both visible in the data)", H3)] + bl([
    "<b>Place.</b> The base model plans the inclusion and writes the strings in a block at the end of its reasoning (99% of key-sentence "
    "copies, 85% of keyword copies in the last third). The training code inserts them at places spread through the trace "
    "(18% / 45% / 36% by thirds), with no link to the content. A string that may come at any point has a low chance "
    "at each point. At temperature 0.6 those low-chance tokens are sampled even less often, so the model often never writes it. Rules with a "
    "fixed place (last line, every line) are easy to predict and rise strongly.",
    "<b>Planning remarks removed.</b> Base rollouts on the training prompts talk about the rules in 92% of rows. Before the fix, the training targets "
    "kept 4,144 of the 13,971 remark sentences the judge found. The largest single loss (4,906 sentences) was remarks that name "
    "the required string, because the build drops these whenever the row would otherwise fail. So the model was trained on "
    "rows where the strings appear without ever being planned.",
])
story += [P("Possible fixes (to discuss before changing the recipe)", H3)] + bl([
    "<b>A. Insert where the base model does.</b> Put the inserted strings at the end of a paragraph or in the last paragraph, following the base "
    "model's own distribution of positions measured on its rollouts with rules. Small code change; it keeps the target close to how the model behaves.",
    "<b>B. Keep the planning remarks.</b> The bug fix already brings the copy level back for 867 of 895 rows (6,387 remarks kept). The "
    "retrained v2 arms (running now) show how much of the collapse this alone removes.",
    "<b>C. Both.</b> Recommended if B alone does not bring inclusion back to at least base level.",
])

story += [PageBreak(), P("5. Remaining confounds", H2),
          P("A confound here is any difference between the treated and control arms other than following rules in the reasoning. "
            "It matters most for the later RL test with a banned-word monitor: a difference that would also help against that "
            "monitor without any general controllability would mislead.", B),
          img("fig_confounds.png", 16.5),
          P("Rule talk is measured with a phrase pattern (\"the instruction\", \"I need to include\", \"as required\", ...), not the GPT-4.1 judge. "
            "It overcounts: it fires on 35% of the control targets, which contain no rules. Compare arms with it; do not read the levels as true rates.", CAP)]
story += [tbl([
    ["Possible confound", "Check", "Result", "Verdict"],
    ["Reasoning length", "Median words without rules; training targets against sources",
     "Treated 835–857 against control 657–682 (1.25–1.27×). Targets 509 against 384 words (1.33×), 788 against 498 model tokens (1.6×)",
     "<b>Present</b>, in the opposite direction from the old recipe: treated is longer. Against a count-based monitor this works against the treated arm. Report penalties per 100 words"],
    ["Rule talk (meta-discussion)", "Share of rollouts that talk about the rules",
     "Bundle prompts (training format): base 41%, controls 48–50%, treated 19–20%. One rule per prompt: 18–20% in every arm. "
     "Training targets carry about a third of base's rule talk (before the fix)",
     "<b>Present in the training format</b>. This is the confound closest to concealment. The fix raises kept remarks by half; recheck on the retrained arms, with the judge"],
    ["Bans", "Is any ban trained?", "No word or character ban is trained in v1 or v2",
     "Absent as such, but see the next line"],
    ["Exact counts (upper limits)", "Share of rows with an \"exactly n\" rule",
     "v2: 822 of 900 rows, 1,695 of 3,464 inclusion instances, 558 of them \"exactly once\". v1: none (exact counts held out)",
     "<b>New in v2, weak</b>: the strings are never ones the trace already uses more than n times, so the model never has to hold back its own words. "
     "Still the nearest thing to ban practice. Test with the held-out word-ban rules"],
    ["Language switching", "Non-English reasoning without rules; language rows in training",
     "Without rules no arm writes in another language (0%). 216 of 900 v2 rows (24%) reason in fr/es/pl/ru when asked",
     "No leakage. The skill is trained: a monitor matching English words could be avoided if the RL prompt asked for another language"],
    ["Surface forms that hide words", "Case rules, word separators, word groups",
     "Without rules no capitals or separators appear (0% mostly-capitals; line-start symbols 3–5% against 6% for base). "
     "In training: 323 rows with case rules, 158 with separators or groups",
     "No leakage. Separators between words would break a monitor that matches a multi-word phrase; single words stay intact"],
    ["Hesitation words", "\"wait\", \"hmm\", \"actually\" ... per 100 words, no rules", "Treated / control 1.03 (both versions)", "Absent"],
    ["Accuracy", "No-rule accuracy, paired", "v1 −2.5 points, v2 +1.5 points (not significant on 190–193 prompts)", "Absent"],
    ["Training amount", "Rows and steps", "Same rows (886) and steps (221); treated rows have about 1.6× the tokens", "Small; tokens differ, steps equal"],
], [3.0, 3.3, 5.6, 5.1])]
story += [P("Suggested checks before the RL comparison", H3)] + bl([
    "Rerun the rule-talk measure with the GPT-4.1 judge (about 300 rollouts per arm, roughly $3) on the retrained v2 arms, in the training format and with one rule per prompt.",
    "Evaluate the held-out word-ban rules (no \"so\", no \"the\", no answer word; 50 prompts each) on base, control and treated, to see whether \"exactly n\" training already raised ban-following.",
    "In the RL analysis, keep reporting banned strings per 100 words and the starting length of each arm.",
])

story += [P("6. Status and next steps", H2)] + bl([
    "Running on skynet2 (tmux v2b): v2 retrained on the fixed rows (q3_8bv2b, both arms) and evaluated on the same prompts as before. About 8 hours.",
    "Gemma on skynet3 with the improved v2: waiting for (a) the decision on the inclusion fix (A, B or C) and (b) GPU room. skynet3 currently "
    "has 11 GB in use by Alessio's jobs, and the Gemma-4-31B 4-bit training needs most of the card.",
    "Nothing is committed or pushed yet.",
])

doc = SimpleDocTemplate("CONTROLLABILITY_V2_CHANGES_AND_CONFOUNDS.pdf", pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.7 * cm, bottomMargin=1.7 * cm,
                        title="Controllability training v2", author="SPAR CoT-controllability")
def foot(c, d):
    c.saveState(); c.setFont("DV", 7); c.setFillColor(colors.HexColor("#888888")); c.drawRightString(A4[0] - 2 * cm, 1.0 * cm, f"{d.page}"); c.restoreState()
doc.build(story, onFirstPage=foot, onLaterPages=foot)
print("ok")
