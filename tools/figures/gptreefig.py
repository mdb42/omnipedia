"""Drawing program trees for the genetic programming figures.

Used by tools/figures/program-trees-in-genetic-programming.py,
gp-initialization-and-variation.py, symbolic-regression.py and
bloat-in-genetic-programming.py. Trees are gp.Node objects from
tools/experiments/evolution/gp.py, or nested tuples ('+', ('*', 'x', 'x'), 'x') for quick
diagrams.

layout(tree)  -> list of dicts {label, x, y, parent, index, depth, children} in preorder; leaves
                 get consecutive x slots and an internal node sits over the middle of its
                 children; y = -depth.
draw(ax, tree, x0=0, y0=0, dx=1, dy=1, ...) draws the tree with its root at (x0, y0) and
                 returns the layout with the plotted coordinates.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))
from wikifig import C  # noqa: E402
import gp  # noqa: E402
import matplotlib.patches as mpatches  # noqa: E402

LABELS = {'*': '×', '-': '−', '%': '%'}


DIGITS = [3]


def _label(node):
    if isinstance(node, gp.Node):
        p = node.prim
        if isinstance(p, gp.Constant):
            return gp._fmt(p.value, DIGITS[0])
        return p.name
    return node[0] if isinstance(node, tuple) else str(node)


def _children(node):
    if isinstance(node, gp.Node):
        return node.children
    return list(node[1:]) if isinstance(node, tuple) else []


def layout(tree, digits=3):
    DIGITS[0] = digits
    out = []
    slot = [0]

    def walk(n, depth, parent):
        i = len(out)
        rec = {'label': _label(n), 'parent': parent, 'index': i, 'depth': depth, 'children': []}
        out.append(rec)
        kids = _children(n)
        if not kids:
            rec['x'] = slot[0]
            slot[0] += 1
        else:
            for k in kids:
                rec['children'].append(walk(k, depth + 1, i))
            xs = [out[c]['x'] for c in rec['children']]
            rec['x'] = (min(xs) + max(xs)) / 2
        rec['y'] = -depth
        return i

    walk(tree, 0, None)
    return out


def subtree_indices(lay, i):
    out, stack = [], [i]
    while stack:
        j = stack.pop()
        out.append(j)
        stack.extend(lay[j]['children'])
    return set(out)


def width(tree):
    return max(r['x'] for r in layout(tree)) + 1


def depth_of(tree):
    return max(r['depth'] for r in layout(tree))


def draw(ax, tree, x0=0.0, y0=0.0, dx=1.0, dy=1.0, r=0.32, fontsize=12, style=None,
         edge_color=None, annotate=None, ann_offset=(0.42, 0.0), ann_kw=None, digits=3):
    """Draw `tree` with its leftmost leaf at x0 and its root at y0.

    style(rec) -> dict with optional keys face, edge, text, hatch, lw, ls for each node.
    annotate(rec) -> string written beside the node (offset ann_offset, in data units).
    """
    lay = layout(tree, digits)
    for rec in lay:
        rec['px'] = x0 + rec['x'] * dx
        rec['py'] = y0 + rec['y'] * dy
    ec = edge_color or C.muted
    for rec in lay:
        if rec['parent'] is not None:
            p = lay[rec['parent']]
            st = style(rec) if style else {}
            ax.plot([p['px'], rec['px']], [p['py'], rec['py']], color=st.get('link', ec),
                    lw=st.get('link_lw', 1.3), ls=st.get('link_ls', '-'), zorder=1,
                    solid_capstyle='round')
    for rec in lay:
        st = style(rec) if style else {}
        circ = mpatches.Circle((rec['px'], rec['py']), r, facecolor=st.get('face', C.surface2),
                               edgecolor=st.get('edge', C.muted), lw=st.get('lw', 1.3),
                               ls=st.get('ls', '-'), hatch=st.get('hatch'), zorder=2)
        ax.add_patch(circ)
        lab = LABELS.get(rec['label'], rec['label'])
        fs = fontsize if len(lab) <= 3 else fontsize - 2
        ax.text(rec['px'], rec['py'], lab, ha='center', va='center', fontsize=fs,
                color=st.get('text', C.text), zorder=3,
                fontweight=st.get('weight', 'normal'))
        if annotate:
            s = annotate(rec)
            if s:
                kw = dict(ha='left', va='center', fontsize=fontsize - 1, color=C.muted)
                kw.update(ann_kw or {})
                ax.text(rec['px'] + ann_offset[0], rec['py'] + ann_offset[1], s, zorder=3, **kw)
    return lay


def frame(ax):
    ax.set_axis_off()
    ax.grid(False)
    ax.set_aspect('equal')
