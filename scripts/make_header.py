#!/usr/bin/env python3
"""Builds the animated terminal header for the profile README.

To change it, edit the text or timing below, then run from anywhere:

    python3 scripts/make_header.py

It rewrites assets/terminal-dark.svg and assets/terminal-light.svg, and updates
the header's alt text in README.md. Needs only Python 3, no packages.
"""
import re
import sys
import unicodedata
from html import escape
from pathlib import Path

# ---------------------------------------------------------------- edit here

QUESTION = "what does Ahnaf Tanjid do?"

# (call, answer, circle once the line is done)
LINES = [
    ("day_job()", "backend and ai/ml, mostly python", "green"),
    ("at_night()", "the side project beside the side projects", "amber"),
    ("build()", "tools, retrieval, training pipelines", "green"),
    ("write()", "medium posts about the latest rabbit hole", "green"),
    ("debate()", "design choices, an old university habit", "green"),
]

CLOSING = "want to know which pizza he likes most? 🍕"

# seconds
WAIT_BEFORE_TYPING = 0.9
TYPE_PER_CHAR = 0.065      # the question, at human speed
PAUSE_AFTER_QUESTION = 0.6
STREAM_PER_CHAR = 0.009    # the answers
PAUSE_BETWEEN_LINES = 0.12
HOLD = 10                  # time to read before it starts again

# ------------------------------------------------------------------- layout

ROOT = Path(__file__).resolve().parent.parent
WIDTH, FONT, CHAR = 800, 22, 13.25
LEFT, INDENT, RIGHT = 32, 58, 776
COL = 12                   # answers start this many characters after the call
ROW = 36

THEMES = {
    "dark": dict(bg="#0d1117", bar="#151b23", fg="#f0f6fc", muted="#9198a1",
                 line="#3d444d", amber="#d29922", green="#3fb950"),
    "light": dict(bg="#ffffff", bar="#f6f8fa", fg="#1f2328", muted="#59636e",
                  line="#d1d9e0", amber="#9a6700", green="#1a7f37"),
}


def cols(text):
    """Width in terminal columns: an emoji takes two."""
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in text)


def check_lengths():
    problems = []

    def check(text, limit):
        if cols(text) > limit:
            problems.append(f'  "{text}" is {cols(text)} characters, the limit is {limit}')

    check(QUESTION, int((RIGHT - INDENT) / CHAR))
    check(CLOSING, int((RIGHT - LEFT) / CHAR))
    for call, answer, circle in LINES:
        check(call, COL - 1)
        check(answer, int((RIGHT - INDENT) / CHAR) - COL)
        if circle not in ("green", "amber"):
            problems.append(f'  {call}: the circle must be "green" or "amber"')
    if problems:
        sys.exit("Nothing written. Fix these first:\n" + "\n".join(problems))


def timeline():
    """Start and end second of every typed line, the end of typing, and the loop length."""
    start = WAIT_BEFORE_TYPING
    question = (start, start + cols(QUESTION) * TYPE_PER_CHAR)
    now = question[1] + PAUSE_AFTER_QUESTION
    answers = []
    for _, answer, _ in LINES:
        end = now + (COL + cols(answer)) * STREAM_PER_CHAR
        answers.append((now, end))
        now = end + PAUSE_BETWEEN_LINES
    now += 0.2
    closing = (now, now + cols(CLOSING) * STREAM_PER_CHAR)
    done = closing[1] + 0.25
    return question, answers, closing, done, round(done + HOLD, 1)


