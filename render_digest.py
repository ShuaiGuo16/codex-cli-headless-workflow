"""Turn the structured Codex brief into a self-contained HTML timeline."""

import argparse
import html
import json
from pathlib import Path

import plotly.graph_objects as go
import plotly.io as pio


TIMELINE_DIV_ID = "digest-timeline"
EMPTY_MESSAGE = "No material developments were found for this window."

CATEGORY_ORDER = [
    "capacity",
    "power_grid",
    "cooling_water",
    "financing",
    "policy",
]

CATEGORY_LABELS = {
    "capacity": "Capacity",
    "power_grid": "Power & grid",
    "cooling_water": "Cooling & water",
    "financing": "Financing",
    "policy": "Policy",
}

CATEGORY_COLORS = {
    "capacity": "#2563EB",
    "power_grid": "#D97706",
    "cooling_water": "#0891B2",
    "financing": "#15803D",
    "policy": "#DC2626",
}


def escape_html(value: str) -> str:
    return html.escape(value, quote=True)


def build_figure(events: list[dict], window_start: str, window_end: str) -> go.Figure:
    figure = go.Figure()
    present_categories = [
        category
        for category in CATEGORY_ORDER
        if any(event["category"] == category for event in events)
    ]

    for category in present_categories:
        category_events = [event for event in events if event["category"] == category]
        figure.add_trace(
            go.Scatter(
                name=CATEGORY_LABELS[category],
                x=[event["date"] for event in category_events],
                y=[CATEGORY_LABELS[category]] * len(category_events),
                mode="markers",
                marker={
                    "color": CATEGORY_COLORS[category],
                    "size": 14,
                    "line": {"color": "#FFFFFF", "width": 1.5},
                },
                customdata=[
                    [
                        escape_html(event["title"]),
                        escape_html(event["summary"]),
                        escape_html(event["why_it_matters"]),
                        escape_html(", ".join(event["organizations"])),
                        escape_html(", ".join(event["locations"])),
                        event["date_basis"],
                    ]
                    for event in category_events
                ],
                hovertemplate=(
                    "<b>%{customdata[0]}</b><br>"
                    "%{x|%b %d, %Y} (%{customdata[5]})<br>"
                    "%{customdata[3]}<br>"
                    "%{customdata[4]}<br>"
                    "%{customdata[1]}<br>"
                    "<i>Why it matters:</i> %{customdata[2]}"
                    "<extra>%{fullData.name}</extra>"
                ),
            )
        )

    if not events:
        figure.add_annotation(
            text=EMPTY_MESSAGE,
            x=0.5,
            xref="paper",
            y=0.5,
            yref="paper",
            showarrow=False,
            font={"color": "#64748B", "size": 15},
        )

    figure.update_layout(
        height=max(300, 170 + 55 * max(1, len(present_categories))),
        margin={"b": 60, "l": 135, "r": 30, "t": 85},
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        hovermode="closest",
        showlegend=bool(events),
        legend={
            "orientation": "h",
            "title": {"text": "Click categories to show or hide"},
            "x": 0,
            "y": 1.18,
            "itemclick": "toggle",
            "itemdoubleclick": "toggleothers",
        },
        xaxis={
            "type": "date",
            "range": [window_start, window_end],
            "title": {"text": "Date" if events else ""},
            "visible": bool(events),
            "fixedrange": True,
            "gridcolor": "#E2E8F0",
        },
        yaxis={
            "categoryorder": "array",
            "categoryarray": [
                CATEGORY_LABELS[category] for category in reversed(present_categories)
            ],
            "visible": bool(events),
            "fixedrange": True,
            "gridcolor": "#F1F5F9",
        },
    )
    return figure


def render_sources(sources: list[dict]) -> str:
    items = [
        (
            f'<li><a href="{escape_html(source["url"])}" target="_blank" '
            'rel="noopener noreferrer">'
            f'{escape_html(source["title"])}</a>'
            f'<span>{escape_html(source["publisher"])} | {source["published_date"]}</span></li>'
        )
        for source in sources
    ]
    return '<ul class="sources">' + "".join(items) + "</ul>"


def render_tags(values: list[str]) -> str:
    return "".join(f'<span class="tag">{escape_html(value)}</span>' for value in values)


def render_event_card(event: dict) -> str:
    category = event["category"]
    return f"""<article class="event-card">
  <div class="event-meta">
    <div><time datetime="{event['date']}">{event['date']}</time><small>{event['date_basis']}</small></div>
    <span style="--category-color:{CATEGORY_COLORS[category]}">{CATEGORY_LABELS[category]}</span>
  </div>
  <h3>{escape_html(event['title'])}</h3>
  <p>{escape_html(event['summary'])}</p>
  <div class="why"><strong>Why it matters</strong><p>{escape_html(event['why_it_matters'])}</p></div>
  <div class="context">
    <div><strong>Organizations</strong><p class="tags">{render_tags(event['organizations'])}</p></div>
    <div><strong>Locations</strong><p class="tags">{render_tags(event['locations'])}</p></div>
  </div>
  <div class="evidence"><strong>Sources</strong>{render_sources(event['sources'])}</div>
</article>"""


