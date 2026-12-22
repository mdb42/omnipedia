"""Recorded, replay-first, budgeted calls to the Claude API for the retrieval-augmented generation part.

Needs the repository environment (`.venv`, Python 3.11) with `anthropic==2.4.0` and `python-dotenv`.

Every experiment of the part that asks a language model anything goes through this module. It does four things:

1. Records. Each request (model, every parameter, the full prompt) and its response (content, stop_reason,
   stop_details, usage, model id, message id, request id, timestamp, cost) is one JSON line in
   `data/runs/<run-name>.jsonl.gz`. Those files ARE the experiments' data and are committed.
2. Replays. A script reads the run file and does not call the API unless it is run with `--live`
   (`Run(name, live=False)`); a request missing from the file in replay mode is an error, not a call.
   A recorded request is matched by its `custom_id` AND a hash of its exact parameters, so a script whose
   prompt changed cannot silently reuse an old answer.
3. Prices. Cost is computed from `usage` (input, cache writes by TTL, cache reads, output) at the prices in
   PRICES (USD per million tokens), half price for the Message Batches API, and kept in a running ledger
   `data/spend.json` shared by every script of the part (file-locked).
4. Refuses. Before sending, a conservative upper bound of the cost (input tokens from `count_tokens`, or
   UTF-8 bytes as a bound for batches, plus `max_tokens` of output at the output price) is reserved against
   the part's cap (CAP_USD). A call that could take the ledger past the cap is refused. Nothing is retried
   silently: rate-limit and overload errors (429, 529) are retried at most three times with a printed line;
   other errors stop the script. Errored batch items are recorded as errors and are only resubmitted by an
   explicit new `--live` run.

Reproducibility: current models accept no `temperature`, so two runs of the same prompt can differ. The
recorded responses are the result; rerunning live produces a new observation, not a check of the old one.

The API key is read from ANTHROPIC_TEST_KEY in the main checkout's `.env` and handed to the client. It is
never printed, logged or written anywhere, and error messages printed here carry only the error class,
HTTP status and the server's message.

Usage:

    import llm
    run = llm.Run("position-opus", live=llm.live_flag())
    rec = run.call("q001-pos3", model=llm.OPUS, max_tokens=2048, effort="low",
                   system="...", messages=[{"role": "user", "content": "..."}])
    print(llm.text(rec), rec["response"]["stop_reason"])

    recs = run.batch([("q001-pos0", params0), ("q001-pos1", params1), ...])   # dict custom_id -> record

where params are keyword arguments of `messages.create` (model, max_tokens, system, messages,
output_config, cache_control, ...); `effort="low"` is shorthand for output_config={"effort": "low"}.
`python llm.py --spend` prints the ledger; `python llm.py --smoke --live` makes the one-request smoke run.
"""
from __future__ import annotations

import datetime as _dt
import gzip
import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
RUNS = DATA / "runs"
SPEND = DATA / "spend.json"
LOCK = DATA / "spend.lock"
ENV_FILE = Path("C:/Dropbox/omniverse-web/.env")

CAP_USD = 40.0  # the part's hard cap (owner's budget: $100 overall, $40 for this part)

OPUS = "claude-opus-5-5"
HAIKU = "claude-haiku-5-5"

# USD per million tokens (list prices as of November 2026). Cache writes: 1.25x input for the 5-minute TTL,
# 2x for the 1-hour TTL; cache reads: $0.20 on Opus 5.5 (0.05x), 0.1x input on Haiku 5.5.
# Haiku 5.5 is priced higher for prompts over 100K tokens ($0.50 / $2.50).
PRICES = {
    OPUS: {"in": 4.00, "out": 20.00, "w5m": 5.00, "w1h": 8.00, "read": 0.20},
    HAIKU: {"in": 0.10, "out": 0.50, "w5m": 0.125, "w1h": 0.20, "read": 0.01},
}
HAIKU_LONG = {"in": 0.50, "out": 2.50, "w5m": 0.625, "w1h": 1.00, "read": 0.05}
BATCH_FACTOR = 0.5

MAX_RUN_FILE_BYTES = 400_000  # warn above this; run files are committed


def live_flag(argv=None) -> bool:
    argv = sys.argv if argv is None else argv
    return "--live" in argv


# --------------------------------------------------------------------------------------------- client


_client = None


