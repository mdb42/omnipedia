# Relevance feedback experiments

The script behind the worked example in the library page *Relevance Feedback* (`/library/relevance-feedback`).
Local only; `tools/` is not deployed. Standard library only.

    python tools/experiments/feedback/rocchio2d.py   # Rocchio and Ide's two variants in the rocket/nozzle plane

It prints every intermediate vector, the angle of each revised query and the cosine ranking of the two
unseen documents. The demo `app/static/wiki/demos/rocchio-plane.js` computes the same numbers, and
`tools/figures/relevance-feedback.py` draws them.
