"""House style for matplotlib figures.

Rules: ~/.claude/skills/figure-style/SKILL.md. Typical use:

    import figstyle as fs
    fs.use('paper')
    fig, ax = fs.figure('full')
    ...plot...
    fs.header(ax, 'CHp', 'caveat line')
    fs.keys(fig, {'12CH+': c1, '13CH+': c2}, 'Isotopologue')
    fs.save(fig, 'out/review_timeline')
"""
import warnings
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.legend import Legend
from matplotlib.lines import Line2D
from matplotlib.patches import Ellipse, Rectangle
from matplotlib.ticker import ScalarFormatter
from matplotlib.transforms import ScaledTranslation

HERE = Path(__file__).parent
OKABE_ITO = ['#E69F00', '#56B4E9', '#009E73', '#F0E442', '#0072B2', '#D55E00', '#CC79A7']
GREY_TEXT = '#555555'   # caveat line
GREY_AXIS = '#888888'   # second (right-hand) axis
GREY_FILL = '#E5E5E5'   # background quantity on the second axis
WIDTHS = {'paper': {'single': 3.3, 'full': 6.3}, 'talk': {'single': 6.4, 'full': 12.8}}
_preset = 'paper'


def use(preset='paper'):
    """Register the bundled Roboto fonts and apply a preset ('paper' or 'talk')."""
    global _preset
    if preset not in WIDTHS:
        raise ValueError(f"preset must be one of {list(WIDTHS)}, not {preset!r}")
    for f in (HERE / 'fonts').glob('*.ttf'):
        font_manager.fontManager.addfont(str(f))
    plt.rcdefaults()  # presets do not stack: start from matplotlib defaults
    plt.style.use(HERE / f'{preset}.mplstyle')
    _preset = preset


class _SkipEdge(ScalarFormatter):
    """Default tick labels, minus the one at the low (or high) end of the axis: where two joined panels meet."""
    def __init__(self, end):
        super().__init__()
        self.end = end

    def __call__(self, x, pos=None):
        lo, hi = sorted(self.axis.get_view_interval())
        edge = lo if self.end == 'low' else hi
        return '' if abs(x - edge) <= 1e-9 * max(1.0, hi - lo) else super().__call__(x, pos)


def figure(width='full', aspect=0.6, **subplots_kw):
    """Figure at print width ('single' or 'full', or inches), height = width * aspect. Returns (fig, ax or axes).
    Panels with a shared axis are joined with no gap, and the tick label at each join is dropped from the later
    panel (right of or below the join)."""
    w = WIDTHS[_preset][width] if isinstance(width, str) else float(width)
    fig, axes = plt.subplots(figsize=(w, w * aspect), layout='tight', **subplots_kw)
    nrows, ncols = subplots_kw.get('nrows', 1), subplots_kw.get('ncols', 1)
    sx, sy = subplots_kw.get('sharex', False), subplots_kw.get('sharey', False)
    if nrows * ncols > 1 and (sx or sy):
        fig.get_layout_engine().set(w_pad=0 if sy else None, h_pad=0 if sx else None)
        grid = np.asarray(axes).reshape(nrows, ncols)
        for (r, c), ax in np.ndenumerate(grid):
            if sy and c > 0:
                ax.xaxis.set_major_formatter(_SkipEdge('low'))
            if sx and r > 0:
                ax.yaxis.set_major_formatter(_SkipEdge('high'))
    return fig, axes


def header(ax, text, sub=None):
    """Header inside the axes, top left, bold (no titles). Optional smaller grey caveat line under it.
    For panels, start the text with the label: '(a) CHp'."""
    size = plt.rcParams['font.size']
    dx = plt.rcParams['ytick.major.size'] + 5   # clear of the inward ticks
    dy = -(plt.rcParams['xtick.major.size'] + 3)
    kw = dict(xy=(0, 1), xycoords='axes fraction', textcoords='offset points', ha='left', va='top')
    ax.annotate(text, xytext=(dx, dy), fontsize=size, fontweight='bold', **kw)
    if sub:
        ax.annotate(sub, xytext=(dx, dy - 1.35 * size), fontsize=round(0.78 * size), color=GREY_TEXT, **kw)


def _handles(items):
    """dict label -> colour becomes square markers; a list is taken as ready-made legend handles."""
    if isinstance(items, dict):
        return [Line2D([], [], ls='', marker='s', color=c, label=lab) for lab, c in items.items()]
    return list(items)


