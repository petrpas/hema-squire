"""A minimum-cost flow, for the draw's even spread under wave bars (design
draw-teams-apart D3). Standard library only, and deterministic: arcs are
scanned in the order they were added.
"""

import heapq
from dataclasses import dataclass


@dataclass
class _Arc:
    to: int
    capacity: int
    cost: int
    # index of the opposite arc in the graph's arc list
    back: int


class Flow:
    """Nodes are added first to last along the arcs: every arc leads from an
    earlier node to a later one, so a negative cost is allowed."""

    def __init__(self) -> None:
        self._arcs: list[_Arc] = []
        self._out: list[list[int]] = []

    def node(self) -> int:
        self._out.append([])
        return len(self._out) - 1

    def arc(self, start: int, end: int, capacity: int, cost: int = 0) -> int:
        if start >= end:
            raise ValueError("an arc leads to a later node")
        index = len(self._arcs)
        self._arcs.append(_Arc(end, capacity, cost, index + 1))
        self._arcs.append(_Arc(start, 0, -cost, index))
        self._out[start].append(index)
        self._out[end].append(index + 1)
        return index

    def sent(self, arc: int) -> int:
        """What flows through an arc."""
        return self._arcs[self._arcs[arc].back].capacity

    def send(self, source: int, sink: int, amount: int) -> int:
        """Sends up to `amount` at the least cost; how much went through."""
        potential = self._start(source)
        sent = 0
        while sent < amount:
            path = self._cheapest(source, sink, potential)
            if path is None:
                break
            step = min([amount - sent, *(self._arcs[i].capacity for i in path)])
            for i in path:
                self._arcs[i].capacity -= step
                self._arcs[self._arcs[i].back].capacity += step
            sent += step
        return sent

    def _start(self, source: int) -> list[int]:
        """Each node's distance from the source; one pass, since arcs lead
        to later nodes. An unreachable node never becomes reachable."""
        reached: list[int | None] = [None] * len(self._out)
        reached[source] = 0
        for node, out in enumerate(self._out):
            here = reached[node]
            if here is None:
                continue
            for i in out:
                arc = self._arcs[i]
                if arc.capacity <= 0:
                    continue
                there = reached[arc.to]
                if there is None or here + arc.cost < there:
                    reached[arc.to] = here + arc.cost
        return [0 if d is None else d for d in reached]

    def _cheapest(self, source: int, sink: int, potential: list[int]) -> list[int] | None:
        """The arcs of a cheapest path with room left, by Dijkstra on costs
        the potentials keep non-negative; the potentials are updated."""
        best: dict[int, int] = {source: 0}
        came: dict[int, int] = {}
        done: set[int] = set()
        queue = [(0, source)]
        while queue:
            distance, node = heapq.heappop(queue)
            if node in done:
                continue
            done.add(node)
            if node == sink:
                break
            for i in self._out[node]:
                arc = self._arcs[i]
                if arc.capacity <= 0 or arc.to in done:
                    continue
                there = distance + arc.cost + potential[node] - potential[arc.to]
                if arc.to not in best or there < best[arc.to]:
                    best[arc.to] = there
                    came[arc.to] = i
                    heapq.heappush(queue, (there, arc.to))
        if sink not in done:
            return None
        reach = best[sink]
        for node in range(len(potential)):
            potential[node] += min(best.get(node, reach), reach)
        path: list[int] = []
        node = sink
        while node != source:
            path.append(came[node])
            node = self._arcs[self._arcs[came[node]].back].to
        return path