def _get_client():
    global _client
    if _client is None:
        import anthropic
        from dotenv import dotenv_values

        key = dotenv_values(ENV_FILE).get("ANTHROPIC_TEST_KEY")
        if not key:
            raise SystemExit("ANTHROPIC_TEST_KEY is not set in the .env file")
        _client = anthropic.Anthropic(api_key=key, max_retries=0, timeout=600.0)
        del key
    return _client


def _err(e) -> str:
    """A printable description of an API error without anything from the client's configuration."""
    status = getattr(e, "status_code", None)
    msg = getattr(e, "message", None) or e.__class__.__name__
    return f"{e.__class__.__name__} (status {status}): {msg}"


# --------------------------------------------------------------------------------------------- pricing


def _price_row(model: str, prompt_tokens: int) -> dict:
    if model not in PRICES:
        raise ValueError(f"no price for model {model}")
    if model == HAIKU and prompt_tokens > 100_000:
        return HAIKU_LONG
    return PRICES[model]


def cost_of(model: str, usage: dict, batch: bool) -> float:
    """USD for one response's usage dict."""
    inp = usage.get("input_tokens") or 0
    out = usage.get("output_tokens") or 0
    cr = usage.get("cache_read_input_tokens") or 0
    cw = usage.get("cache_creation_input_tokens") or 0
    cc = usage.get("cache_creation") or {}
    w1h = cc.get("ephemeral_1h_input_tokens") or 0
    w5m = cw - w1h
    p = _price_row(model, inp + cr + cw)
    usd = (inp * p["in"] + out * p["out"] + cr * p["read"] + w5m * p["w5m"] + w1h * p["w1h"]) / 1e6
    return usd * (BATCH_FACTOR if batch else 1.0)


def bound_of(model: str, input_tokens: int, max_tokens: int, batch: bool, caching: bool = True) -> float:
    """Upper bound of one request's cost: max_tokens of output, and every input token at the input price, or
    at the highest cache-write price when the request carries a cache_control marker (caching=True)."""
    p = _price_row(model, input_tokens)
    unit = max(p["in"], p["w5m"], p["w1h"]) if caching else p["in"]
    usd = (input_tokens * unit + max_tokens * p["out"]) / 1e6
    return usd * (BATCH_FACTOR if batch else 1.0)


# --------------------------------------------------------------------------------------------- ledger