def render(c, description):
    question, answers, closing, done, loop = timeline()
    css, body = [], []

    def at(seconds):
        return f"{seconds / loop * 100:.3f}%"

    def text(x, y, content, colour):
        body.append(f'<text x="{x}" y="{y}" textLength="{cols(content) * CHAR}" '
                    f'fill="{colour}">{escape(content)}</text>')

    def typed(name, x, y, chars, start, end, cursor_from, cursor_to):
        """Cover the text, then uncover it one character at a time behind a cursor."""
        w = chars * CHAR
        step = f"animation-timing-function:steps({chars},end)"
        first = "0%{opacity:1}" if cursor_from == 0 else f"0%{{opacity:0}}{at(cursor_from)}{{opacity:1}}"
        css.extend([
            f"@keyframes cover-{name}{{0%{{transform:scaleX(1)}}{at(start)}{{transform:scaleX(1);{step}}}"
            f"{at(end)},100%{{transform:scaleX(0)}}}}",
            f"@keyframes move-{name}{{0%{{transform:translateX(0)}}{at(start)}{{transform:translateX(0);{step}}}"
            f"{at(end)},100%{{transform:translateX({w}px)}}}}",
            f"@keyframes show-{name}{{{first}{at(cursor_to)},100%{{opacity:0}}}}",
        ])
        body.append(f'<rect class="a cover" x="{x - 1}" y="{y - 20}" width="{w + 2}" height="28" fill="{c["bg"]}" '
                    f'style="animation-name:cover-{name};transform-origin:{x + w + 1}px 0"/>')
        body.append(f'<g class="a cursor" style="animation-name:show-{name}"><rect class="a" x="{x + 1}" y="{y - 18}" '
                    f'width="11" height="23" fill="{c["fg"]}" style="animation-name:move-{name}"/></g>')

    y = 94
    text(INDENT, y, QUESTION, c["fg"])
    typed("q", INDENT, y, cols(QUESTION), *question, 0, question[1] + 0.45)

    y += 48 - ROW
    for i, ((call, answer, circle), (start, end)) in enumerate(zip(LINES, answers), 1):
        y += ROW
        css.append(f"@keyframes dot-{i}{{0%{{opacity:0}}{at(start - 0.05)},100%{{opacity:1}}}}")
        body.append(f'<circle class="a" cx="38" cy="{y - 7}" r="6" fill="{c["amber"]}" style="animation-name:dot-{i}"/>')
        if circle == "green":
            css.append(f"@keyframes done-{i}{{0%{{opacity:0}}{at(end)},100%{{opacity:1}}}}")
            body.append(f'<circle class="a" cx="38" cy="{y - 7}" r="6.4" fill="{c["green"]}" style="animation-name:done-{i}"/>')
        text(INDENT, y, call, c["muted"])
        text(INDENT + COL * CHAR, y, answer, c["fg"])
        typed(i, INDENT, y, COL + cols(answer), start, end, start, end)

    y += 48
    text(LEFT, y, CLOSING, c["fg"])
    typed("c", LEFT, y, cols(CLOSING), *closing, *closing)

    # the waiting prompt, with a cursor that blinks until the loop restarts
    y += 38
    blink, now, on = ["0%{opacity:0}"], done, 1
    while now < loop - 0.7:
        blink.append(f"{at(now)}{{opacity:{on}}}")
        now, on = now + 0.55, 1 - on
    css.append(f"@keyframes prompt{{0%{{opacity:0}}{at(done)},100%{{opacity:1}}}}")
    css.append("@keyframes blink{" + "".join(blink) + "100%{opacity:1}}")
    css.append(f"@keyframes clear{{0%,{at(loop - 0.7)}{{opacity:1;animation-timing-function:linear}}"
               f"{at(loop - 0.3)},100%{{opacity:0}}}}")
    body.append(f'<text class="a" x="{LEFT}" y="{y}" fill="{c["muted"]}" style="animation-name:prompt">&gt;</text>'
                f'<rect class="a" x="59" y="{y - 18}" width="11" height="23" fill="{c["fg"]}" style="animation-name:blink"/>')

    height = y + 24
    buttons = "".join(f'<circle cx="{x}" cy="22" r="6" fill="{c["line"]}"/>' for x in (32, 52, 72))
    newline = "\n"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" role="img" aria-labelledby="t d">
<title id="t">{escape(QUESTION)}</title>
<desc id="d">{escape(description)}</desc>
<style>
text{{font-family:ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,"Liberation Mono",monospace;font-size:{FONT}px;white-space:pre}}
.a{{animation-duration:{loop}s;animation-iteration-count:infinite;animation-timing-function:step-end}}
.cover{{transform:scaleX(0)}}
.cursor{{opacity:0}}
{newline.join(css)}
@media (prefers-reduced-motion:reduce){{.a{{animation:none!important}}}}
</style>
<clipPath id="c"><rect x="1" y="1" width="{WIDTH - 2}" height="{height - 2}" rx="10"/></clipPath>
<g clip-path="url(#c)"><rect width="{WIDTH}" height="{height}" fill="{c["bg"]}"/><rect width="{WIDTH}" height="44" fill="{c["bar"]}"/><path d="M0 44H{WIDTH}" stroke="{c["line"]}"/></g>
<rect x="1" y="1" width="{WIDTH - 2}" height="{height - 2}" rx="10" fill="none" stroke="{c["line"]}" stroke-width="1.5"/>
{buttons}
<text x="{LEFT}" y="94" fill="{c["muted"]}">&gt;</text>
<g class="a" style="animation-name:clear">
{newline.join(body)}
</g>
</svg>
'''


def main():
    check_lengths()
    answers = " ".join(f"{call.removesuffix('()').replace('_', ' ')}: {answer}." for call, answer, _ in LINES)
    description = f"Terminal session. {QUESTION} {answers} {CLOSING}"

    readme = ROOT / "README.md"
    updated, found = re.subn(r'alt="Terminal session\.[^"]*"',
                             lambda _: f'alt="{escape(description)}"', readme.read_text(encoding="utf-8"))
    if found != 1:
        sys.exit("Nothing written. Could not find the header's alt text in README.md.")

    for theme, colours in THEMES.items():
        (ROOT / "assets" / f"terminal-{theme}.svg").write_text(render(colours, description), encoding="utf-8")
    readme.write_text(updated, encoding="utf-8")
    *_, done, loop = timeline()
    print(f"Header written: {done:.1f}s to type out, {HOLD}s to read, {loop}s in all.")


if __name__ == "__main__":
    main()
