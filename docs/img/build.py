"""Draws the README diagrams. `python docs/img/build.py` writes the .svg files next to it.

Each comes in a light and a dark version, picked by <picture> in the README.
"""

from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).parent
FONT = "ui-sans-serif, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
THEMES = {
    "light": dict(bg="#ffffff", ink="#16202b", soft="#5b6875", line="#c3ccd5", fill="#f4f6f8",
                  blue="#1d63b8", bluebg="#e8f0fa", green="#0b7a4b", greenbg="#e4f4ec",
                  red="#b3392f", redbg="#fbeae8", amber="#8f5f00", amberbg="#fbf1dc"),
    "dark": dict(bg="#0f151c", ink="#e8edf2", soft="#9aa7b4", line="#3a4653", fill="#19222c",
                 blue="#7db4f5", bluebg="#16283d", green="#5fcf9b", greenbg="#12301f",
                 red="#f0958b", redbg="#3a1c1a", amber="#e5b968", amberbg="#33270f"),
}  # fmt: skip


class Draw:
    def __init__(self, w, h, title, t):
        self.t, self.w = t, w
        self.out = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(title)}">',
            "<defs>",
            *(
                f'<marker id="{c}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{t[c]}"/></marker>'
                for c in ("soft", "blue", "red", "green")
            ),
            f'</defs><rect width="{w}" height="{h}" rx="10" fill="{t["bg"]}"/>',
        ]

    def text(self, x, y, s, size=14, color="ink", weight=400, anchor="start", mono=False):
        self.out.append(
            f'<text x="{x}" y="{y}" font-family="{MONO if mono else FONT}" font-size="{size}" '
            f'font-weight="{weight}" fill="{self.t[color]}" text-anchor="{anchor}">{escape(s)}</text>'
        )

    def box(self, x, y, w, h, fill="fill", stroke="line", r=6, dash="", width=1.2):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.out.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{self.t[fill]}" '
            f'stroke="{self.t[stroke]}" stroke-width="{width}"{d}/>'
        )

    def path(self, d, color="soft", width=1.6, arrow=True, dash=""):
        a = f' marker-end="url(#{color})"' if arrow else ""
        s = f' stroke-dasharray="{dash}"' if dash else ""
        self.out.append(
            f'<path d="{d}" fill="none" stroke="{self.t[color]}" stroke-width="{width}"{a}{s}/>'
        )

    def card(self, x, y, w, h, head, lines, fill="fill", stroke="line", color="ink"):
        self.box(x, y, w, h, fill, stroke)
        self.text(x + 16, y + 27, head, 15, color, 650)
        for i, line in enumerate(lines):
            self.text(x + 16, y + 49 + 19 * i, line, 13, "soft")

    def save(self, name):
        (HERE / name).write_text("\n".join([*self.out, "</svg>"]) + "\n")


def how(t):
    d = Draw(960, 392, "One trial: a fresh world, your agents, then three kinds of check", t)
    d.card(24, 96, 176, 112, "Task", ["a goal", "a way to build a world", "a budget"])
    d.box(252, 32, 326, 240, "bg", "line", dash="5 4")
    d.text(268, 57, "one trial, repeated", 12.5, "soft")
    d.card(
        276,
        76,
        278,
        76,
        "Your agents",
        ["one, a team or a swarm; any framework"],
        "bluebg",
        "blue",
        "blue",
    )
    d.card(276, 192, 130, 60, "World", ["fresh each time"])
    d.card(424, 192, 130, 60, "Trace", ["a tree of spans"])
    d.path("M200 152 H250")
    d.path("M341 152 V190")
    d.path("M489 152 V190")
    d.text(349, 176, "act on", 12, "soft")
    d.text(497, 176, "recorded as", 12, "soft")
    checks = [
        ("Outcome", "Is the world right afterwards?", "all must hold", "green"),
        ("Rules", "Did anything break a hard limit?", "one break fails", "red"),
        ("Milestones", "How far did it get?", "never decides", "amber"),
    ]
    for i, (head, ask, effect, color) in enumerate(checks):
        y = 32 + i * 82
        d.box(640, y, 296, 70, color + "bg", color)
        d.text(656, y + 28, head, 15, color, 650)
        d.text(920, y + 28, effect, 12, color, 500, "end")
        d.text(656, y + 51, ask, 13, "ink")
    d.path("M578 152 H638")
    d.text(608, 143, "graded", 12, "soft", anchor="middle")
    d.path("M788 266 V291 H334", arrow=False)
    for x in (334, 507, 680, 853):
        d.path(f"M{x} 291 V314")
    d.path("M788 291 H853", arrow=False)
    states = [("pass", "green"), ("fail", "red"), ("undecided", "amber"), ("invalid", "soft")]
    notes = ["reached, cleanly", "agent's fault", "a check can't tell", "harness's fault"]
    for i, ((name, color), note) in enumerate(zip(states, notes, strict=True)):
        x = 252 + i * 173
        d.box(x, 316, 165, 52, "bg", color if color != "soft" else "line")
        d.text(x + 14, 338, name, 14, color, 650)
        d.text(x + 14, 356, note, 12, "soft")
    d.text(24, 338, "Every trial ends in", 14, "ink", 600)
    d.text(24, 357, "exactly one of these", 14, "ink", 600)
    return d


