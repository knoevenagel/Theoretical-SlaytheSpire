"""TSTS 逐张出牌核算。直接用 Python 3.10+ 运行本文件，无需第三方库。"""

from collections import Counter
from itertools import product

H = ("全息A+", "全息B+")
X, Y, W = "晕眩", "不死", "伤口"
TOOLS = ("内核加速+", "高速脱离", "内存清理", "强撑", "打击")


class Battle:
    def __init__(self):
        self.plays = self.hits = 0
        self.replay = {h: 0 for h in H}
        self.exhaust = Counter()
        # 第 1 回合抽五张后原样弃掉。第 2 回合抽完其余五张，以后不抽牌。
        draw = [*TOOLS, *H, "重构", "重构", Y]
        self.discard = Counter(draw[:5])
        self.hand = draw[5:]
        self.energy = 4
        self.max_hand = 0  # 四张上界只在启动完成后适用
        self.max_energy = 4
        for h in H:
            self.play("重构", h)
        self.play(H[0], "内核加速+", "强撑")
        self.play("内核加速+")
        self.play("强撑")
        assert self.plays == 5 and self.exhaust == Counter({"重构": 2})
        assert self.replay == {h: 1 for h in H} and self.discard["虚空"] == 1
        assert self.state() == (1, 0, 0)

    def has(self, card):
        return self.discard[card] > 0

    def play(self, card, *targets):
        """一次手动出牌。全息每次结算取一张，所有结算完成后才弃牌。"""
        assert card in self.hand
        self.hand.remove(card)
        cost = 0 if card in ("内核加速+", "高速脱离", Y) else 1
        self.energy -= cost + self.replay.get(card, 0)
        assert self.energy >= 0
        self.plays += 1
        if card == "重构":
            h, = targets
            assert h in H and h in self.hand
            self.replay[h] += 1
            self.exhaust[card] += 1
            return
        if card in H:
            assert len(targets) == 1 + self.replay[card]
            for z in targets:
                assert self.has(z) and len(self.hand) < 10
                self.discard[z] -= 1
                self.hand.append(z)
        elif card == "内核加速+":
            self.energy += 3
            self.discard["虚空"] += 1
        elif card == "高速脱离":
            self.discard[X] += 1
        elif card == Y:
            self.discard[Y] += 1  # 复制品，原牌在下方另计
        elif card == "强撑":
            self.discard[W] += 2
        elif card == "内存清理":
            z, = targets
            self.hand.remove(z)
            self.exhaust[z] += 1
        elif card == "打击":
            self.hits += 1
        else:
            raise ValueError(card)
        self.discard[card] += 1
        self.max_energy = max(self.max_energy, self.energy)
        if self.plays >= 5:
            self.max_hand = max(self.max_hand, len(self.hand))
        assert self.max_hand <= 4 and self.max_energy <= 7

    def retrieve(self, z):
        a, b = H if H[0] in self.hand else H[::-1]
        self.play(a, b, z)

    def charge(self, cost):
        assert self.energy == 2
        for _ in range(cost):
            self.retrieve("内核加速+")
            self.play("内核加速+")

    def add(self, z):
        self.charge(2 if z in (X, Y) else 3)
        if z == Y:
            self.play(Y)
            self.retrieve(Y)
        else:
            card = {X: "高速脱离", W: "强撑", "打击": "打击"}[z]
            self.retrieve(card)
            self.play(card)

    def delete(self, z):
        self.charge(5)
        self.retrieve(z)
        self.retrieve("内存清理")
        self.play("内存清理", z)

    def state(self):
        """仅供核验。执行指令时从不读取这些数值。"""
        a, b = H if H[0] in self.hand else H[::-1]
        assert self.energy == 2 and sorted(self.hand) == sorted([a, Y])
        d = self.discard
        assert d[a] == 0 and all(d[c] == 1 for c in (*TOOLS, b))
        assert d[W] % 2 == 0
        return d[W] // 2, d[X], d[Y]

    def step(self, program):
        # 依次展开至多五个读指令分支，不读取伤口总数。
        for op, z, jump, zero in program:
            self.delete(W)
            self.delete(W)
            if not self.has(W):
                break
        else:
            raise ValueError("行号越界")
        if op == "+":
            self.add(z)
        elif op == "-":
            if self.has(z):
                self.delete(z)
            else:
                jump = zero
        else:
            assert op == "out"
        for _ in range(jump):
            self.add(W)
        if op == "out":  # 先写回行号，最后才打击
            self.add("打击")


def check_steps():
    cases = 0
    for x, y, q, j, op, z in product(range(4), range(4), range(1, 6),
                                     range(1, 6), "+-", (X, Y)):
        b = Battle()
        for marker in [X] * x + [Y] * y + [W] * (q - 1):
            b.add(marker)
        assert b.state() == (q, x, y)
        start = b.plays
        program = [("out", None, 1, None)] * 5
        program[q - 1] = (op, z, j, 1)
        b.step(program)
        value = x if z == X else y
        delta = 1 if op == "+" else (-1 if value else 0)
        target = j if delta else 1
        expected = (target, x + delta * (z == X), y + delta * (z == Y))
        assert b.state() == expected and b.hits == 0
        assert b.plays - start == 26*q + 8*target + {1: 6, -1: 13, 0: 0}[delta]
        cases += 1
    assert cases == 1600
    print(f"{cases} single-step checks passed")


# 四列依次为操作、标记、一般后继、条件减一的零分支。
PROGRAM = (("-", X, 3, 2), ("-", Y, 4, 5), ("+", Y, 1, None),
           ("+", X, 2, None), ("out", None, 1, None))


def check_cycles(n):
    b = Battle()
    for _ in range(n):
        b.add(X)
    for hit in (1, 2):
        start = b.plays
        while b.hits < hit:
            b.step(PROGRAM)
            assert b.plays - start <= 378*n + 280  # 核验用，不控制出牌
        assert b.state() == (1, n, 0) and b.hits == hit
        assert b.plays - start == 378*n + 280
    print(f"N={n}: 2 cycles, {b.plays - start} plays/cycle, "
          f"peak hand={b.max_hand}, peak energy={b.max_energy}")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("请关闭 -O，核算需要启用断言。")
    check_steps()
    for n in (0, 1, 2, 5, 10, 100):
        check_cycles(n)
