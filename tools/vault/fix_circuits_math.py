"""
tools/vault/fix_circuits_math.py
-----------------------
Repairs doubled-math notation in:
  wiki-vault/_notes/Anthropic/Research/2021-12-22 A Mathematical Framework for Transformer Circuits/...md

The page was copy/pasted from MathJax-rendered HTML. Each math expression
appears twice in succession: a plain ASCII fallback, immediately followed by
a Unicode-decorated version with U+200B (zero-width space) marking subscript
boundaries. The pair is bracketed by U+00A0 (non-breaking space).

Strategy
--------
Two passes:
  1. SIMPLE_REPLACEMENTS — short tokens (matrix names, variables) that recur
     throughout the document. Applied globally, all occurrences.
  2. CONTEXTUAL_REPLACEMENTS — specific equations / passages that only occur
     once. Applied at the first occurrence found.

Run with --inventory to list every U+200B-decorated region still present.
Run with no arguments to apply all replacements and write the file.
"""

import argparse
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from vault_paths import RESEARCH_DIR  # noqa: E402

PATH = RESEARCH_DIR / (
    "2021-12-22 A Mathematical Framework for Transformer Circuits/"
    "2021-12-22 A Mathematical Framework for Transformer Circuits.md"
)

Z = "​"          # zero-width space (subscript marker in decorated math)
A = " "          # non-breaking space (math separator)


