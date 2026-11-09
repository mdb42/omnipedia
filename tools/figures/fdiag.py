"""Box-and-arrow helpers for the diagrams of the foundation articles (topic
information-retrieval-foundations). Imported by the figure scripts of those articles.

blank() fixes the data limits first, so that box() can measure its text and grow the box to fit
it (with a margin): a label never spills over its border."""
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from wikifig import C, new


def blank(w, h, xlim, ylim):
    fig, ax = new(w, h)
    ax.set_axis_off()
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect('equal')
    fig.canvas.draw()
    return fig, ax


def text_size(ax, t):
    """Width and height of a text artist in data units."""
    fig = ax.figure
    bb = t.get_window_extent(renderer=fig.canvas.get_renderer())
    inv = ax.transData.inverted()
    (x0, y0), (x1, y1) = inv.transform([(bb.x0, bb.y0), (bb.x1, bb.y1)])
    return x1 - x0, y1 - y0


def box(ax, x, y, w, h, text, edge=C.accent, face=C.surface2, size=11, color=C.text,
        style='round,pad=0.02,rounding_size=0.08', lw=1.3, ls='-', weight='normal', margin=0.6):
    """A box centred on (x, y), at least w by h, grown to fit its text. Returns (w, h) used."""
    t = ax.text(x, y, text, ha='center', va='center', fontsize=size, color=color, weight=weight,
                linespacing=1.25, zorder=3, clip_on=False)
    tw, th = text_size(ax, t)
    w, h = max(w, tw + 2 * margin), max(h, th + 1.2 * margin)
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=style, facecolor=face,
                                edgecolor=edge, linewidth=lw, linestyle=ls, zorder=2, clip_on=False))
    return w, h


def fit(ax, text, w=0, h=0, size=11, margin=0.6):
    """The size box() would give this text, without drawing anything."""
    t = ax.text(0, 0, text, ha='center', va='center', fontsize=size, linespacing=1.25)
    tw, th = text_size(ax, t)
    t.remove()
    return max(w, tw + 2 * margin), max(h, th + 1.2 * margin)


def row(ax, y, items, gap, x0=0.0, h=0):
    """Lay boxes left to right at height y, gap apart. items: (text, kwargs) pairs.
    Returns a list of (left, centre, right, height) for each box."""
    out, x = [], x0
    for text, kw in items:
        w, hh = fit(ax, text, kw.get('w', 0), max(h, kw.get('h', 0)), kw.get('size', 11))
        kw = {k: v for k, v in kw.items() if k not in ('w', 'h')}
        box(ax, x + w / 2, y, w, hh, text, **kw)
        out.append((x, x + w / 2, x + w, hh))
        x += w + gap
    return out


def arrow(ax, p, q, color=C.muted, style='-|>', ls='-', rad=0.0, lw=1.4):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=13, color=color, linewidth=lw,
                                 linestyle=ls, connectionstyle=f'arc3,rad={rad}', shrinkA=0, shrinkB=0,
                                 zorder=1, clip_on=False))


def label(ax, x, y, text, size=11, color=C.muted, ha='center', va='center', **kw):
    return ax.text(x, y, text, ha=ha, va=va, fontsize=size, color=color, linespacing=1.2, zorder=3, clip_on=False, **kw)
