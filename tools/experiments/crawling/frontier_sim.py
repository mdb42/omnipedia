"""A Mercator-style URL frontier, traced on a small example. Standard library only.

Used by the library pages crawler-architecture (trace table) and crawler-politeness (timeline figure)
and the demo app/static/wiki/demos/mercator-frontier.js, which implements the same rules and
must print the same trace.

Rules (Manning, Raghavan and Schuetze 2008, section 20.2.3, simplified to be deterministic):
  * F = 2 front queues, priority 1 (high) and 2 (low). The selector takes from the front queues in
    the repeating pattern 1, 1, 2 (twice as often from the high queue), skipping an empty queue.
  * B = 3 back queues, each holding URLs of one host. A heap holds each back queue keyed by the
    earliest time its host may be contacted again.
  * One crawler thread. It takes the back queue at the top of the heap (ties: lower queue number),
    waits until that time, fetches one URL (taking the host's fetch time), and puts the queue back
    with time = end of fetch + 10 x fetch time.
  * When a back queue becomes empty it is refilled: the selector pulls URLs from the front queues;
    a URL whose host already has a back queue is appended there; the first URL whose host has none
    claims the empty queue, which becomes available at once.
Fetch times (seconds) are fixed per host so the example can be redone by hand.

Run:  python frontier_sim.py
"""
import heapq

FETCH = {"a.com": 0.2, "b.org": 0.5, "c.net": 0.1, "d.edu": 0.3}
FRONT = {1: ["a.com/1", "b.org/1", "a.com/2", "c.net/1", "a.com/3"],
         2: ["d.edu/1", "b.org/2", "c.net/2", "d.edu/2"]}
B = 3
PATTERN = [1, 1, 2]
FACTOR = 10


class Frontier:
    def __init__(self, front=FRONT, nback=B):
        self.front = {k: list(v) for k, v in front.items()}
        self.back = [[] for _ in range(nback)]
        self.host_of = [None] * nback          # which host each back queue serves
        self.heap = []                          # (time, queue)
        self.sel = 0                            # position in PATTERN
        self.now = 0.0
        self.host_next = {}                     # earliest next contact time of every host seen
        self.log = []
        for q in range(nback):
            self.refill(q)

    def select_front(self):
        """Next URL from the front queues, following the 1, 1, 2 pattern and skipping empty queues."""
        for _ in range(len(PATTERN)):
            k = PATTERN[self.sel % len(PATTERN)]
            self.sel += 1
            if self.front[k]:
                return self.front[k].pop(0), k
        return None, None

    def refill(self, q):
        self.host_of[q] = None
        while True:
            url, k = self.select_front()
            if url is None:
                return                               # front queues exhausted; queue stays idle
            host = url.split("/")[0]
            if host in self.host_of:
                self.back[self.host_of.index(host)].append(url)
                continue
            self.host_of[q] = host
            self.back[q].append(url)
            # available now, unless the host was fetched recently and its delay has not passed
            heapq.heappush(self.heap, (round(max(self.now, self.host_next.get(host, 0.0)), 6), q))
            return

    def step(self):
        if not self.heap:
            return None
        t, q = heapq.heappop(self.heap)
        start = max(self.now, t)
        wait = start - self.now
        url = self.back[q].pop(0)
        host = self.host_of[q]
        d = FETCH[host]
        self.now = start + d
        nxt = round(self.now + FACTOR * d, 6)
        self.host_next[host] = nxt
        rec = dict(start=round(start, 6), end=round(self.now, 6), queue=q, host=host, url=url,
                   idle=round(wait, 6), next=nxt)
        if self.back[q]:
            heapq.heappush(self.heap, (nxt, q))
        else:
            # the host has no more URLs: its queue is refilled with a new host, available now
            self.refill(q)
            rec["refill"] = self.host_of[q]
        self.log.append(rec)
        return rec


def run(nback=B):
    fr = Frontier(nback=nback)
    init = [(q, fr.host_of[q], list(fr.back[q])) for q in range(nback)]
    rest = {k: list(v) for k, v in fr.front.items()}
    while fr.step():
        pass
    return init, rest, fr.log


