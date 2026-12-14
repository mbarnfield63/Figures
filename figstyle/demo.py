"""Render the four sample figures with both presets and check the dot-histogram squares stay square.
Run: python -m figstyle.demo <out_dir>"""
import sys

import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

import figstyle as fs


def line(rng):
    fig, ax = fs.figure('single', aspect=0.75)
    x = np.linspace(0, 4000, 300)
    for k, (lab, c) in enumerate([('$^{12}$C$^{16}$O', fs.OKABE_ITO[0]), ('$^{13}$C$^{16}$O', fs.OKABE_ITO[1])]):
        ax.plot(x, np.exp(-((x - 2100 - 50 * k) / 300) ** 2) + 0.02 * rng.standard_normal(300), color=c, label=lab)
    ax.set_xlabel('Wavenumber / cm$^{-1}$')
    ax.set_ylabel('Intensity / arb. units')
    ax.set_ylim(top=1.35)
    fs.header(ax, 'CO', 'synthetic data')
    fs.keys(fig, {'$^{12}$C$^{16}$O': fs.OKABE_ITO[0], '$^{13}$C$^{16}$O': fs.OKABE_ITO[1]})
    return fig


def hist(rng):
    fig, ax = fs.figure('single', aspect=0.75)
    ax.hist(rng.normal(0, 0.05, 2000), bins=40)
    ax.set_xlabel('Residual / cm$^{-1}$')
    ax.set_ylabel('Count')
    ax.set_ylim(top=ax.get_ylim()[1] * 1.2)
    fs.header(ax, 'Residuals: $\\sigma$ = 0.05 cm$^{-1}$')
    return fig


def dots(rng, aspect):
    fig, ax = fs.figure('full', aspect=aspect)
    years = sorted(rng.integers(1960, 2025, 60))
    iso = rng.integers(0, 3, 60)
    kept = rng.random(60) < 0.6
    order = np.lexsort((~kept, iso))
    years, iso, kept = [years[i] for i in order], iso[order], kept[order]
    ax2 = fs.dot_hist(ax, years, 5, colors=[fs.OKABE_ITO[i] for i in iso], hollow=list(~kept),
                      second={y: int(rng.integers(5, 120)) for y in range(1960, 2025, 5)},
                      second_label='Irrelevant papers')
    ax.set_xlabel('Publication year')
    ax.set_ylabel('Relevant papers')
    fs.header(ax, 'CHp', 'synthetic data')
    fs.keys(fig, {'$^{12}$CH$^+$': fs.OKABE_ITO[0], '$^{13}$CH$^+$': fs.OKABE_ITO[1], 'CD$^+$': fs.OKABE_ITO[2]},
            'Isotopologue',
            [Line2D([], [], ls='', marker='s', color='#333333', label='Kept'),
             Line2D([], [], ls='', marker='o', mfc='none', color='#333333', label='Relevant, not kept'),
             Patch(color=fs.GREY_FILL, label='Irrelevant (right axis)')], 'Paper')
    return fig, ax


def panels(rng):
    fig, axes = fs.figure('full', aspect=0.4, ncols=2, sharey=True)
    for a, (lab, mol) in zip(axes, [('a', 'CO'), ('b', 'NO')]):
        x = np.arange(0, 40)
        for k in range(2):
            a.plot(x, np.sqrt(x) * (1 + 0.3 * k) + 0.2 * rng.random(40), color=fs.OKABE_ITO[k])
        a.set_xlabel('$J$')
        fs.header(a, f'({lab}) {mol}')
    axes[0].set_ylabel('Error / cm$^{-1}$')
    axes[0].set_ylim(top=12)
    fs.keys(fig, {'Original': fs.OKABE_ITO[0], 'Corrected': fs.OKABE_ITO[1]})
    return fig


def square_ok(fig, ax):
    fig.canvas.draw()
    r = [p.get_window_extent() for p in ax.patches if isinstance(p, Rectangle)]
    return all(abs(b.width - b.height) < 0.02 * b.width for b in r) and len(r) > 0


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'figstyle_demo'
    for preset in ('paper', 'talk'):
        fs.use(preset)
        rng = np.random.default_rng(0)
        fs.save(line(rng), f'{out}/{preset}_line')
        fs.save(hist(rng), f'{out}/{preset}_hist')
        fig, ax = dots(rng, 0.55 if preset == 'paper' else 0.75)
        fs.save(fig, f'{out}/{preset}_dots')
        assert square_ok(fig, ax), f'{preset}: dot-histogram markers are not square'
        fs.save(panels(rng), f'{out}/{preset}_panels')
    print('ok', out)
