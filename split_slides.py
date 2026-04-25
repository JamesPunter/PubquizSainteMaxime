from __future__ import annotations

"""
Build three standalone HTML files from main.html for Canva / separate embeds:

  slides-1-5.html   — title, rules, team slot, teams grid, prizes
  slides-wheel.html — four “draai het rad” slides
  slides-outro.html — merci / thank-you

Removes the precompiled duplicate App bundle so only the Babel block mounts React
(avoid maintaining two copies of the same logic).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MAIN = ROOT / "main.html"

MARK_BABEL_START = '<script type="text/babel" data-html-import-id="html-import-4">'
MARK_BABEL_END = '</script>\n\n\n<script src="/_sdk/editing_sdk.js"'

COMPILED_ROOT_RENDER = (
    'ReactDOM.createRoot(document.getElementById("root")).render(/*#__PURE__*/React.createElement(App, null));'
)


def strip_compiled_duplicate_app(html: str) -> str:
    """Remove the first (precompiled) slide App script; keep Babel as single source of truth."""
    r0 = html.find(COMPILED_ROOT_RENDER)
    if r0 == -1:
        raise SystemExit("Could not find compiled ReactDOM.createRoot(App) call")
    # Only strip the pre-babel duplicate (first occurrence before html-import-4)
    babel_at = html.find(MARK_BABEL_START)
    if babel_at == -1 or r0 > babel_at:
        raise SystemExit("Unexpected: compiled render not before Babel block")

    close = html.find("</script>", r0)
    if close == -1:
        raise SystemExit("Could not find closing </script> after compiled render")
    close += len("</script>")
    # Drop leading newline if present so we do not leave double blanks
    while close < len(html) and html[close] in "\r\n":
        close += 1
    open_tag = html.rfind('<script>', 0, r0)
    if open_tag == -1:
        open_tag = html.rfind('<script ', 0, r0)
    if open_tag == -1:
        raise SystemExit("Could not find opening <script> for compiled app bundle")
    return html[:open_tag] + html[close:]


def extract_babel_inner(html: str) -> tuple[str, int, int]:
    a = html.index(MARK_BABEL_START) + len(MARK_BABEL_START)
    b = html.index(MARK_BABEL_END)
    return html[a:b], a, b


def babel_preamble_through_tweaks(full_babel: str) -> str:
    """TWEAKS + blank lines before first slide; required by App() (useTweaks(TWEAKS))."""
    idx_title = full_babel.index("/* ——— Title Slide ——— */")
    return full_babel[:idx_title].rstrip()


def build_babel_intro(full_babel: str) -> str:
    idx_spin = full_babel.index("/* ——— Spin the Wheel Slide ——— */")
    idx_app = full_babel.index("/* ——— App ——— */")
    core = full_babel[:idx_spin].rstrip()
    app = full_babel[idx_app:].rstrip()
    # Drop wheel + final from deck-stage in App
    app = app.replace(
        "        <PrizesSlide />\n        {wheelSlides}\n        <FinalSlide />",
        "        <PrizesSlide />",
        1,
    )
    app = app.replace(
        "  const wheelSlides = [1, 2, 3, 4].map((n) => (\n    <WheelSlide key={`wheel${n}`} n={n} />\n  ));\n\n",
        "",
        1,
    )
    return core + "\n\n" + app


def build_babel_wheel(full_babel: str) -> str:
    preamble = babel_preamble_through_tweaks(full_babel)
    idx_spin = full_babel.index("/* ——— Spin the Wheel Slide ——— */")
    idx_final = full_babel.index("/* ——— Final Slide ——— */")
    idx_app = full_babel.index("/* ——— App ——— */")
    core = full_babel[idx_spin:idx_final].rstrip()
    app = full_babel[idx_app:].rstrip()
    app = app.replace(
        """      <deck-stage>
        <TitleSlide />
        <RulesSlide />
        <TeamSelectionSlide phase={slotPhase} setPhase={setSlotPhase} teams={teams} setTeams={setTeams} />
        <TeamsSlide teams={teams} />
        <PrizesSlide />
        {wheelSlides}
        <FinalSlide />
      </deck-stage>""",
        """      <deck-stage>
        {wheelSlides}
      </deck-stage>""",
        1,
    )
    app = app.replace(
        "  const [slotPhase, setSlotPhase] = React.useState(\"idle\");\n  const [teams, setTeams] = React.useState(null);\n\n",
        "",
        1,
    )
    return preamble + "\n\n" + core + "\n\n" + app


def build_babel_outro(full_babel: str) -> str:
    preamble = babel_preamble_through_tweaks(full_babel)
    idx_final = full_babel.index("/* ——— Final Slide ——— */")
    idx_app = full_babel.index("/* ——— App ——— */")
    core = full_babel[idx_final:idx_app].rstrip()
    app = full_babel[idx_app:].rstrip()
    app = app.replace(
        """      <deck-stage>
        <TitleSlide />
        <RulesSlide />
        <TeamSelectionSlide phase={slotPhase} setPhase={setSlotPhase} teams={teams} setTeams={setTeams} />
        <TeamsSlide teams={teams} />
        <PrizesSlide />
        {wheelSlides}
        <FinalSlide />
      </deck-stage>""",
        """      <deck-stage>
        <FinalSlide />
      </deck-stage>""",
        1,
    )
    app = app.replace(
        "  const [slotPhase, setSlotPhase] = React.useState(\"idle\");\n  const [teams, setTeams] = React.useState(null);\n\n",
        "",
        1,
    )
    app = app.replace(
        "  const wheelSlides = [1, 2, 3, 4].map((n) => (\n    <WheelSlide key={`wheel${n}`} n={n} />\n  ));\n\n",
        "",
        1,
    )
    return preamble + "\n\n" + core + "\n\n" + app


def splice_babel(html: str, new_inner: str) -> str:
    _, a, b = extract_babel_inner(html)
    return html[:a] + "\n\n\n" + new_inner + "\n" + html[b:]


def set_title(html: str, title: str) -> str:
    old = "<title>Poemols1 &amp; friends pubquiz — Frankrijk editie</title>"
    if old not in html:
        raise SystemExit("Expected <title> not found — update split_slides.py")
    return html.replace(old, f"<title>{title}</title>", 1)


def main() -> None:
    raw = MAIN.read_text(encoding="utf-8", errors="strict")
    base = strip_compiled_duplicate_app(raw)
    full_babel, _, _ = extract_babel_inner(base)

    intro = set_title(splice_babel(base, build_babel_intro(full_babel)), "Pubquiz — slides 1–5")
    wheel = set_title(splice_babel(base, build_babel_wheel(full_babel)), "Pubquiz — draai het rad")
    outro = set_title(splice_babel(base, build_babel_outro(full_babel)), "Pubquiz — merci")

    (ROOT / "slides-1-5.html").write_text(intro, encoding="utf-8")
    (ROOT / "slides-wheel.html").write_text(wheel, encoding="utf-8")
    (ROOT / "slides-outro.html").write_text(outro, encoding="utf-8")
    print("Wrote slides-1-5.html, slides-wheel.html, slides-outro.html")
    print("Removed duplicate precompiled App bundle from each (Babel-only mount).")


if __name__ == "__main__":
    main()