# ── SIMPLE REPLACEMENTS ──────────────────────────────────────────────────────
# Fragments that recur throughout. Applied to every occurrence in the file.
# Order matters: longer/more-specific patterns first so they consume their
# substrings before the simple ones do.
SIMPLE_REPLACEMENTS = [

    # ── Compound matrix products ─────────────────────────────────────────
    (f"WQTWKWQT{Z}{Z}WK{Z}",         "$W_Q^T W_K$"),  # 88
    (f"WQTWKWQT{Z}WK{Z}",            "$W_Q^T W_K$"),
    (f"WOWVWO{Z}WV{Z}",              "$W_O W_V$"),
    (f"WUWEWU{Z}WE{Z}",              "$W_U W_E$"),
    (f"WQWKWQ{Z}WK{Z}",              "$W_Q W_K$"),
    (f"WI2WO1WI2{Z}WO1{Z}",          "$W_I^2 W_O^1$"),
    (f"WUWOmWU{Z}WOm{Z}",            "$W_U W_O^m$"),

    # Definitions that appear "X = Y"
    (f"WOWVWOV{Z}",                  "$W_{OV} = W_O W_V$"),
    (f"WQTWKWQK{Z}",                 "$W_{QK} = W_Q^T W_K$"),

    # ── Single-symbol matrices ───────────────────────────────────────────
    (f"WQWQ{Z}",                     "$W_Q$"),
    (f"WKWK{Z}",                     "$W_K$"),
    (f"WOWO{Z}",                     "$W_O$"),
    (f"WVWV{Z}",                     "$W_V$"),
    (f"WEWE{Z}",                     "$W_E$"),
    (f"WUWU{Z}",                     "$W_U$"),
    (f"WPWP{Z}",                     "$W_P$"),

    # Per-head matrices  (WOhWOh​ etc.)
    (f"WOhWOh{Z}",                   "$W_O^h$"),
    (f"WVhWVh{Z}",                   "$W_V^h$"),
    (f"WQhWQh{Z}",                   "$W_Q^h$"),
    (f"WKhWKh{Z}",                   "$W_K^h$"),
    (f"WOVhWOVh{Z}",                 "$W_{OV}^h$"),
    (f"WQKhWQKh{Z}",                 "$W_{QK}^h$"),
    (f"WImWIm{Z}",                   "$W_I^m$"),
    (f"WOmWOm{Z}",                   "$W_O^m$"),
    (f"HnHn{Z}",                     "$H_n$"),
    (f"WOHWOH{Z}",                   "$W_O^H$"),
    (f"WQKWQK{Z}",                   "$W_{QK}$"),
    (f"WOVWOV{Z}",                   "$W_{OV}$"),

    # h-indexed pair compositions (W_O^h W_V^h = W_OV^h, etc.)
    (f"WOhWVhWOVh{Z}",               "$W_O^h W_V^h = W_{OV}^h$"),
    (f"WQThWKhWQKh{Z}",              "$W_Q^{Th} W_K^h = W_{QK}^h$"),

    # Triple compounds (W_E^T W_QK^h W_E and W_U W_OV^h W_E)
    (f"WETWQKhWEWET{Z}WQKh{Z}WE{Z}", "$W_E^T W_{QK}^h W_E$"),
    (f"WUWOVhWEWU{Z}WOVh{Z}WE{Z}",   "$W_U W_{OV}^h W_E$"),
    (f"WImWOVhWEWIm{Z}WOVh{Z}WE{Z}", "$W_I^m W_{OV}^h W_E$"),
    (f"WImWEWIm{Z}WE{Z}",            "$W_I^m W_E$"),
    (f"WUWOmWU{Z}WOm{Z}",            "$W_U W_O^m$"),
    (f"WUxiWU{Z}xi{Z}",              "$W_U x_i$"),

    # ── Variables ───────────────────────────────────────────────────────
    (f"vivi{Z}",                     "$v_i$"),
    (f"xixi{Z}",                     "$x_i$"),
    (f"x1x1{Z}",                     "$x_1$"),
    (f"x0x0{Z}",                     "$x_0$"),
    (f"λiλi{Z}",                     "$\\lambda_i$"),
    (f"dheaddhead{Z}",               "$d_\\text{head}$"),
    (f"dmodeldmodel{Z}",             "$d_\\text{model}$"),
    (f"dheaddmodel{Z}",              "$d_\\text{head} / d_\\text{model}$"),
    (f"WvWv{Z}",                     "$W_v$"),
    (f"WIdWId{Z}",                   "$W_\\mathrm{Id}$"),
    (f"f1{Z}(a,b)f2{Z}(a,c)",        "$f_1(a,b) f_2(a,c)$"),

    # CQK circuit with layer subscripts
    (f"CQKhCQKh{Z}",                 "$C_{QK}^h$"),
    (f"CQKh∈H1 CQKh∈H1{Z}{Z}",       "$C_{QK}^{h \\in H_1}$"),
    (f"CQKh∈H2 CQKh∈H2{Z}{Z}",       "$C_{QK}^{h \\in H_2}$"),

    # SVD pieces (sec on Working with Low-Rank Matrices)
    (f"UASAVA=AUA{Z}SA{Z}VA{Z}=A",   "$U_A S_A V_A = A$"),
    (f"UBSBVB=BUB{Z}SB{Z}VB{Z}=B",   "$U_B S_B V_B = B$"),
    (f"C=SAVAUBSBC=SA{Z}VA{Z}UB{Z}SB{Z}", "$C = S_A V_A U_B S_B$"),
    (f"UCSCVC=CUC{Z}SC{Z}VC{Z}=C",   "$U_C S_C V_C = C$"),
    (f"UAB=UAUCUAB{Z}=UA{Z}UC{Z}",   "$U_{AB} = U_A U_C$"),
    (f"SAB=SCSAB{Z}=SC{Z}",          "$S_{AB} = S_C$"),
    (f"VAB=VCVBVAB{Z}=VC{Z}VB{Z}",   "$V_{AB} = V_C V_B$"),

    # Eigenvalue identity
    (f"λi(AB)=λi(BA)λi{Z}(AB)=λi{Z}(BA)", "$\\lambda_i(AB) = \\lambda_i(BA)$"),

    # Mvi = λi vi
    (f"Mvi=λiviMvi{Z}=λi{Z}vi{Z}",   "$M v_i = \\lambda_i v_i$"),

    # Per-head scalar things
    (f"vsrch∣∣∣∣vsrch{Z}∣∣",         "$\\|v_\\text{src}^h\\|$"),

    # ── Matrix shapes [n, d] etc. ───────────────────────────────────────
    (f"[ncontext, nvocab][ncontext{Z}, nvocab{Z}]",
                                     "$[n_\\text{context}, n_\\text{vocab}]$"),
    (f"[ncontext, dmodel][ncontext{Z}, dmodel{Z}]",
                                     "$[n_\\text{context}, d_\\text{model}]$"),
    (f"[ncontext, ncontext][ncontext{Z}, ncontext{Z}]",
                                     "$[n_\\text{context}, n_\\text{context}]$"),
    (f"[ncontext, dhead][ncontext{Z}, dhead{Z}]",
                                     "$[n_\\text{context}, d_\\text{head}]$"),
    (f"[ncontext, dmlp][ncontext{Z}, dmlp{Z}]",
                                     "$[n_\\text{context}, d_\\text{mlp}]$"),
    (f"[dmodel,nvocab][dmodel{Z},nvocab{Z}]",
                                     "$[d_\\text{model}, n_\\text{vocab}]$"),
    (f"[dmodel,ncontext][dmodel{Z},ncontext{Z}]",
                                     "$[d_\\text{model}, n_\\text{context}]$"),
    (f"[nvocab,dmodel][nvocab{Z},dmodel{Z}]",
                                     "$[n_\\text{vocab}, d_\\text{model}]$"),
    (f"[dhead, dmodel][dhead{Z}, dmodel{Z}]",
                                     "$[d_\\text{head}, d_\\text{model}]$"),
    (f"[dmodel, dhead][dmodel{Z}, dhead{Z}]",
                                     "$[d_\\text{model}, d_\\text{head}]$"),
    (f"[dmodel, dmodel][dmodel{Z}, dmodel{Z}]",
                                     "$[d_\\text{model}, d_\\text{model}]$"),
    (f"[dmlp, dmodel][dmlp{Z}, dmodel{Z}]",
                                     "$[d_\\text{mlp}, d_\\text{model}]$"),
    (f"[dmodel, dmlp][dmodel{Z}, dmlp{Z}]",
                                     "$[d_\\text{model}, d_\\text{mlp}]$"),
]


