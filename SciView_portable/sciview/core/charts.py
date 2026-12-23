from collections import Counter
from collections.abc import Iterable

import matplotlib
from matplotlib.figure import Figure

from .models import Article

matplotlib.rcParams["font.family"] = "DejaVu Sans"
matplotlib.rcParams["axes.unicode_minus"] = False

BAR_COLOR = "#2f6feb"
BAR_EDGE = "#1d4ed8"
GRID_COLOR = "#d6dde8"
TEXT_COLOR = "#243447"

def trend_counts(articles: Iterable[Article]) -> dict[int, int]:
    counts = Counter(article.year for article in articles)
    return dict(sorted(counts.items()))

def _draw_bars(axes, counts, title):
    values = list(counts.values())
    bars = axes.bar(list(map(str, counts)), values, color=BAR_COLOR, edgecolor=BAR_EDGE,
                    linewidth=0.8, width=0.72, zorder=3)
    axes.bar_label(bars, labels=list(map(str, values)), padding=3, fontsize=8, color=TEXT_COLOR)
    axes.set_title(title, fontsize=12, color=TEXT_COLOR, pad=14)
    axes.set_xlabel("Год публикации", fontsize=10, color=TEXT_COLOR)
    axes.set_ylabel("Количество статей", fontsize=10, color=TEXT_COLOR)
    axes.tick_params(colors=TEXT_COLOR, labelsize=9)
    axes.set_ylim(0, max(values) * 1.18 + 0.5)
    axes.yaxis.get_major_locator().set_params(integer=True)
    if len(counts) > 10:
        axes.tick_params(axis="x", labelrotation=45)
    axes.grid(axis="y", color=GRID_COLOR, linewidth=0.8, zorder=0)
    axes.set_axisbelow(True)
    axes.spines[["top", "right"]].set_visible(False)
    axes.spines[["left", "bottom"]].set_color("#b8c4d4")

def build_trend_figure(
    articles: Iterable[Article], title: str = "Распределение публикаций по годам",
    figsize: tuple[float, float] = (7.6, 4.6),
) -> Figure:
    counts = trend_counts(articles)
    figure = Figure(figsize=figsize, dpi=100, facecolor="white")
    axes = figure.add_subplot(111, facecolor="white")
    if counts:
        _draw_bars(axes, counts, title)
    else:
        axes.text(0.5, 0.5, "Нет данных для построения графика", ha="center", va="center",
                  fontsize=12, color="#6b7a90", transform=axes.transAxes)
        axes.set(xticks=[], yticks=[])
        axes.spines[:].set_visible(False)
    figure.tight_layout()
    return figure