def render_digest(brief: dict, output_path: Path | str) -> Path:
    events = sorted(brief["events"], key=lambda event: (event["date"], event["title"]))
    figure = build_figure(events, brief["window_start"], brief["window_end"])
    timeline = pio.to_html(
        figure,
        full_html=False,
        include_plotlyjs=True,
        div_id=TIMELINE_DIV_ID,
        config={"displayModeBar": False, "responsive": True},
    )

    cards = (
        "\n".join(render_event_card(event) for event in events)
        if events
        else f'<div class="empty-state">{EMPTY_MESSAGE}</div>'
    )

    document = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape_html(brief['topic'])} - evidence brief</title>
  <style>
    :root {{ --ink:#0F172A; --muted:#64748B; --line:#E2E8F0; --panel:#F8FAFC; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:#F1F5F9; color:var(--ink); font-family:Inter,system-ui,"Segoe UI",sans-serif; line-height:1.55; }}
    main {{ width:min(1120px,calc(100% - 32px)); margin:32px auto 56px; }}
    header,.summary,.timeline,.event-card,.empty-state {{ background:#FFF; border:1px solid var(--line); border-radius:16px; box-shadow:0 8px 24px rgba(15,23,42,.05); }}
    header {{ padding:28px 30px; }}
    h1 {{ margin:0 0 8px; font-size:clamp(1.75rem,4vw,2.55rem); line-height:1.12; }}
    h2 {{ margin:0 0 12px; font-size:1.25rem; }}
    h3 {{ margin:12px 0 8px; font-size:1.15rem; line-height:1.3; }}
    p {{ margin:0; }}
    .eyebrow {{ color:var(--muted); font-size:.76rem; font-weight:700; letter-spacing:.08em; text-transform:uppercase; }}
    .window {{ color:var(--muted); }}
    .summary,.timeline {{ margin-top:18px; padding:24px 26px; }}
    .events {{ display:grid; gap:16px; margin-top:18px; }}
    .event-card {{ padding:22px 24px; }}
    .event-meta {{ display:flex; justify-content:space-between; gap:12px; color:#334155; font-size:.86rem; font-weight:650; }}
    .event-meta small {{ background:#F1F5F9; border-radius:999px; color:var(--muted); margin-left:8px; padding:2px 8px; text-transform:uppercase; }}
    .event-meta span::before {{ background:var(--category-color); border-radius:50%; content:""; display:inline-block; height:9px; margin-right:7px; width:9px; }}
    .event-card > p {{ color:#334155; }}
    .why {{ background:var(--panel); border-left:3px solid #94A3B8; border-radius:8px; margin-top:15px; padding:12px 14px; }}
    .why strong,.context strong,.evidence strong {{ display:block; font-size:.82rem; margin-bottom:3px; }}
    .context {{ display:grid; gap:18px; grid-template-columns:1fr 1fr; margin-top:16px; }}
    .tags {{ display:flex; flex-wrap:wrap; gap:6px; margin-top:6px; }}
    .tag {{ background:#EEF2FF; border-radius:999px; color:#3730A3; font-size:.77rem; padding:3px 9px; }}
    .evidence {{ border-top:1px solid var(--line); margin-top:16px; padding-top:14px; }}
    .sources {{ margin:6px 0 0; padding-left:20px; }}
    .sources a {{ color:#1D4ED8; overflow-wrap:anywhere; text-underline-offset:2px; }}
    .sources span {{ color:var(--muted); font-size:.78rem; margin-left:8px; }}
    .empty-state {{ color:var(--muted); padding:28px; text-align:center; }}
    @media (max-width:680px) {{
      main {{ width:calc(100% - 20px); margin-top:10px; }}
      header,.summary,.timeline,.event-card {{ border-radius:12px; padding:18px; }}
      .context {{ grid-template-columns:1fr; }}
    }}
  </style>
</head>
<body>
  <main>
    <header>
      <div class="eyebrow">Evidence brief</div>
      <h1>{escape_html(brief['topic'])}</h1>
      <p class="window">{brief['window_start']} to {brief['window_end']}</p>
    </header>
    <section class="summary">
      <h2>Summary</h2>
      <p>{escape_html(brief['summary'])}</p>
    </section>
    <section class="timeline">
      <h2>Timeline</h2>
      {timeline}
    </section>
    <section class="events">{cards}</section>
  </main>
</body>
</html>
"""

    output_path = Path(output_path).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(document, encoding="utf-8", newline="\n")
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Render a digest JSON file as HTML.")
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    brief = json.loads(args.input.read_text(encoding="utf-8"))
    print(render_digest(brief, args.output))


if __name__ == "__main__":
    main()