if __name__ == "__main__":
    init, rest, log = run()
    print("initial back queues:")
    for q, h, urls in init:
        print(f"  queue {q + 1}: {h:6s} {urls}")
    print("front queues left after the initial fill:", rest)
    print(f"{'step':>4} {'start':>6} {'end':>6} {'idle':>5} queue url       next   refill")
    busy = 0
    for i, r in enumerate(log, 1):
        busy += r["end"] - r["start"]
        print(f"{i:4d} {r['start']:6.1f} {r['end']:6.1f} {r['idle']:5.1f}   {r['queue'] + 1}   {r['url']:9s} {r['next']:6.1f}  {r.get('refill', '') or ''}")
    total = log[-1]["end"]
    print(f"{len(log)} fetches in {total:.1f} s; thread busy {busy:.1f} s ({busy / total:.0%})")
    # gaps between consecutive requests to each host
    for h in FETCH:
        times = [(r["start"], r["end"]) for r in log if r["host"] == h]
        gaps = [round(times[i + 1][0] - times[i][1], 3) for i in range(len(times) - 1)]
        print(f"  {h}: {len(times)} fetches, gaps between them {gaps} (required {FACTOR * FETCH[h]:.1f})")
    print("with other numbers of back queues (the demo's selector):")
    for nb in (1, 2, 3, 4):
        _, _, lg = run(nb)
        b = sum(r["end"] - r["start"] for r in lg)
        print(f"  B = {nb}: {len(lg)} fetches in {lg[-1]['end']:.1f} s, thread busy {b / lg[-1]['end']:.0%}")

    # ------------------------------------------------------------------------------------------
    print('\n== Reference pass (Nov 2026)')
    # the trace of the article, restated
    init, rest, log = run()
    assert [(r["url"], r["start"], r["end"], r["next"]) for r in log] == [
        ("a.com/1", 0.0, 0.2, 2.2), ("b.org/1", 0.2, 0.7, 5.7), ("d.edu/1", 0.7, 1.0, 4.0),
        ("c.net/1", 1.0, 1.1, 2.1), ("c.net/2", 2.1, 2.2, 3.2), ("a.com/2", 2.2, 2.4, 4.4),
        ("d.edu/2", 4.0, 4.3, 7.3), ("a.com/3", 4.4, 4.6, 6.6), ("b.org/2", 5.7, 6.2, 11.2)]
    busy = sum(r["end"] - r["start"] for r in log)
    assert abs(busy - 2.4) < 1e-9 and round(busy / 6.2, 2) == 0.39
    for nb in (3, 4):
        lg = run(nb)[2]
        assert lg[-1]["end"] == 6.2

    # Worked problem: the earliest possible finish. A host with n URLs and fetch time d cannot finish
    # before n d + (n - 1) 10 d, whatever the frontier does.
    count = {}
    for urls in FRONT.values():
        for u in urls:
            count[u.split("/")[0]] = count.get(u.split("/")[0], 0) + 1
    bound = {h: round(n * FETCH[h] + (n - 1) * FACTOR * FETCH[h], 6) for h, n in count.items()}
    print("per-host lower bounds on the finish time:", bound, "-> crawl cannot end before", max(bound.values()))
    assert bound == {"a.com": 4.6, "b.org": 6.0, "c.net": 1.2, "d.edu": 3.6}
    # fetching b.org first attains the bound
    first = {1: ["b.org/1", "a.com/1", "a.com/2", "c.net/1", "a.com/3"], 2: FRONT[2]}
    fr = Frontier(front=first)
    while fr.step():
        pass
    print("with b.org/1 first:", [(r["url"], r["start"], r["end"]) for r in fr.log])
    assert fr.log[-1]["end"] == 6.0 and fr.log[0]["url"] == "b.org/1"
    assert round(sum(r["end"] - r["start"] for r in fr.log) / 6.0, 2) == 0.40

    # Worked problem: the same nine URLs with a wait of 5 times the fetch instead of 10
    FACTOR = 5
    lg5 = run()[2]
    b5 = sum(r["end"] - r["start"] for r in lg5)
    print(f"wait factor 5: finishes at {lg5[-1]['end']} s, busy {b5:.1f} s ({b5 / lg5[-1]['end']:.0%})")
    print("  ", [(r["url"], r["start"], r["end"]) for r in lg5])
    assert lg5[-1]['end'] == 3.7 and round(b5 / 3.7, 2) == 0.65 and lg5[-1]['url'] == 'b.org/2'
    assert round(2 * 0.5 + 5 * 0.5, 6) == 3.5          # b.org's lower bound at factor 5
    FACTOR = 10

    # Hosts needed to keep one thread busy (page crawler-politeness, after Exercise 20.3 of Manning, Raghavan
    # and Schuetze 2008):
    # n hosts, each with unlimited URLs and the same fetch time d, wait k d after each fetch, one thread.
    def busy_share(n, k=10, d=0.2, fetches=5000):
        due = [0.0] * n
        now = busy_t = 0.0
        for _ in range(fetches):
            i = min(range(n), key=lambda j: due[j])
            now = max(now, due[i]) + d
            busy_t += d
            due[i] = now + k * d
        return busy_t / now
    for n in (1, 3, 6, 11, 12, 20):
        print(f"  {n:2d} hosts: thread busy {busy_share(n):.3f} of the time (min(1, n/11) = {min(1, n / 11):.3f})")
        assert abs(busy_share(n) - min(1, n / 11)) < 2e-3
    assert round(3 / 11, 3) == 0.273

    # The same model when each URL also costs the thread c seconds of other work (parsing, link extraction)
    # after its fetch, during which the host's wait runs: n hosts keep the thread busy if n >= 11 d / (d + c).
    def busy_with_work(n, c, k=10, d=0.3, urls=6000):
        due = [0.0] * n
        now = fetch_t = work_t = 0.0
        for _ in range(urls):
            i = min(range(n), key=lambda j: due[j])
            now = max(now, due[i]) + d
            due[i] = now + k * d
            now += c
            fetch_t += d; work_t += c
        return (fetch_t + work_t) / now, fetch_t / now
    d_ = 0.3
    for n, c in ((3, 8 * d_ / 3), (3, d_), (3, 4 * d_), (11, 0.0)):
        tot, fet = busy_with_work(n, c)
        print(f"  {n} hosts, other work c = {c / d_:.2f} d: thread busy {tot:.3f}, fetching {fet:.3f}")
    tot, fet = busy_with_work(3, 8 * d_ / 3)
    assert abs(tot - 1) < 2e-3 and abs(fet - 3 / 11) < 2e-3
    tot, fet = busy_with_work(3, d_)                      # less other work: three hosts no longer suffice
    assert abs(tot - 6 / 11) < 2e-3

    # ------------------------------------------------------------------------------------------
    # Checks added for the pages crawler-architecture and crawler-politeness (21 December 2026).
    # Each page number is the unrounded value rounded as the page prints it.
    init, rest, log = run()
    # initial fill and the trace table's queues and refills
    assert [(q + 1, h, u) for q, h, u in init] == [(1, "a.com", ["a.com/1"]), (2, "b.org", ["b.org/1"]),
                                                   (3, "d.edu", ["d.edu/1"])]
    assert [r["queue"] + 1 for r in log] == [1, 2, 3, 2, 2, 1, 2, 1, 3]
    assert [r.get("refill") for r in log] == ["a.com", "c.net", "b.org", "c.net", "d.edu", None, None, None, None]
    # idle stretches named in the step notes: 1.1-2.1, 2.4-4.0, 4.3-4.4, 4.6-5.7
    idle = [(a["end"], b["start"]) for a, b in zip(log, log[1:]) if b["start"] > a["end"]]
    assert idle == [(1.1, 2.1), (2.4, 4.0), (4.3, 4.4), (4.6, 5.7)]
    # per-host gaps: b.org 5.0, a.com 2.0 and 2.0; a.com contacted at 0.0, 2.2 and 4.4
    def gaps(h):
        t = [(r["start"], r["end"]) for r in log if r["host"] == h]
        return [round(t[i + 1][0] - t[i][1], 3) for i in range(len(t) - 1)]
    assert gaps("b.org") == [5.0] and gaps("a.com") == [2.0, 2.0]
    assert [r["start"] for r in log if r["host"] == "a.com"] == [0.0, 2.2, 4.4]
    # B = 1 to 4: end times, busy and idle shares
    by_b = {}
    for nb in (1, 2, 3, 4):
        lg = run(nb)[2]
        b = sum(r["end"] - r["start"] for r in lg)
        by_b[nb] = (lg[-1]["end"], b / lg[-1]["end"])
    print("ends and busy shares by back queues:", {k: (e, round(f, 4)) for k, (e, f) in by_b.items()})
    assert by_b[1][0] == 6.8 and round(100 * by_b[1][1]) == 35 and round(100 * (1 - by_b[1][1])) == 65
    for nb in (2, 3, 4):
        assert by_b[nb][0] == 6.2 and round(100 * by_b[nb][1]) == 39 and round(100 * (1 - by_b[nb][1])) == 61
    # Problem 4: the share of a host's time rises from 1/11 to 1/6 with a wait of 5 times the fetch
    assert round(1 / 11, 3) == 0.091 and round(1 / (5 + 1), 3) == 0.167
    # hosts-per-thread simulation, rounded as the page prints it
    assert round(busy_share(1), 3) == 0.091 and round(busy_share(3), 3) == 0.273 and round(busy_share(6), 3) == 0.546
    assert all(round(busy_share(n), 3) == 1.0 for n in (11, 12, 20)) and round(6 / 11, 3) == 0.545
    assert round(100 * 3 / 11) == 27 and round(8 / 3, 1) == 2.7
    tot, fet = busy_with_work(3, d_)
    assert round(tot, 3) == 0.546
    tot, fet = busy_with_work(3, 8 * d_ / 3)
    assert round(tot, 3) == 1.0 and round(fet, 3) == 0.273
    # Croft, Metzler and Strohman's scale: 100 pages a second, one contact per server every 30 s
    assert 100 * 30 == 3000