def keys(fig, series, series_title=None, indicators=None, indicators_title=None, where=None, few=5, gap=8):
    """Call after all plotting; the layout leaves room for the keys.
    series / indicators: dict label -> colour (square markers) or a list of legend handles.
    Two keys: series (colour) on top and indicators (marker) below, stacked down the right side of the top-right
    axes, each with its heading. One key has no heading. With `few` items or fewer it goes inset top right on a
    single plot, or in one row centred above a set of panels; with more, down the right side.
    where='right', 'inset', 'above' or 'below' overrides the choice."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    if not fig.get_layout_engine():
        fig.set_layout_engine('tight')
    if not indicators:
        series_title = None
        if where is None and len(_handles(series)) <= few:
            panels = len({a.get_position().bounds for a in fig.axes}) > 1
            where = 'above' if panels else 'inset'
    if where == 'inset':
        ax = fig.axes[0]
        fsize = font_manager.FontProperties(size=plt.rcParams['legend.fontsize']).get_size_in_points()
        pad = (plt.rcParams['ytick.major.size'] + 5) / fsize  # clear of the inward ticks
        return [ax.legend(_handles(series), [h.get_label() for h in _handles(series)], loc='upper right',
                          borderaxespad=pad, borderpad=0, handletextpad=0.4)]
    if where in ('above', 'below'):
        return _key_row(fig, _handles(series), gap, where)
    ax = max(fig.axes, key=lambda a: (round(a.get_position().x1, 3), a.get_position().y1))
    # room taken by the right-hand tick labels and label (twin axis), in points
    twins = [a for a in fig.axes if a.get_position().bounds == ax.get_position().bounds]
    extra = max(a.get_tightbbox(r).x1 for a in twins) - ax.bbox.x1
    x_pt = extra * 72 / fig.dpi + gap
    kw = dict(loc='upper left', bbox_to_anchor=(1, 1), alignment='left', borderaxespad=0, borderpad=0,
              handletextpad=0.4, fontsize=plt.rcParams['legend.fontsize'])
    shift = lambda dx, dy: ax.transAxes + ScaledTranslation(dx / 72, dy / 72, fig.dpi_scale_trans)
    legs = [Legend(ax, _handles(series), [h.get_label() for h in _handles(series)], title=series_title,
                   bbox_transform=shift(x_pt, 0), **kw)]
    if indicators:
        h1 = legs[0].get_window_extent(r).height * 72 / fig.dpi
        legs.append(Legend(ax, _handles(indicators), [h.get_label() for h in _handles(indicators)],
                           title=indicators_title, bbox_transform=shift(x_pt, -(h1 + gap)), **kw))
    width = 0
    for leg in legs:
        leg.set_in_layout(False)  # placed by hand; the layout only reserves the strip on the right
        ax.add_artist(leg)
        width = max(width, leg.get_window_extent(r).width / fig.dpi)
    fig.get_layout_engine().set(rect=(0, 0, 1 - (width + gap / 72) / fig.get_figwidth(), 1))
    return legs


def _key_row(fig, handles, gap, side):
    """One untitled key in a single row, centred above (or below) all the axes."""
    above = side == 'above'
    leg = fig.legend(handles, [h.get_label() for h in handles], loc='lower center' if above else 'upper center',
                     ncol=len(handles), borderaxespad=0, borderpad=0, handletextpad=0.4, columnspacing=1.5)
    leg.set_in_layout(False)
    h = (leg.get_window_extent(fig.canvas.get_renderer()).height / fig.dpi + gap / 72) / fig.get_figheight()
    fig.get_layout_engine().set(rect=(0, 0, 1, 1 - h) if above else (0, h, 1, 1))

    def place():
        fig.canvas.draw()
        r = fig.canvas.get_renderer()
        inv = fig.transFigure.inverted()
        x0 = min(a.get_position().x0 for a in fig.axes)
        x1 = max(a.get_position().x1 for a in fig.axes)
        g = gap / 72 / fig.get_figheight()
        if above:
            y = max(inv.transform(a.get_tightbbox(r))[1, 1] for a in fig.axes) + g
        else:
            y = min(inv.transform(a.get_tightbbox(r))[0, 1] for a in fig.axes) - g
        leg.set_bbox_to_anchor(((x0 + x1) / 2, y), transform=fig.transFigure)

    fig._figstyle_place = getattr(fig, '_figstyle_place', []) + [place]
    place()
    return [leg]


def dot_hist(ax, x, bin_width, colors=None, hollow=None, start=None, second=None, second_label=None):
    """Dot histogram: one square marker per item, as wide as its bin, stacked in input order.
    colors: one colour per item (default first cycle colour). hollow: per-item bool, True draws an open circle
    (e.g. 'relevant, not kept'). second: dict bin_start -> value on a different scale, drawn as grey bars on a
    right-hand axis labelled second_label. Returns the second axis or None."""
    n = len(x)
    colors = colors or [plt.rcParams['axes.prop_cycle'].by_key()['color'][0]] * n
    hollow = hollow or [False] * n
    start = min(x) - (min(x) % bin_width) if start is None else start
    stacks = defaultdict(int)
    for xi, c, h in zip(x, colors, hollow):
        b = start + ((xi - start) // bin_width) * bin_width
        i = stacks[b]
        stacks[b] += 1
        s = 0.86  # marker fills 86 % of its cell
        if h:
            ax.add_patch(Ellipse((b + bin_width / 2, i + 0.5), s * bin_width, s, fill=False, ec=c, lw=1.0))
        else:
            ax.add_patch(Rectangle((b + bin_width * (1 - s) / 2, i + (1 - s) / 2), s * bin_width, s, color=c, lw=0))
    hi = max(list(stacks) + [start]) + bin_width
    ax.set_xlim(start, hi)
    ax.set_ylim(0, max(stacks.values()) + 2)  # headroom for the header; save() resets the top so squares stay square
    ax._figstyle_square = (bin_width, max(stacks.values()) + 2)
    ax.yaxis.get_major_locator().set_params(integer=True)
    ax.tick_params(axis='y', which='minor', left=False, right=False)
    if second is None:
        return None
    ax.tick_params(axis='y', which='both', right=False)
    ax2 = ax.twinx()
    ax2.bar(list(second), list(second.values()), width=bin_width * 0.96, align='edge', color=GREY_FILL, zorder=0)
    ax2.set_ylim(0, max(list(second.values()) + [1]) * 1.15)
    ax2.set_ylabel(second_label or '', color=GREY_AXIS)
    ax2.tick_params(axis='y', which='both', colors=GREY_AXIS, direction='in')
    ax2.tick_params(axis='x', which='both', top=False, bottom=False)
    ax2.spines['right'].set_color(GREY_AXIS)
    ax.set_zorder(ax2.get_zorder() + 1)
    ax.patch.set_visible(False)
    return ax2


def _square(fig):
    """Set each dot histogram's y range so one count is as tall on the page as one bin is wide."""
    for _ in range(3):  # new y tick labels can move the layout, so settle it a few times
        fig.canvas.draw()
        for ax in fig.axes:
            if not hasattr(ax, '_figstyle_square'):
                continue
            w, need = ax._figstyle_square
            bb = ax.get_window_extent()
            x0, x1 = ax.get_xlim()
            top = max(bb.height / (w * bb.width / (x1 - x0)), need)
            ax.set_ylim(0, top)
    for ax in fig.axes:
        if hasattr(ax, '_figstyle_square') and ax.get_ylim()[1] == ax._figstyle_square[1]:
            # ponytail: squashes the markers rather than resizing the axes; widen the figure or the bins instead
            warnings.warn('dot histogram too tall for square markers; use a larger aspect or bin width')