# ── CONTEXTUAL REPLACEMENTS ──────────────────────────────────────────────────
# Each rule isolates a specific MATH expression (no surrounding prose), to
# avoid breakage from earlier simple substitutions. Listed in doc order.
CONTEXTUAL_REPLACEMENTS = [

    # Line 134 — already handled by simple WI2WO1 rule

    # Line 152: h∈Hh∈H
    ("h∈Hh∈H",                       "$h \\in \\mathcal{H}$"),

    # Line 154 — split WOH into per-head blocks
    (f"[WOh1,WOh2...][WOh1{Z}{Z},WOh2{Z}{Z}...]",
                                     "$[W_O^{h_1}, W_O^{h_2}, \\ldots]$"),

    # ── Line 156: full display equation (uses unicode bracket chars) ───
    # Match the entire line content rather than relying on prose context.
    (f"WOH[rh1rh2...]  =  [WOh1, WOh2, ...]⋅[rh1rh2...]  =  ∑iWOhirhi"
     f"$W_O^H$⎣⎡{Z}rh1{Z}rh2{Z}...{Z}⎦⎤{Z}  =  "
     f"[WOh1{Z}{Z}, WOh2{Z}{Z}, ...]⋅⎣⎡{Z}rh1{Z}rh2{Z}...{Z}⎦⎤{Z}  =  "
     f"i∑{Z}WOhi{Z}{Z}rhi{Z}",
     "$$W_O^H \\begin{bmatrix} r^{h_1} \\\\ r^{h_2} \\\\ \\vdots \\end{bmatrix}"
     " = [W_O^{h_1},\\, W_O^{h_2},\\, \\ldots] \\cdot"
     " \\begin{bmatrix} r^{h_1} \\\\ r^{h_2} \\\\ \\vdots \\end{bmatrix}"
     " = \\sum_i W_O^{h_i} r^{h_i}$$"),

    # ── Line 168-170: three attention steps (math expressions only) ────
    (f"(vi=WVxivi{Z}=WV{Z}xi{Z})",   "($v_i = W_V x_i$)"),
    (f"(ri=∑jAi,jvjri{Z}=∑j{Z}Ai,j{Z}vj{Z})", "($r_i = \\sum_j A_{i,j} v_j$)"),
    (f"(h(x)i=WOrih(x)i{Z}=WO{Z}ri{Z})", "($h(x)_i = W_O r_i$)"),

    # Line 172: shape arrow
    (f"[ncontext, dmodel] → [ncontext, dmodel][ncontext{Z}, dmodel{Z}] → [ncontext{Z}, dmodel{Z}]",
     "$[n_\\text{context}, d_\\text{model}] \\to [n_\\text{context}, d_\\text{model}]$"),

    # Line 176: tensor expansion (each piece on its own short line)
    (f"h(x)h(x) =  = (Id⊗WO)  ⋅  (Id⊗WO{Z})  ⋅  ",
     "$$h(x) = (\\mathrm{Id} \\otimes W_O) \\cdot (A \\otimes \\mathrm{Id}) \\cdot (\\mathrm{Id} \\otimes W_V) \\cdot x$$"),

    (f"(h(x)i=WOri)(h(x)i{Z}=WO{Z}ri{Z})", "($h(x)_i = W_O r_i$)"),
    (f"(ri=∑jAi,jvj)(ri{Z}=∑j{Z}Ai,j{Z}vj{Z})", "($r_i = \\sum_j A_{i,j} v_j$)"),
    (f"(vi=WVxi)  (vi{Z}=WV{Z}xi{Z})", "($v_i = W_V x_i$)"),

    # Line 192: collapsed display
    (f"h(x) = h(x) = (A  ⊗  WOWV)   ⋅      (A  ⊗  WO{Z}WV{Z})   ⋅      ",
     "$$h(x) = (A \\otimes W_O W_V) \\cdot x$$"),

    # Line 194: prose with bare "AA"
    ("AA mixes across tokens", "$A$ mixes across tokens"),

    # Line 198: key/query/attention math
    (f"(ki=WKxiki{Z}=WK{Z}xi{Z})", "($k_i = W_K x_i$)"),
    (f"ki=WKxiki{Z}=WK{Z}xi{Z}",   "$k_i = W_K x_i$"),
    (f"qi=WQxiqi{Z}=WQ{Z}xi{Z}",   "$q_i = W_Q x_i$"),
    ("A=softmax(qTk)A=softmax(qTk)",  "$A = \\mathrm{softmax}(q^T k)$"),
    (f"A=softmax(xTWQTWKx)A=softmax(xTWQT{Z}WK{Z}x)",
                                     "$A = \\mathrm{softmax}(x^T W_Q^T W_K x)$"),

    # Bare "AA" occurrences in prose
    ("operations, AA and",  "operations, $A$ and"),
    ("- AA governs",        "- $A$ governs"),
    ("- AA is the only",    "- $A$ is the only"),
    ("without fixing AA,",  "without fixing $A$,"),

    # Line 222: distributive property (the math part only)
    (f"(Ah2⊗WOVh2)⋅(Ah1⊗WOVh1)(Ah2{Z}⊗WOVh2{Z}{Z})⋅(Ah1{Z}⊗WOVh1{Z}{Z})",
     "$(A^{h_2} \\otimes W_{OV}^{h_2}) \\cdot (A^{h_1} \\otimes W_{OV}^{h_1})$"),
    (f"=(Ah2Ah1)⊗(WOVh2WOVh1)=(Ah2{Z}Ah1{Z})⊗(WOVh2{Z}{Z}WOVh1{Z}{Z})",
     "$= (A^{h_2} A^{h_1}) \\otimes (W_{OV}^{h_2} W_{OV}^{h_1})$"),
    (f"Ah2Ah1Ah2{Z}Ah1{Z}",          "$A^{h_2} A^{h_1}$"),
    (f"WOVh2WOVh1WOVh2{Z}{Z}WOVh1{Z}{Z}", "$W_{OV}^{h_2} W_{OV}^{h_1}$"),

    # Line 239: T = WU WE
    (f"T = WUWET = WU{Z}WE{Z}",      "$$T = W_U W_E$$"),

    # Line 278: direct path term
    (f"Id⊗WUWEId⊗WU{Z}WE{Z}",        "$\\mathrm{Id} \\otimes W_U W_E$"),
    ("Id⊗…Id⊗…",                     "$\\mathrm{Id} \\otimes \\ldots$"),

    # Line 284: per-head term (broken into pieces)
    (f"Ah⊗(WUWOVhWE)Ah⊗(WU{Z}WOVh{Z}WE{Z})",
                                     "$A^h \\otimes (W_U W_{OV}^h W_E)$"),
    ("Ah=Ah= softmax",               "$A^h = \\mathrm{softmax}"),
    (f"softmax(tT⋅WETWQKhWE⋅t)softmax(tT⋅WET{Z}WQKh{Z}WE{Z}⋅t)",
                                     "(t^T \\cdot W_E^T W_{QK}^h W_E \\cdot t)$"),

    # Line 286: shape annotation
    (f"[nvocab, nvocab][nvocab{Z}, nvocab{Z}]",
                                     "$[n_\\text{vocab}, n_\\text{vocab}]$"),

    # Line 288-289: bullet definitions of QK/OV circuits
    (f"WETWQKhWEWET{Z}WQKh{Z}WE{Z}", "$W_E^T W_{QK}^h W_E$"),
    (f"WUWOVhWEWU{Z}WOVh{Z}WE{Z}",   "$W_U W_{OV}^h W_E$"),

    # Line 367: WQK with positional embeddings
    (f"WQKWQK{Z}",                   "$W_{QK}$"),

    # Line 377: f1, f2 product
    (f"f(a,b,c)=f1(a,b)f2(a,c)f(a,b,c)=f1{Z}(a,b)f2{Z}(a,c)",
                                     "$f(a,b,c) = f_1(a,b) f_2(a,c)$"),

    # Line 401: eigenvector definitions
    (f"vivi{Z}",                     "$v_i$"),
    (f"Mvi=λiviMvi{Z}=λi{Z}vi{Z}",   "$M v_i = \\lambda_i v_i$"),
    (f"M=WUWOVhWEM=WU{Z}WOVh{Z}WE{Z}", "$M = W_U W_{OV}^h W_E$"),

    # Line 446: dhead/dmodel ratio
    (f"dhead/dmodeldhead{Z}/dmodel{Z}", "$d_\\text{head} / d_\\text{model}$"),

    # Lines 470-472: CQK circuit
    (f"Ah Ah  = softmax∗(tT⋅CQKht)= softmax∗(tT⋅CQKh{Z}t)",
                                     "$A^h = \\mathrm{softmax}^*(t^T \\cdot C_{QK}^h t)$"),
    (f"CQKh∈H1 CQKh∈H1{Z}{Z}  = WETWQKhWE= WET{Z}WQKh{Z}WE{Z}",
                                     "$C_{QK}^{h \\in H_1} = W_E^T W_{QK}^h W_E$"),
    (f"CQKh∈H2 CQKh∈H2{Z}{Z}  = x1TWQKhx1= x1T{Z}WQKh{Z}x1{Z}",
                                     "$C_{QK}^{h \\in H_2} = x_1^T W_{QK}^h x_1$"),
    (f"CQKh∈H1 CQKh∈H1{Z}{Z}  = x0TWQKhx0= x0T{Z}WQKh{Z}x0{Z} = WETWQKhWE= WET{Z}WQKh{Z}WE{Z}",
                                     "$C_{QK}^{h \\in H_1} = x_0^T W_{QK}^h x_0 = W_E^T W_{QK}^h W_E$"),

    # Line 474: shape and tensor descriptions
    (f"[ncontext, dmodel]×[ncontext, dmodel] → [ncontext, ncontext][ncontext{Z}, dmodel{Z}]×[ncontext{Z}, dmodel{Z}] → [ncontext{Z}, ncontext{Z}]",
                                     "$[n_\\text{context}, d_\\text{model}] \\times [n_\\text{context}, d_\\text{model}] \\to [n_\\text{context}, n_\\text{context}]$"),
    (f"Aq⊗Ak⊗WAq{Z}⊗Ak{Z}⊗W",        "$A^q \\otimes A^k \\otimes W$"),
    (f"x(Aq⊗Ak⊗W)y=AqTxWyAkx(Aq{Z}⊗Ak{Z}⊗W)y=AqT{Z}xWyAk{Z}",
                                     "$x(A^q \\otimes A^k \\otimes W)y = (A^q)^T x W y A^k$"),
    (f"AqAq{Z}",                     "$A^q$"),
    (f"AkAk{Z}",                     "$A^k$"),

    # Line 494: Frobenius norms (the bug-correction passage)
    (f"∣∣WQKh2 TWOVh1∣∣F/(∣∣WQKh2 T∣∣F∣∣WOVh1∣∣F)∣∣WQKh2{Z} T{Z}WOVh1{Z}{Z}∣∣F{Z}/(∣∣WQKh2{Z} T{Z}∣∣F{Z}∣∣WOVh1{Z}{Z}∣∣F{Z})",
                                     "$\\|W_{QK}^{h_2 T} W_{OV}^{h_1}\\|_F / (\\|W_{QK}^{h_2 T}\\|_F \\|W_{OV}^{h_1}\\|_F)$"),
    (f"∣∣WQKh2WOVh1∣∣F/(∣∣WQKh2∣∣F∣∣WOVh1∣∣F)∣∣WQKh2{Z}{Z}WOVh1{Z}{Z}∣∣F{Z}/(∣∣WQKh2{Z}{Z}∣∣F{Z}∣∣WOVh1{Z}{Z}∣∣F{Z})",
                                     "$\\|W_{QK}^{h_2} W_{OV}^{h_1}\\|_F / (\\|W_{QK}^{h_2}\\|_F \\|W_{OV}^{h_1}\\|_F)$"),
    (f"∣∣WOVh2WOVh1∣∣F/(∣∣WOVh2∣∣F∣∣WOVh1∣∣F)∣∣WOVh2{Z}{Z}WOVh1{Z}{Z}∣∣F{Z}/(∣∣WOVh2{Z}{Z}∣∣F{Z}∣∣WOVh1{Z}{Z}∣∣F{Z})",
                                     "$\\|W_{OV}^{h_2} W_{OV}^{h_1}\\|_F / (\\|W_{OV}^{h_2}\\|_F \\|W_{OV}^{h_1}\\|_F)$"),

    # Line 533: induction head logit effect
    (f"(WUWOhrpres_tokh)next_tok(WU{Z}WOh{Z}rpres_tokh{Z})next_tok{Z}",
                                     "$(W_U W_O^h r_{\\text{pres\\_tok}}^h)_{\\text{next\\_tok}}$"),

    # Lines 557, 564: induction head terms
    (f"Id⊗Ah−1⊗WId⊗Ah−1{Z}⊗W",       "$\\mathrm{Id} \\otimes A^{h-1} \\otimes W$"),
    (f"Ah−1Ah−1{Z}",                 "$A^{h-1}$"),
    (f"Ah−1⊗Ah−2⊗WAh−1{Z}⊗Ah−2{Z}⊗W", "$A^{h-1} \\otimes A^{h-2} \\otimes W$"),

    # Line 610: virtual heads expansion
    (f"(Ah2Ah1)⊗(…WOVh2WOVh1…)(Ah2{Z}Ah1{Z})⊗(…WOVh2{Z}{Z}WOVh1{Z}{Z}…)",
                                     "$(A^{h_2} A^{h_1}) \\otimes (\\ldots W_{OV}^{h_2} W_{OV}^{h_1} \\ldots)$"),

    # Line 612: composition algebra
    ("h2∘h1h2∘h1",                   "$h_2 \\circ h_1$"),
    (f"Ah2∘h1=Ah2Ah1Ah2{Z}∘h1{Z}=Ah2{Z}Ah1{Z}",
                                     "$A^{h_2 \\circ h_1} = A^{h_2} A^{h_1}$"),
    (f"WOVh2∘h1=WOVh2WOVh1WOVh2{Z}∘h1{Z}{Z}=WOVh2{Z}{Z}WOVh1{Z}{Z}",
                                     "$W_{OV}^{h_2 \\circ h_1} = W_{OV}^{h_2} W_{OV}^{h_1}$"),
    ("h3∘h2∘h1h3∘h2∘h1",             "$h_3 \\circ h_2 \\circ h_1$"),

    # Line 681: bidirectional model "induction-like" head
    (f"Ahprev⊗Ahprev⊗WAhprev{Z}⊗Ahprev{Z}⊗W",
                                     "$A^{h_\\text{prev}} \\otimes A^{h_\\text{prev}} \\otimes W$"),

    # Line 721: Talking-Heads attention
    (f"WOVh=WOhWVhWOVh{Z}=WOh{Z}WVh{Z}",
                                     "$W_{OV}^h = W_O^h W_V^h$"),
    (f"WOVh=α1hWO1WV1+α2hWO2WV2...WOVh{Z}=α1h{Z}WO1{Z}WV1{Z}+α2h{Z}WO2{Z}WV2{Z}...",
                                     "$W_{OV}^h = \\alpha_1^h W_O^1 W_V^1 + \\alpha_2^h W_O^2 W_V^2 + \\ldots$"),

    # Line 761: trace identity
    (f"Tr(AB)=Tr(BA)Tr(AB)=Tr(BA)",  "$\\mathrm{Tr}(AB) = \\mathrm{Tr}(BA)$"),
    (f"λi(AB)=λi(BA)λi{Z}(AB)=λi{Z}(BA)", "$\\lambda_i(AB) = \\lambda_i(BA)$"),

    # Line 763: bug Frobenius norm expressions
    (f"∣∣WQh2TWKh2WOh1WVh1∣∣F∣∣WQh2{Z}T{Z}WKh2{Z}{Z}WOh1{Z}{Z}WVh1{Z}{Z}∣∣F{Z}",
                                     "$\\|W_Q^{h_2 T} W_K^{h_2} W_O^{h_1} W_V^{h_1}\\|_F$"),
    (f"∣∣WKh2WOh1WVh1WQh2T∣∣F∣∣WKh2{Z}{Z}WOh1{Z}{Z}WVh1{Z}{Z}WQh2{Z}T{Z}∣∣F{Z}",
                                     "$\\|W_K^{h_2} W_O^{h_1} W_V^{h_1} W_Q^{h_2 T}\\|_F$"),
    (f"∣∣WVh1WQh2TWKh2WOh1∣∣F∣∣WVh1{Z}{Z}WQh2{Z}T{Z}WKh2{Z}{Z}WOh1{Z}{Z}∣∣F{Z}",
                                     "$\\|W_V^{h_1} W_Q^{h_2 T} W_K^{h_2} W_O^{h_1}\\|_F$"),

    # Line 843: residual stream activations
    (f"xixi{Z}",                     "$x_i$"),
    (f"amam",                        "$a^m$"),

    # Lines 855, 857: MLP layer formulas
    (f"aprem = WIm⋅(Id+∑h∈H1Ah⊗WOVh)⋅ WEaprem{Z} = WIm{Z}⋅(Id+h∈H1{Z}∑{Z}Ah⊗WOVh{Z})⋅ WE{Z}",
                                     "$$a_\\text{pre}^m = W_I^m \\cdot (\\mathrm{Id} + \\sum_{h \\in H_1} A^h \\otimes W_{OV}^h) \\cdot W_E$$"),
    (f"aprem = WImWE + ∑h∈H1Ah⊗(WImWOVhWE)aprem{Z} = WIm{Z}WE{Z} + h∈H1{Z}∑{Z}Ah⊗(WIm{Z}WOVh{Z}WE{Z})",
                                     "$$a_\\text{pre}^m = W_I^m W_E + \\sum_{h \\in H_1} A^h \\otimes (W_I^m W_{OV}^h W_E)$$"),

    # Line 869: general path expansion
    (f"y=(Id⊗WId+∑hAh⊗Wh)x+…y=(Id⊗WId{Z}+h∑{Z}Ah⊗Wh{Z})x+…",
                                     "$$y = (\\mathrm{Id} \\otimes W_\\mathrm{Id} + \\sum_h A^h \\otimes W^h) x + \\ldots$$"),

    # Line 875: convolution-as-tensor
    (f"(Id⊗WId+∑hAh⊗Wh)(Id⊗WId{Z}+∑h{Z}Ah{Z}⊗Wh{Z})",
                                     "$(\\mathrm{Id} \\otimes W_\\mathrm{Id} + \\sum_h A^h \\otimes W^h)$"),
    (f"[WId, Wh0, Wh1... ][WId{Z}, Wh0{Z}{Z}, Wh1{Z}{Z}... ]",
                                     "$[W_\\mathrm{Id}, W^{h_0}, W^{h_1}, \\ldots]$"),

    # Lines 881-883: convolution rewrite
    (f"W∗x = ∑vAv⊗WvW∗x = v∑{Z}Av⊗Wv{Z}",
                                     "$$W * x = \\sum_v A^v \\otimes W_v$$"),
    (f"AvAv",                        "$A^v$"),

    # Line 922: identity attention head
    (f"hIdhId{Z}",                   "$h_\\mathrm{Id}$"),
    (f"AhId=IdAhId{Z}=Id",           "$A^{h_\\mathrm{Id}} = \\mathrm{Id}$"),
    (f"WOVhId=IdWOVhId{Z}{Z}=Id",    "$W_{OV}^{h_\\mathrm{Id}} = \\mathrm{Id}$"),

    # Line 974: tensor mixed-product property
    (f"(A⊗W)x=AxWT(A⊗W)x=AxWT", "$(A \\otimes W)x = A x W^T$"),
    (f"(A1⊗W1+A2⊗W2)x(A1{Z}⊗W1{Z}+A2{Z}⊗W2{Z})x",
                                     "$(A_1 \\otimes W_1 + A_2 \\otimes W_2) x$"),
    (f"=A1xW1T+A2xW2T=A1{Z}xW1T{Z}+A2{Z}xW2T{Z}",
                                     "$= A_1 x W_1^T + A_2 x W_2^T$"),

    # Line 982: model details
    (f"dmodel=nheads∗dheaddmodel{Z}=nheads{Z}∗dhead{Z}",
                                     "$d_\\text{model} = n_\\text{heads} * d_\\text{head}$"),
    (f"nheads=12nheads{Z}=12",       "$n_\\text{heads} = 12$"),
    (f"dhead=64dhead{Z}=64",         "$d_\\text{head} = 64$"),
    (f"nheads=32nheads{Z}=32",       "$n_\\text{heads} = 32$"),
    (f"dhead=128dhead{Z}=128",       "$d_\\text{head} = 128$"),

    # Line 1006: eigenvalue identity in low-rank section
    (f"λi(AB)=λi(BA)λi{Z}(AB)=λi{Z}(BA)", "$\\lambda_i(AB) = \\lambda_i(BA)$"),

    # Line 1025: WOV definition repeat
    (f"WOV=WOWVWOV{Z}=WO{Z}WV{Z}",   "$W_{OV} = W_O W_V$"),
    (f"USV=WOVUSV=WOV{Z}",           "$U S V = W_{OV}$"),
    (f"dhead<dmodeldhead{Z}<dmodel{Z}", "$d_\\text{head} < d_\\text{model}$"),
    (f"WOVWOV{Z}",                   "$W_{OV}$"),

    # Footnote 14
    (f"WETWQKhWEWET{Z}WQKh{Z}WE{Z}", "$W_E^T W_{QK}^h W_E$"),

    # ── Cleanup: nested-replacement artifacts ────────────────────────────
    # These arise where my simple rule landed inside an X=...=Y definition
    # pattern, leaving the prefix and decorated suffix orphaned.
    (f"WOV=$W_{{OV}} = W_O W_V$=WO{Z}WV{Z}",
                                     "$W_{OV} = W_O W_V$"),
    (f"WQK=$W_{{QK}} = W_Q^T W_K$=WQT{Z}WK{Z}",
                                     "$W_{QK} = W_Q^T W_K$"),
    (f"WOVh=$W_O^h W_V^h = W_{{OV}}^h$=WOh{Z}WVh{Z}",
                                     "$W_{OV}^h = W_O^h W_V^h$"),
    (f"WQKh=$W_Q^{{Th}} W_K^h = W_{{QK}}^h$=WQTh{Z}WKh{Z}",
                                     "$W_{QK}^h = W_Q^{Th} W_K^h$"),
    (f"dmodel=nheads∗$d_\\text{{head}} / d_\\text{{model}}$=nheads{Z}∗dhead{Z}",
                                     "$d_\\text{model} = n_\\text{heads} \\cdot d_\\text{head}$"),

    # Notation table cell with comma-separated head matrices
    (f"WQh,WKh,WVhWQh{Z},WKh{Z},WVh{Z}",
                                     "$W_Q^h, W_K^h, W_V^h$"),

    # Bare decorated halves (no plain prefix in surrounding context)
    (f"WET{Z}WQKh{Z}WE{Z}",          "$W_E^T W_{QK}^h W_E$"),
    (f"x0T{Z}WQKh{Z}x0{Z}",          "$x_0^T W_{QK}^h x_0$"),
    (f"x1T{Z}WQKh{Z}x1{Z}",          "$x_1^T W_{QK}^h x_1$"),
    (f"Id⊗Ah−1{Z}⊗W",                "$\\mathrm{Id} \\otimes A^{h-1} \\otimes W$"),
    (f"WO{Z}WV{Z}",                  "$W_O W_V$"),
    (f"WQT{Z}WK{Z}",                 "$W_Q^T W_K$"),
    (f"WOh{Z}WVh{Z}",                "$W_O^h W_V^h$"),

    # Line 875: leftover convolution-like expansion
    (f"(Id⊗WId+∑hAh⊗Wh)(Id⊗WId{Z}+∑h{Z}Ah⊗Wh{Z})",
                                     "$(\\mathrm{Id} \\otimes W_\\mathrm{Id} + \\sum_h A^h \\otimes W^h)$"),

    # Line 612: composition operator pieces
    ("h2∘h1h2{Z}∘h1{Z}".format(Z=Z), "$h_2 \\circ h_1$"),
    ("h3∘h2∘h1h3{Z}∘h2{Z}∘h1{Z}".format(Z=Z), "$h_3 \\circ h_2 \\circ h_1$"),
    (f"h1h2{Z}",                     "$h_2$"),
    (f"h1h3{Z}",                     "$h_3$"),
    (f"h2{Z}",                       "$h_2$"),
    (f"h1{Z}",                       "$h_1$"),

    # Bare doubled letters in prose ("xx", "hh", etc.)
    ("xx as a 2d matrix",            "$x$ as a 2d matrix"),
    ("of xx",                        "of $x$"),
    ("xx the one-hot",               "$x$ the one-hot"),
    (" hh is",                       " $h$ is"),
    (" hh ",                         " $h$ "),
    ("AA instead",                   "$A$ instead"),
    ("AhAh.",                        "$A^h$."),
    ("WW matches",                   "$W$ matches"),
    ("WW describes",                 "$W$ describes"),
    ("yy be logits",                 "$y$ be logits"),
    ("yy might",                     "$y$ might"),
    ("xx the",                       "$x$ the"),
    ("vv is",                        "$v$ is"),
    ("AvAv ",                        "$A^v$ "),
    ("WvWv ",                        "$W_v$ "),
    ("AA and WW describes",          "$A$ and $W$ describes"),
    ("WW describes how",             "$W$ describes how"),

    # Line 172 final cleanup: doubled "[ncontext, dmodel]" arrow expression
    (f"matrices: [ncontext, dmodel] → $[n_\\text{{context}}, d_\\text{{model}}]$ → [ncontext{Z}, dmodel{Z}].",
     "matrices: $[n_\\text{context}, d_\\text{model}] \\to [n_\\text{context}, d_\\text{model}]$."),

    # Line 472 final cleanup: chain of equalities for C_QK^{h ∈ H_1}
    (f"$C_{{QK}}^{{h \\in H_1}}$  = x0TWQKhx0= $x_0^T W_{{QK}}^h x_0$ = WETWQKhWE= WET{Z}WQKh{Z}WE{Z}.",
     "$C_{QK}^{h \\in H_1} = x_0^T W_{QK}^h x_0 = W_E^T W_{QK}^h W_E$."),

    # Line 472: chain for C_QK^{h ∈ H_2}
    ("$C_{QK}^{h \\in H_2}$  = x1TWQKhx1= $x_1^T W_{QK}^h x_1$",
     "$C_{QK}^{h \\in H_2} = x_1^T W_{QK}^h x_1$"),

    # ── Final pass: bare double-letter math variables ───────────────────
    # Specific contexts where a single math letter appears as "AA", "WW" etc.
    ("while AA multiplies",          "while $A$ multiplies"),
    ("indented NN times",            "indented $N$ times"),
    ("values of NN,",                "values of $N$,"),
    ("part N−1N−1,",                 "part $N-1$,"),
    ("matrix MM with",               "matrix $M$ with"),
    ("position by WW and across positions with AA",
                                     "position by $W$ and across positions with $A$"),
    ("matrices AA and WW",           "matrices $A$ and $W$"),
    ("(consisting of a vector for each token), we’re multiplying",
                                     "(consisting of a vector for each token), we're multiplying"),

    # Standalone "xx" tokens (sole content of attention-step lines)
    ("\nxx\n",                       "\n$x$\n"),
    ("\nxx",                         "\n$x$"),

    # `if WW matches`
    ("If WW matches",                "If $W$ matches"),

    # ── Final-final pass: lingering bare math variables in prose ─────────
    ("More formally, AA and WW are",
                                     "More formally, $A$ and $W$ are"),
    ("“type (1,1)(1,1)” tensors",    "type $(1,1)$ tensors"),
    ("“type (2,2)(2,2)” tensor",     "type $(2,2)$ tensor"),
    ("- Compute the SVDs of AA and BB:",
                                     "- Compute the SVDs of $A$ and $B$:"),
    ("- SVD CC:",                    "- SVD $C$:"),
    ("- SVD of ABAB is",             "- SVD of $AB$ is"),
    ("entries in SS are non-zero",   "entries in $S$ are non-zero"),
    ("right singular vectors VV describe",
                                     "right singular vectors $V$ describe"),
    ("left singular vectors UU describe",
                                     "left singular vectors $U$ describe"),
]


