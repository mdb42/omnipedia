"""A Mercator-style URL frontier, traced on a small example. Standard library only.

Used by /wiki/crawler-architecture (trace table), /wiki/crawler-politeness (timeline figure)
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