def _zero(fig):
    """Axes whose data never go below 0 start at exactly 0, not at the autoscale margin below it."""
    for ax in fig.axes:
        dl = ax.dataLim
        if ax.get_xscale() == 'linear' and dl.x0 >= 0 and ax.get_xlim()[0] < 0 < ax.get_xlim()[1]:
            ax.set_xlim(left=0)
        if ax.get_yscale() == 'linear' and dl.y0 >= 0 and ax.get_ylim()[0] < 0 < ax.get_ylim()[1]:
            ax.set_ylim(bottom=0)


def save(fig, path, pdf=False):
    """Write <path>.svg and <path>.png (300 dpi), plus <path>.pdf when pdf=True. Returns the paths written.
    Always save through here: it starts non-negative axes at 0, makes dot-histogram markers square and
    re-centres a key row above or below the axes."""
    _zero(fig)
    _square(fig)
    for place in getattr(fig, '_figstyle_place', []):
        place()
    p = Path(path)
    p = p.with_suffix('') if p.suffix in ('.svg', '.png', '.pdf') else p
    p.parent.mkdir(parents=True, exist_ok=True)
    out = [p.with_suffix(s) for s in ('.svg', '.png') + (('.pdf',) if pdf else ())]
    for o in out:
        fig.savefig(o)
    return out