def apply_simple(text):
    n = 0
    for mangled, clean in SIMPLE_REPLACEMENTS:
        before = text
        text = text.replace(mangled, clean)
        n += (before.count(mangled) - text.count(mangled))
    return text, n


def apply_contextual(text):
    applied = missed = 0
    for mangled, clean in CONTEXTUAL_REPLACEMENTS:
        if mangled in text:
            text = text.replace(mangled, clean, 1)
            applied += 1
        else:
            missed += 1
            shown = repr(mangled[:60])
            print(f"  MISS: {shown}")
    return text, applied, missed


def inventory(text):
    seen = set()
    for n, line in enumerate(text.split("\n"), start=1):
        if Z not in line:
            continue
        for m in re.finditer(r"[A-Za-z0-9_​ ⊗⋅∑∈λα∂∇⊥⊤≤≥≠⎡⎣⎢⎤⎦⎥⋮⋯,.\(\)\[\]\{\}\^]+", line):
            chunk = m.group(0)
            if Z in chunk and chunk not in seen:
                seen.add(chunk)
                shown = chunk.replace(Z, "·").replace(A, "_")
                print(f"L{n:4}: {shown}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--inventory", action="store_true")
    args = p.parse_args()

    text = PATH.read_text(encoding="utf-8")

    if args.inventory:
        inventory(text)
        sys.exit(0)

    # Normalise non-breaking spaces to regular spaces. These were inserted by
    # MathJax around math expressions; once the math is rewritten as $...$
    # they no longer serve a purpose.
    nbsp_count = text.count(A)
    text = text.replace(A, " ")

    text, n_simple = apply_simple(text)
    text, n_ctx, n_miss = apply_contextual(text)

    PATH.write_text(text, encoding="utf-8")
    print(f"Non-breaking spaces normalised: {nbsp_count}")
    print(f"Simple substitutions applied  : {n_simple}")
    print(f"Contextual passages applied   : {n_ctx}")
    print(f"Contextual passages missed    : {n_miss}")