def levels(t):
    d = Draw(
        960, 420, "A swarm run on a timeline, with the critical path and one agent in focus", t
    )
    d.text(24, 36, "One swarm run, as a trace", 15, "ink", 650)
    d.text(24, 57, "Each row is an agent. Each block is a model or tool call.", 13, "soft")
    left, unit = 150, 50
    d.box(16, 162, 760, 44, "bluebg", "blue", dash="5 4")

    def row(y, name, blocks, critical):
        d.text(28, y + 19, name, 13, "ink", 500, mono=True)
        first, last = blocks[0][0], sum(blocks[-1])
        d.path(f"M{left + first * unit} {y + 14} H{left + last * unit}", "line", 1.2, arrow=False)
        for start, length in blocks:
            on = (start, length) in critical
            d.box(
                left + start * unit + 2,
                y + 3,
                length * unit - 4,
                22,
                "blue" if on else "fill",
                "blue" if on else "line",
                3,
            )

    row(78, "lead", [(0, 1), (1, 1), (10, 1), (11, 1)], {(0, 1), (1, 1), (10, 1), (11, 1)})
    row(124, "worker", [(2, 1), (3, 1), (4, 1), (5, 1)], set())
    row(
        170,
        "worker",
        [(2, 1), (3, 1), (4, 1), (5, 1), (6, 1), (7, 1), (8, 1), (9, 1)],
        {(i, 1) for i in range(2, 10)},
    )
    row(216, "worker", [(2, 1), (3, 1), (4, 1), (5, 1), (6, 1)], set())
    d.path(f"M{left + 2 * unit} 106 V240", "line", 1.2, arrow=False, dash="3 3")
    d.path(f"M{left + 10 * unit} 106 V240", "line", 1.2, arrow=False, dash="3 3")
    d.text(left + 2 * unit + 6, 118, "delegates", 12, "soft")
    d.text(left + 10 * unit + 6, 146, "merges", 12, "soft")
    d.path("M776 184 H796 V150 H812", "blue")
    d.text(816, 139, 'each("worker",', 12.5, "blue", 500, mono=True)
    d.text(816, 156, "     check)", 12.5, "blue", 500, mono=True)
    d.text(816, 176, "sees only this:", 12, "soft")
    d.text(816, 192, "brief, work, answer", 12, "soft")
    d.box(24, 264, 16, 14, "blue", "blue", 3)
    d.text(48, 276, "critical path: 12 steps", 13, "ink", 500)
    d.box(224, 264, 16, 14, "fill", "line", 3)
    d.text(248, 276, "other work: 9 steps", 13, "ink", 500)
    d.text(
        420,
        276,
        "parallelism 21 / 12 = 1.75. More workers do not help unless this chain gets shorter.",
        12.5,
        "soft",
    )
    d.path("M24 298 H936", "line", 1, arrow=False)
    cols = [
        ("Tool agent", ["one row"], ["outcome, requires,", "never"]),
        ("Team", ["fixed rows"], ["each(role, check)"]),
        ("Orchestrator", ["rows chosen by a lead"], ['each("lead", judge),', "transitions"]),
        ("Swarm", ["many rows at once"], ["within(critical_steps),", "compare"]),
        ("Autonomous", ["one very long row"], ["Budget, no_cheating,", "diagnose"]),
    ]
    for i, (name, shape, use) in enumerate(cols):
        x = 24 + i * 186
        d.text(x, 326, name, 14, "ink", 650)
        d.text(x, 346, shape[0], 12.5, "soft")
        for j, u in enumerate(use):
            d.text(x, 372 + 18 * j, u, 11.5, "blue", mono=True)
    return d


def loop(t):
    d = Draw(
        960,
        292,
        "The loop: validate the tasks, run, diagnose failures, change one thing, compare",
        t,
    )
    steps = [
        ("validate", ["Doing nothing fails.", "The reference passes."], "Are the tasks sound?"),
        ("evaluate", ["Many trials, each in", "a fresh world."], "How often does it work?"),
        ("diagnose", ["First wrong step, then", "read the trace."], "Whose fault is it?"),
        ("compare", ["Before and after, with", "an interval and a cost."], "Did the change help?"),
    ]
    for i, (name, lines, ask) in enumerate(steps):
        x = 24 + i * 236
        d.text(x + 2, 86, ask, 13, "ink", 600)
        d.box(x, 100, 204, 86, "bluebg", "blue")
        d.text(x + 16, 126, name, 15, "blue", 600, mono=True)
        for j, line in enumerate(lines):
            d.text(x + 16, 148 + 19 * j, line, 13, "soft")
        if i < 3:
            d.path(f"M{x + 206} 143 H{x + 234}")
    d.path("M912 100 V44 H446 V98", "green")
    d.text(679, 34, "fix the agent, run again", 13, "green", 600, "middle")
    d.path("M598 186 V224 H126 V188", "red")
    d.text(362, 246, "fix the eval, when the eval was wrong", 13, "red", 600, "middle")
    d.text(640, 226, "calibrate", 13, "ink", 600, mono=True)
    d.text(722, 226, "checks each judge against", 13, "soft")
    d.text(640, 246, "known labels before its verdicts count.", 13, "soft")
    return d


for name, draw in {"how-it-works": how, "one-trace": levels, "loop": loop}.items():
    for theme, tokens in THEMES.items():
        draw(tokens).save(f"{name}-{theme}.svg")
