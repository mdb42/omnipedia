"""Drawing fitted decision trees (CART-style, binary) for the Data Science tree articles.

Used by tools/figures/introduction-to-decision-trees.py, regression-trees.py and
classification-trees.py. A tree is a list of nodes in scikit-learn's order, each a dict with
  text  : the lines written in the box,
  left, right : child indices (-1 for a leaf); the left child is the "yes" branch,
  edge  : optional box border colour, face: optional fill.

draw(ax, nodes, dx, dy) lays out the leaves left to right, centres each internal node over its
children, draws the boxes (grown to fit their text, see fdiag.box) and labels each branch yes / no.
"""
from fdiag import box
from wikifig import C


def layout(nodes):
    pos = {}
    slot = [0]

    def walk(k, depth):
        nd = nodes[k]
        if nd['left'] == -1:
            pos[k] = (slot[0], -depth)
            slot[0] += 1
        else:
            walk(nd['left'], depth + 1)
            walk(nd['right'], depth + 1)
            pos[k] = ((pos[nd['left']][0] + pos[nd['right']][0]) / 2, -depth)

    walk(0, 0)
    return pos, slot[0]


def draw(ax, nodes, dx=3.0, dy=2.0, x0=0.0, y0=0.0, size=11, yes='yes', no='no', h=1.0):
    pos, nleaves = layout(nodes)
    xy = {k: (x0 + x * dx, y0 + y * dy) for k, (x, y) in pos.items()}
    for k, nd in enumerate(nodes):
        if nd['left'] == -1:
            continue
        for child, lab, side in ((nd['left'], yes, -1), (nd['right'], no, 1)):
            (x1, y1), (x2, y2) = xy[k], xy[child]
            ax.plot([x1, x2], [y1, y2], color=C.muted, lw=1.3, zorder=1)
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            ax.text(mx + side * 0.18, my + 0.05, lab, ha='right' if side < 0 else 'left', va='bottom',
                    fontsize=size - 1, color=C.muted, zorder=3)
    for k, nd in enumerate(nodes):
        x, y = xy[k]
        box(ax, x, y, 0, h, nd['text'], edge=nd.get('edge', C.accent if nd['left'] != -1 else C.muted),
            face=nd.get('face', C.surface2), size=size, margin=0.25)
    return xy, nleaves