class _Lock:
    def __enter__(self):
        DATA.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        while True:
            try:
                self.fd = os.open(str(LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                return self
            except FileExistsError:
                try:
                    if time.time() - LOCK.stat().st_mtime > 300:
                        LOCK.unlink()
                        continue
                except FileNotFoundError:
                    continue
                if time.time() - t0 > 120:
                    raise SystemExit("could not lock the spend ledger (data/spend.lock) for 120 s")
                time.sleep(0.2)

    def __exit__(self, *a):
        os.close(self.fd)
        try:
            LOCK.unlink()
        except FileNotFoundError:
            pass


def _read_ledger() -> dict:
    if SPEND.exists():
        return json.loads(SPEND.read_text(encoding="utf-8"))
    return {"cap_usd": CAP_USD, "note": "Running ledger of model API spend for the retrieval-augmented "
            "generation unit; costs computed from each response's usage by tools/experiments/rag/llm.py.",
            "total_usd": 0.0, "reserved": {}, "runs": {}}


def _write_ledger(led: dict) -> None:
    led["total_usd"] = round(math.fsum(r["usd"] for r in led["runs"].values()), 6)
    tmp = SPEND.with_suffix(".tmp")
    tmp.write_text(json.dumps(led, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, SPEND)


def _reserve(tag: str, usd: float) -> None:
    with _Lock():
        led = _read_ledger()
        committed = math.fsum(r["usd"] for r in led["runs"].values())
        reserved = math.fsum(led["reserved"].values())
        if committed + reserved + usd > CAP_USD:
            raise SystemExit(
                f"REFUSED: this request could cost up to ${usd:.4f}; spent ${committed:.4f}, reserved "
                f"${reserved:.4f}, cap ${CAP_USD:.2f}.")
        led["reserved"][tag] = round(usd, 6)
        _write_ledger(led)


def _settle(tag: str, run: str, usd: float, n: int) -> None:
    with _Lock():
        led = _read_ledger()
        led["reserved"].pop(tag, None)
        r = led["runs"].setdefault(run, {"usd": 0.0, "requests": 0})
        r["usd"] = round(r["usd"] + usd, 8)
        r["requests"] += n
        r["last"] = _now()
        _write_ledger(led)


def spend() -> dict:
    return _read_ledger()


# --------------------------------------------------------------------------------------------- records


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")


def _canon(params: dict) -> dict:
    p = dict(params)
    eff = p.pop("effort", None)
    if eff is not None:
        oc = dict(p.get("output_config") or {})
        oc["effort"] = eff
        p["output_config"] = oc
    for bad in ("temperature", "top_p", "top_k"):
        if bad in p:
            raise ValueError(f"{bad} is not accepted by current models")
    if "model" not in p or "max_tokens" not in p or "messages" not in p:
        raise ValueError("params need model, max_tokens and messages")
    if p["messages"] and p["messages"][-1].get("role") == "assistant":
        raise ValueError("no assistant prefill")
    return p


def _key(params: dict) -> str:
    return hashlib.sha256(json.dumps(params, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def _strip_content(content: list, keep_thinking: bool = False) -> list:
    if keep_thinking:
        return [dict(b) for b in content]
    out = []
    for b in content:
        b = dict(b)
        if b.get("type") == "thinking" and "signature" in b:
            b["signature"] = f"<{len(b['signature'])} characters, not kept>"
        if b.get("type") == "redacted_thinking" and "data" in b:
            b["data"] = f"<{len(b['data'])} characters, not kept>"
        out.append(b)
    return out


def _response_dict(msg, request_id=None, keep_thinking=False) -> dict:
    d = msg.to_dict() if hasattr(msg, "to_dict") else dict(msg)
    return {
        "id": d.get("id"),
        "model": d.get("model"),
        "stop_reason": d.get("stop_reason"),
        "stop_details": d.get("stop_details"),
        "content": _strip_content(d.get("content") or [], keep_thinking),
        "usage": d.get("usage"),
        "request_id": request_id,
    }


def text(rec: dict) -> str:
    """The concatenated text blocks of a recorded response ('' for an error or refusal without text)."""
    resp = rec.get("response") or {}
    return "".join(b.get("text", "") for b in resp.get("content") or [] if b.get("type") == "text")


def digit(rec: dict):
    """A judge's 0/1 verdict: the reply's first character after any Markdown emphasis or quoting ('**1**'),
    else the digit after a leading 'Answer:' or 'Verdict:', else a last line that is the digit alone (a reply
    that explains first and ends with its verdict); None if none of these is there."""
    import re
    t = text(rec).strip()
    m = re.match(r"^[\s*_`#>]*([01])(?![0-9])", t)
    if m is None:
        m = re.match(r"^[\s*_`#>]*(?:answer|verdict)\s*[:\-]?\s*[\s*_`]*([01])(?![0-9])", t, re.IGNORECASE)
    if m is None and t:
        m = re.match(r"^[\s*_`]*([01])[\s*_`.]*$", t.splitlines()[-1])
    return int(m.group(1)) if m else None


def ok(rec: dict) -> bool:
    resp = rec.get("response") or {}
    return rec.get("error") is None and resp.get("stop_reason") in ("end_turn", "stop_sequence")


def _caches(p: dict) -> bool:
    return "cache_control" in json.dumps(p)


def _input_bytes(p: dict) -> int:
    return len(json.dumps({k: p.get(k) for k in ("system", "messages", "tools")}, ensure_ascii=False).encode("utf-8"))


def _digest(s: str) -> dict:
    return {"sha256": hashlib.sha256(s.encode("utf-8")).hexdigest(), "chars": len(s)}


def _hide_prompt(p: dict) -> dict:
    """The request with every prompt string replaced by its SHA-256 and length (store_prompts=False)."""
    q = json.loads(json.dumps(p))
    if isinstance(q.get("system"), str):
        q["system"] = _digest(q["system"])
    elif isinstance(q.get("system"), list):
        for b in q["system"]:
            if "text" in b:
                b["text"] = _digest(b["text"])
    for m in q.get("messages", []):
        if isinstance(m.get("content"), str):
            m["content"] = _digest(m["content"])
        elif isinstance(m.get("content"), list):
            for b in m["content"]:
                if b.get("type") == "text":
                    b["text"] = _digest(b["text"])
    return q


class Run:
    """One named run: a gzipped JSONL file of recorded requests and responses, data/runs/<name>.jsonl.gz."""

    def __init__(self, name: str, live: bool = False, keep_thinking: bool = False, store_prompts: bool = True):
        """keep_thinking=True records thinking blocks with their signatures, which a multi-turn tool-use
        conversation must send back unchanged; otherwise signatures are replaced by their length.

        store_prompts=False records each prompt string as its SHA-256 and length instead of its text. Use it
        only when the script rebuilds every prompt exactly from pinned, hash-checked inputs: replay still
        checks the full request (the record's key is the hash of the full parameters), so a rebuilt prompt
        that differs by one character is an error. It keeps run files with long prompts small."""
        if not name.replace("-", "").replace("_", "").isalnum():
            raise ValueError("run names: letters, digits, '-' and '_'")
        self.name = name
        self.live = live
        self.keep_thinking = keep_thinking
        self.store_prompts = store_prompts
        self.path = RUNS / f"{name}.jsonl.gz"
        self.records: dict[str, dict] = {}
        if self.path.exists():
            with gzip.open(self.path, "rt", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        r = json.loads(line)
                        self.records[r["custom_id"]] = r  # the last record of an id wins

    # ---- helpers
    def _pending_files(self) -> list:
        """Pending batches of this run: data/runs/<name>.pending-<batch id>.json (and the older <name>.pending.json)."""
        return sorted(RUNS.glob(f"{self.name}.pending-*.json")) + sorted(RUNS.glob(f"{self.name}.pending.json"))

    def _append(self, rec: dict, flush: bool = True) -> None:
        if not self.store_prompts:
            rec = dict(rec, request=_hide_prompt(rec["request"]), prompts_stored=False)
        self.records[rec["custom_id"]] = rec
        if flush:
            self.flush()

    def flush(self) -> None:
        RUNS.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(self.path.name + ".tmp")
        with gzip.GzipFile(tmp, "wb", mtime=0) as gz:
            for rec in self.records.values():
                gz.write((json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
        os.replace(tmp, self.path)
        if self.path.stat().st_size > MAX_RUN_FILE_BYTES:
            print(f"WARNING: {self.path.name} is {self.path.stat().st_size:,} bytes; keep run files small")

    def _reuse(self, cid: str, key: str):
        """A recorded response to exactly this request under another custom_id (same key), copied under cid."""
        for other in list(self.records.values()):
            if other["key"] == key and other.get("error") is None and other["custom_id"] != cid:
                rec = dict(other, custom_id=cid, reused_from=other["custom_id"])
                self.records[cid] = rec
                return rec
        return None

    def prune(self, keep: set) -> int:
        """Drop records whose custom_id is not in keep (requests a script no longer makes); returns how many."""
        drop = [c for c in self.records if c not in keep]
        for c in drop:
            del self.records[c]
        if drop:
            self.flush()
        return len(drop)

    def _have(self, cid: str, key: str):
        r = self.records.get(cid)
        if r is None or r["key"] != key:
            reused = self._reuse(cid, key)
            if reused is not None:
                return reused
        if r is None:
            return None
        if r["key"] != key:
            if not self.live:
                raise SystemExit(f"{self.name}/{cid}: the recorded request differs from this script's request; "
                                 "rerun with --live to record the new one")
            return None
        if r.get("error") is not None and self.live:
            return None  # an explicit live rerun retries recorded errors
        return r

    # ---- one request at full price
    def call(self, custom_id: str, **params) -> dict:
        p = _canon(params)
        key = _key(p)
        r = self._have(custom_id, key)
        if r is not None:
            return r
        if not self.live:
            raise SystemExit(f"{self.name}/{custom_id} is not recorded; run with --live to make the call")
        import anthropic

        client = _get_client()
        ct_args = {k: p[k] for k in ("messages", "system", "tools", "thinking") if k in p}
        n_in = client.messages.count_tokens(model=p["model"], **ct_args).input_tokens
        bound = bound_of(p["model"], n_in, p["max_tokens"], batch=False, caching=_caches(p))
        tag = f"{self.name}/{custom_id}/{_now()}"
        _reserve(tag, bound)
        msg = None
        err = None
        for attempt in range(4):
            try:
                raw = client.messages.with_raw_response.create(**p)
                msg = raw.parse()
                rid = raw.headers.get("request-id")
                break
            except (anthropic.RateLimitError, anthropic.InternalServerError) as e:
                status = getattr(e, "status_code", None)
                if status in (429, 529) and attempt < 3:
                    print(f"  retry {attempt + 1}/3 after {_err(e)}")
                    time.sleep(10 * (attempt + 1))
                    continue
                err = _err(e)
                break
            except anthropic.APIError as e:
                err = _err(e)
                break
        if msg is None:
            _settle(tag, self.name, 0.0, 0)
            rec = {"custom_id": custom_id, "key": key, "mode": "sync", "request": p, "response": None,
                   "error": err, "timestamp": _now(), "cost_usd": 0.0}
            self._append(rec)
            raise SystemExit(f"{self.name}/{custom_id}: {err}")
        resp = _response_dict(msg, rid, self.keep_thinking)
        usd = cost_of(p["model"], resp["usage"], batch=False)
        _settle(tag, self.name, usd, 1)
        rec = {"custom_id": custom_id, "key": key, "mode": "sync", "request": p, "response": resp,
               "error": None, "timestamp": _now(), "cost_usd": round(usd, 8)}
        self._append(rec)
        if resp["stop_reason"] in ("refusal", "max_tokens"):
            print(f"  NOTE {custom_id}: stop_reason {resp['stop_reason']}")
        return self.records[custom_id]

    # ---- many requests through the Message Batches API at half price
    def batch(self, items: list, poll_seconds: int = 30, wait: bool = True) -> dict:
        """items: list of (custom_id, params). Returns dict custom_id -> record (only those recorded).

        wait=False submits what is missing (or leaves an already pending batch alone) and returns at once;
        a later call with wait=True collects. Use it to have several batches processed at the same time."""
        canon = []
        seen = set()
        for cid, params in items:
            if cid in seen:
                raise ValueError(f"duplicate custom_id {cid}")
            seen.add(cid)
            p = _canon(params)
            canon.append((cid, p, _key(p)))
        missing = [(cid, p, k) for cid, p, k in canon if self._have(cid, k) is None]
        by_id = {cid: (p, k) for cid, p, k in canon}
        # pending batches of this run whose requests this call asks for (one file per submitted batch)
        mine = []
        for f in self._pending_files():
            pend = json.loads(f.read_text(encoding="utf-8"))
            if set(pend["custom_ids"]) & {cid for cid, _, _ in missing}:
                if not set(pend["custom_ids"]) <= set(by_id):
                    raise SystemExit(f"{self.name}: pending batch {pend['batch_id']} holds requests this call "
                                     "does not make; collect it with the call that made it")
                pend["path"] = str(f)
                mine.append(pend)
        if missing and not self.live:
            # replay never touches the API, not even to collect a pending batch (another process may be
            # collecting it); --live collects pending batches before sending anything new
            raise SystemExit(f"{self.name}: {len(missing)} of {len(canon)} requests are not recorded"
                             + (f" ({len(mine)} batch(es) pending)" if mine else "")
                             + "; run with --live to send or collect them")
        for pend in (mine if wait else []):
            print(f"{self.name}: collecting pending batch {pend['batch_id']} (submitted {pend['submitted']})")
            self._collect(pend, by_id, poll_seconds)
        if mine and wait:
            missing = [(cid, p, k) for cid, p, k in canon if self._have(cid, k) is None]
            if missing and not self.live:
                raise SystemExit(f"{self.name}: {len(missing)} requests still not recorded")
        if missing and (wait or not mine):
            client = _get_client()
            # conservative bound: count the largest prompt exactly, scale the others by UTF-8 bytes
            big = max(missing, key=lambda t: _input_bytes(t[1]))
            ct_args = {k: big[1][k] for k in ("messages", "system", "tools", "thinking") if k in big[1]}
            n_big = client.messages.count_tokens(model=big[1]["model"], **ct_args).input_tokens
            per_byte = n_big / max(1, _input_bytes(big[1]))
            bound = math.fsum(
                bound_of(p["model"], math.ceil(1.25 * per_byte * _input_bytes(p)) + 50, p["max_tokens"], batch=True,
                         caching=_caches(p))
                for _, p, _ in missing)
            tag = f"{self.name}/batch/{_now()}"
            _reserve(tag, bound)
            reqs = [{"custom_id": cid, "params": p} for cid, p, _ in missing]
            try:
                b = client.messages.batches.create(requests=reqs)
            except Exception as e:
                _settle(tag, self.name, 0.0, 0)
                raise SystemExit(f"{self.name}: batch not created: {_err(e)}")
            pend = {"batch_id": b.id, "submitted": _now(), "reservation": tag, "bound_usd": round(bound, 6),
                    "custom_ids": [cid for cid, _, _ in missing]}
            RUNS.mkdir(parents=True, exist_ok=True)
            f = RUNS / f"{self.name}.pending-{b.id}.json"
            f.write_text(json.dumps(pend, indent=1) + "\n", encoding="utf-8")
            pend["path"] = str(f)
            print(f"{self.name}: submitted batch {b.id} with {len(missing)} requests (bound ${bound:.4f})")
            if wait:
                self._collect(pend, by_id, poll_seconds)
        return {cid: self.records[cid] for cid, _, k in canon if cid in self.records and self.records[cid]["key"] == k}

    def _collect(self, pend: dict, by_id: dict, poll_seconds: int = 30) -> None:
        client = _get_client()
        bid = pend["batch_id"]
        while True:
            b = client.messages.batches.retrieve(bid)
            if b.processing_status == "ended":
                break
            c = b.request_counts
            print(f"  {bid}: {b.processing_status}, processing {c.processing}, succeeded {c.succeeded}, "
                  f"errored {c.errored}")
            time.sleep(poll_seconds)
        total = []
        n = 0
        for res in client.messages.batches.results(bid):
            cid = res.custom_id
            if cid not in by_id:
                if res.result.type == "succeeded":  # sent but no longer asked for: billed all the same
                    m = res.result.message
                    total.append(cost_of(m.model, m.to_dict()["usage"], batch=True))
                    print(f"  {cid}: not requested by this script any more; cost counted, response not kept")
                continue
            p, k = by_id[cid]
            if res.result.type == "succeeded":
                resp = _response_dict(res.result.message, None, self.keep_thinking)
                usd = cost_of(p["model"], resp["usage"], batch=True)
                total.append(usd)
                n += 1
                rec = {"custom_id": cid, "key": k, "mode": "batch", "batch_id": bid, "request": p,
                       "response": resp, "error": None, "timestamp": _now(), "cost_usd": round(usd, 8)}
                if resp["stop_reason"] in ("refusal", "max_tokens"):
                    print(f"  NOTE {cid}: stop_reason {resp['stop_reason']}")
            else:
                detail = res.result.type
                if res.result.type == "errored":
                    try:
                        detail = f"errored: {res.result.error.error.type}: {res.result.error.error.message}"
                    except Exception:
                        detail = "errored"
                rec = {"custom_id": cid, "key": k, "mode": "batch", "batch_id": bid, "request": p,
                       "response": None, "error": detail, "timestamp": _now(), "cost_usd": 0.0}
                print(f"  {cid}: {detail}")
            self._append(rec, flush=False)
        self.flush()
        _settle(pend["reservation"], self.name, math.fsum(total), n)
        Path(pend["path"]).unlink()
        print(f"{self.name}: batch {bid} collected, {n} succeeded, cost ${math.fsum(total):.4f}")

    def cost(self) -> float:
        return math.fsum(r.get("cost_usd") or 0.0 for r in self.records.values())


# --------------------------------------------------------------------------------------------- CLI


def _smoke(live: bool) -> None:
    run = Run("smoke-haiku", live=live)
    rec = run.call("smoke-1", model=HAIKU, max_tokens=256, effort="low",
                   messages=[{"role": "user", "content": "Reply with the single word: ready"}])
    r = rec["response"]
    print("model", r["model"], "| stop_reason", r["stop_reason"], "| text", repr(text(rec)))
    print("usage", json.dumps(r["usage"], sort_keys=True))
    print(f"cost ${rec['cost_usd']:.8f}")


if __name__ == "__main__":
    if "--smoke" in sys.argv:
        _smoke(live_flag())
    led = spend()
    if "--spend" in sys.argv or "--smoke" in sys.argv:
        print(f"ledger: total ${led['total_usd']:.6f} of cap ${CAP_USD:.2f}; reserved "
              f"${math.fsum(led['reserved'].values()):.4f}")
        for name, r in sorted(led["runs"].items()):
            print(f"  {name:40s} ${r['usd']:.6f}  ({r['requests']} requests)")
