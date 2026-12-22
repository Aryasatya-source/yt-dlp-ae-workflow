"""Hermes-inspired visual palette, Rich theme, and Questionary styling."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass

from questionary import Style as QStyle
from rich.console import Console
from rich.rule import Rule
from rich.text import Text
from rich.theme import Theme

# Calm amber/gold Hermes-like terminal palette
ACCENT = "#F5B700"
ACCENT_SOFT = "#FFD166"
TEXT = "#E6EDF3"
MUTED = "#8B949E"
SUCCESS = "#3FB950"
WARNING = "#D29922"
ERROR = "#F85149"
INFO = "#58A6FF"

RICH_THEME = Theme(
    {
        "accent": f"bold {ACCENT}",
        "accent.soft": ACCENT_SOFT,
        "text": TEXT,
        "muted": MUTED,
        "success": f"bold {SUCCESS}",
        "warning": f"bold {WARNING}",
        "error": f"bold {ERROR}",
        "info": INFO,
    }
)


@dataclass(frozen=True)
class Glyphs:
    rule: str
    pointer: str
    ok: str
    fail: str
    warn: str
    bullet: str
    arrow: str
    spinner: str


UNICODE_GLYPHS = Glyphs(
    rule="─",
    pointer="❯",
    ok="✓",
    fail="✗",
    warn="!",
    bullet="•",
    arrow="→",
    spinner="dots",
)

ASCII_GLYPHS = Glyphs(
    rule="-",
    pointer=">",
    ok="[OK]",
    fail="[ERR]",
    warn="[!]",
    bullet="|",
    arrow="->",
    spinner="line",
)


def supports_unicode(force_ascii: bool = False) -> bool:
    if force_ascii:
        return False
    enc = (getattr(sys.stdout, "encoding", "") or "").lower()
    if "utf" in enc:
        return True
    if os.environ.get("WT_SESSION") or os.environ.get("TERM_PROGRAM"):
        return True
    return False


def get_glyphs(force_ascii: bool = False) -> Glyphs:
    return UNICODE_GLYPHS if supports_unicode(force_ascii) else ASCII_GLYPHS


def make_console(force_ascii: bool = False) -> Console:
    return Console(theme=RICH_THEME, highlight=False, legacy_windows=force_ascii or None)


def make_prompt_style() -> QStyle:
    return QStyle(
        [
            ("qmark", f"fg:{ACCENT} bold"),
            ("question", f"fg:{TEXT} bold"),
            ("answer", f"fg:{ACCENT_SOFT} bold"),
            ("pointer", f"fg:{ACCENT} bold"),
            ("highlighted", f"fg:{ACCENT} bold"),
            ("selected", f"fg:{SUCCESS}"),
            ("separator", f"fg:{MUTED}"),
            ("instruction", f"fg:{MUTED}"),
            ("text", f"fg:{TEXT}"),
            ("disabled", f"fg:{MUTED} italic"),
        ]
    )


def print_header(
    console: Console,
    version: str,
    status_line: str,
    glyphs: Glyphs,
) -> None:
    """Render a compact Hermes-style horizontal header without heavy box clutter."""
    console.print()
    console.print(Rule(characters=glyphs.rule, style=ACCENT))
    title = Text()
    title.append("  ytdl-ae", style=f"bold {ACCENT}")
    title.append(f"  v{version}", style=MUTED)
    title.append(f"  {glyphs.bullet}  ", style=MUTED)
    title.append(
        "YouTube · TikTok · Instagram" if glyphs is UNICODE_GLYPHS else "YouTube | TikTok | Instagram",
        style=TEXT,
    )
    console.print(title)
    console.print(f"  [muted]{status_line}[/muted]")
    console.print(Rule(characters=glyphs.rule, style=ACCENT))
    console.print()


ASCII_LOGO = """\
  ;:                                                   ;:
  COOF;                                            ;IOOC
   :ENNQOF1             ;IGEAAEGI;             1FOQNNA:
     ;OQNNNNDEC:     :FDQDAGGGEODQDG:     :CGHBNNNQO1
      1IIIGAHQBBDAF;CQNE; ;1     ;ENQI;IADBBBDAGIII1
      :IOHOAEGGEAHDQBBC   ENQOF1:  1BBQDHAEGGEAOHOI:
         CAOOOOOAAEHBH  : GNNNNNHC  ONHEAAOOOOOAI
           :CICIIFFEBBC   ENBHG1:  1BNEFFIICIC;
            ;IEEGFICFQNE; 11     ;GBBGCIFGEEI;
                     :GDQDEFFFGAHQQE;
                        ;IEAOAAEF1"""


def print_header(
    console: Console,
    version: str,
    status_line: str,
    glyphs: Glyphs,
) -> None:
    """Render a compact Hermes-style horizontal header without heavy box clutter."""
    console.print()
    console.print(Text(ASCII_LOGO, style=ACCENT))
    console.print(Rule(characters=glyphs.rule, style=ACCENT))
    title = Text()
    title.append("  ytdl-ae", style=f"bold {ACCENT}")
    title.append(f"  v{version}", style=MUTED)
    title.append(f"  {glyphs.bullet}  ", style=MUTED)
    title.append(
        "YouTube · TikTok · Instagram" if glyphs is UNICODE_GLYPHS else "YouTube | TikTok | Instagram",
        style=TEXT,
    )
    console.print(title)
    console.print(f"  [muted]{status_line}[/muted]")
    console.print(Rule(characters=glyphs.rule, style=ACCENT))
    console.print()