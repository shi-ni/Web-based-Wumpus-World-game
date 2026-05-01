import json
import random
from collections import deque

# -----------------------------
# Propositional Logic (AST)
# -----------------------------


class Sym:
    def __init__(self, name: str):
        self.type = "sym"
        self.name = name


class Not:
    def __init__(self, expr):
        self.type = "not"
        self.expr = expr


class And:
    def __init__(self, exprs):
        self.type = "and"
        self.exprs = exprs


class Or:
    def __init__(self, exprs):
        self.type = "or"
        self.exprs = exprs


class Implies:
    def __init__(self, left, right):
        self.type = "implies"
        self.left = left
        self.right = right


class Iff:
    def __init__(self, left, right):
        self.type = "iff"
        self.left = left
        self.right = right


def sym(name: str):
    return Sym(name)


def not_(expr):
    return Not(expr)


def and_(*exprs):
    flat = []
    for e in exprs:
        if isinstance(e, list):
            flat.extend(e)
        else:
            flat.append(e)

    merged = []
    for e in flat:
        if isinstance(e, And):
            merged.extend(e.exprs)
        else:
            merged.append(e)

    if len(merged) == 0:
        raise ValueError("and_() requires at least one operand")
    if len(merged) == 1:
        return merged[0]
    return And(merged)


def or_(*exprs):
    flat = []
    for e in exprs:
        if isinstance(e, list):
            flat.extend(e)
        else:
            flat.append(e)

    merged = []
    for e in flat:
        if isinstance(e, Or):
            merged.extend(e.exprs)
        else:
            merged.append(e)

    if len(merged) == 0:
        raise ValueError("or_() requires at least one operand")
    if len(merged) == 1:
        return merged[0]
    return Or(merged)


def implies(left, right):
    return Implies(left, right)


def iff(left, right):
    return Iff(left, right)


def is_literal(expr) -> bool:
    return isinstance(expr, Sym) or (isinstance(expr, Not) and isinstance(expr.expr, Sym))


def literal_to_string(expr) -> str:
    if isinstance(expr, Sym):
        return expr.name
    if isinstance(expr, Not) and isinstance(expr.expr, Sym):
        return "~" + expr.expr.name
    raise ValueError("Expected literal")


# -----------------------------
# CNF conversion
# -----------------------------


def eliminate_arrows(expr):
    if isinstance(expr, Sym):
        return expr
    if isinstance(expr, Not):
        return Not(eliminate_arrows(expr.expr))
    if isinstance(expr, And):
        return and_([eliminate_arrows(e) for e in expr.exprs])
    if isinstance(expr, Or):
        return or_([eliminate_arrows(e) for e in expr.exprs])
    if isinstance(expr, Implies):
        left = eliminate_arrows(expr.left)
        right = eliminate_arrows(expr.right)
        return or_(Not(left), right)
    if isinstance(expr, Iff):
        left = eliminate_arrows(expr.left)
        right = eliminate_arrows(expr.right)
        return and_(or_(Not(left), right), or_(Not(right), left))
    raise ValueError("Unknown node")


def to_nnf(expr):
    if isinstance(expr, Sym):
        return expr
    if isinstance(expr, And):
        return and_([to_nnf(e) for e in expr.exprs])
    if isinstance(expr, Or):
        return or_([to_nnf(e) for e in expr.exprs])
    if isinstance(expr, Not):
        inner = expr.expr
        if isinstance(inner, Sym):
            return expr
        if isinstance(inner, Not):
            return to_nnf(inner.expr)
        if isinstance(inner, And):
            return or_([to_nnf(Not(e)) for e in inner.exprs])
        if isinstance(inner, Or):
            return and_([to_nnf(Not(e)) for e in inner.exprs])
        raise ValueError("NNF: unexpected")
    raise ValueError("NNF: unexpected")


def distribute_or(a, b):
    if isinstance(a, And):
        return and_([distribute_or(x, b) for x in a.exprs])
    if isinstance(b, And):
        return and_([distribute_or(a, y) for y in b.exprs])
    return or_(a, b)


def distribute(expr):
    if isinstance(expr, Sym) or isinstance(expr, Not):
        return expr
    if isinstance(expr, And):
        return and_([distribute(e) for e in expr.exprs])
    if isinstance(expr, Or):
        parts = [distribute(e) for e in expr.exprs]
        acc = parts[0]
        for p in parts[1:]:
            acc = distribute_or(acc, p)
        return acc
    raise ValueError("CNF distribute: unexpected")


def to_cnf(expr):
    no_arrows = eliminate_arrows(expr)
    nnf = to_nnf(no_arrows)
    return distribute(nnf)


def cnf_to_clauses(cnf_expr):
    conjuncts = cnf_expr.exprs if isinstance(cnf_expr, And) else [cnf_expr]
    clauses = []
    for conj in conjuncts:
        disjuncts = conj.exprs if isinstance(conj, Or) else [conj]
        clause = []
        for d in disjuncts:
            if not is_literal(d):
                raise ValueError("CNF clause contains non-literal")
            clause.append(literal_to_string(d))
        clauses.append(clause)
    return clauses


# -----------------------------
# Resolution Refutation
# -----------------------------


def negate_literal(lit: str) -> str:
    return lit[1:] if lit.startswith("~") else "~" + lit


def normalize_clause(lits):
    s = set(lits)
    for lit in list(s):
        if negate_literal(lit) in s:
            return None  # tautology
    arr = sorted(s)
    return arr


def clause_key(clause):
    return "|".join(clause)


def store_clause(store, index, clause):
    key = clause_key(clause)
    if key in store:
        return key, False
    store[key] = clause
    for lit in clause:
        if lit not in index:
            index[lit] = set()
        index[lit].add(key)
    return key, True


def resolution_refutation(kb_clauses, support_clauses, max_steps=8000, max_clauses=12000):
    store = {}
    index = {}

    sos_queue = deque()
    sos_keys = set()

    # Load KB
    for clause in kb_clauses:
        norm = normalize_clause(clause)
        if norm is None:
            continue
        if len(norm) == 0:
            return {"unsat": True, "steps": 0, "aborted": False}
        store_clause(store, index, norm)

    # Load support
    for clause in support_clauses:
        norm = normalize_clause(clause)
        if norm is None:
            continue
        if len(norm) == 0:
            return {"unsat": True, "steps": 0, "aborted": False}
        key, _added = store_clause(store, index, norm)
        if key not in sos_keys:
            sos_keys.add(key)
            sos_queue.append(key)

    steps = 0

    while sos_queue:
        ci_key = sos_queue.popleft()
        ci = store.get(ci_key)
        if ci is None:
            continue

        for lit in ci:
            comp = negate_literal(lit)
            candidates = index.get(comp)
            if not candidates:
                continue

            for cj_key in list(candidates):
                if cj_key == ci_key:
                    continue
                cj = store.get(cj_key)
                if cj is None:
                    continue

                resolvent = [x for x in ci if x != lit] + [y for y in cj if y != comp]
                norm = normalize_clause(resolvent)
                if norm is None:
                    continue

                steps += 1
                if steps > max_steps:
                    return {"unsat": False, "steps": steps, "aborted": True}

                if len(norm) == 0:
                    return {"unsat": True, "steps": steps, "aborted": False}

                if len(store) > max_clauses:
                    return {"unsat": False, "steps": steps, "aborted": True}

                key, added = store_clause(store, index, norm)
                if added and key not in sos_keys:
                    sos_keys.add(key)
                    sos_queue.append(key)

    return {"unsat": False, "steps": steps, "aborted": False}


def resolution_entails(kb_clauses, query_literal: str, max_steps=2500, max_clauses=9000):
    support = [[negate_literal(query_literal)]]
    result = resolution_refutation(kb_clauses, support, max_steps=max_steps, max_clauses=max_clauses)
    return {"entailed": bool(result["unsat"]), "steps": int(result["steps"]), "aborted": bool(result["aborted"])}


# -----------------------------
# Knowledge Base
# -----------------------------


class KnowledgeBase:
    def __init__(self):
        self._clauses = []
        self._keys = set()

    @property
    def clauses(self):
        return [list(c) for c in self._clauses]

    def _add_clause(self, lits):
        norm = normalize_clause(lits)
        if norm is None:
            return
        key = clause_key(norm)
        if key in self._keys:
            return
        self._keys.add(key)
        self._clauses.append(norm)

    def tell(self, formula):
        cnf = to_cnf(formula)
        clauses = cnf_to_clauses(cnf)
        for c in clauses:
            self._add_clause(c)

    def tell_literal(self, literal: str):
        self._add_clause([literal])

    def tell_symbol(self, symbol_name: str, is_true: bool):
        self.tell_literal(symbol_name if is_true else "~" + symbol_name)

    def entails(self, query_literal: str, max_steps=2500, max_clauses=9000):
        return resolution_entails(self._clauses, query_literal, max_steps=max_steps, max_clauses=max_clauses)


# -----------------------------
# Wumpus World Environment
# -----------------------------


def cell_id(r: int, c: int) -> str:
    return f"{r},{c}"


def parse_cell_id(s: str):
    r_s, c_s = s.split(",")
    return int(r_s), int(c_s)


class WumpusWorld:
    def __init__(self, rows: int, cols: int, pit_probability: float):
        self.rows = rows
        self.cols = cols
        self.pit_probability = pit_probability
        self.start = (1, 1)

        self.pits = set()
        self.wumpus = None

        self._generate()

    def in_bounds(self, r: int, c: int) -> bool:
        return 1 <= r <= self.rows and 1 <= c <= self.cols

    def neighbors(self, r: int, c: int):
        dirs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        out = []
        for dr, dc in dirs:
            rr = r + dr
            cc = c + dc
            if self.in_bounds(rr, cc):
                out.append((rr, cc))
        return out

    def _generate(self):
        self.pits.clear()
        self.wumpus = None

        candidates = []
        for r in range(1, self.rows + 1):
            for c in range(1, self.cols + 1):
                if (r, c) == self.start:
                    continue
                candidates.append((r, c))

        self.wumpus = random.choice(candidates)

        for (r, c) in candidates:
            if (r, c) == self.wumpus:
                continue
            if random.random() < self.pit_probability:
                self.pits.add((r, c))

    def has_pit(self, r: int, c: int) -> bool:
        return (r, c) in self.pits

    def has_wumpus(self, r: int, c: int) -> bool:
        return (r, c) == self.wumpus

    def percepts_at(self, r: int, c: int):
        neigh = self.neighbors(r, c)
        breeze = any(self.has_pit(rr, cc) for rr, cc in neigh)
        stench = any(self.has_wumpus(rr, cc) for rr, cc in neigh)
        return {"breeze": bool(breeze), "stench": bool(stench)}


# -----------------------------
# Logic Agent
# -----------------------------


def pit_sym(r: int, c: int) -> str:
    return f"P_{r}_{c}"


def wumpus_sym(r: int, c: int) -> str:
    return f"W_{r}_{c}"


def breeze_sym(r: int, c: int) -> str:
    return f"B_{r}_{c}"


def stench_sym(r: int, c: int) -> str:
    return f"S_{r}_{c}"


class LogicAgent:
    def __init__(self, world: WumpusWorld):
        self.world = world
        self.kb = KnowledgeBase()

        self.pos = world.start
        self.visited = set()
        self.proven_safe = set()
        self.proven_hazard = set()

        self.inference_steps = 0
        self.current_percepts = {"breeze": False, "stench": False}
        self.status = "ready"

        self._init_kb()
        self.reset()

    def _init_kb(self):
        # Static rules for every cell.
        for r in range(1, self.world.rows + 1):
            for c in range(1, self.world.cols + 1):
                neigh = self.world.neighbors(r, c)

                pit_neighbors = [sym(pit_sym(rr, cc)) for (rr, cc) in neigh]
                w_neighbors = [sym(wumpus_sym(rr, cc)) for (rr, cc) in neigh]

                self.kb.tell(iff(sym(breeze_sym(r, c)), or_(pit_neighbors)))
                self.kb.tell(iff(sym(stench_sym(r, c)), or_(w_neighbors)))
                # Not both pit and wumpus.
                self.kb.tell(or_(not_(sym(pit_sym(r, c))), not_(sym(wumpus_sym(r, c)))))

    def reset(self):
        self.pos = self.world.start
        self.visited = {cell_id(*self.pos)}
        self.proven_safe.clear()
        self.proven_hazard.clear()
        self.inference_steps = 0
        self.status = "alive"

        r, c = self.pos
        self.kb.tell_literal("~" + pit_sym(r, c))
        self.kb.tell_literal("~" + wumpus_sym(r, c))

        self._sense_and_tell(r, c)
        self._update_frontier_knowledge()

    def _sense_and_tell(self, r: int, c: int):
        p = self.world.percepts_at(r, c)
        self.current_percepts = p
        self.kb.tell_symbol(breeze_sym(r, c), bool(p["breeze"]))
        self.kb.tell_symbol(stench_sym(r, c), bool(p["stench"]))

    def _entails(self, query_literal: str) -> bool:
        result = self.kb.entails(query_literal)
        self.inference_steps += result["steps"]
        return bool(result["entailed"]) and not bool(result["aborted"])

    def _frontier_cells(self):
        frontier = set()
        for vid in self.visited:
            r, c = parse_cell_id(vid)
            for rr, cc in self.world.neighbors(r, c):
                nid = cell_id(rr, cc)
                if nid in self.visited:
                    continue
                frontier.add(nid)
        return frontier

    def _update_frontier_knowledge(self):
        frontier = self._frontier_cells()
        for cid in frontier:
            if cid in self.proven_safe or cid in self.proven_hazard:
                continue
            r, c = parse_cell_id(cid)

            safe_pit = self._entails("~" + pit_sym(r, c))
            safe_w = self._entails("~" + wumpus_sym(r, c))
            if safe_pit and safe_w:
                self.proven_safe.add(cid)
                continue

            pit_true = self._entails(pit_sym(r, c))
            w_true = self._entails(wumpus_sym(r, c))
            if pit_true or w_true:
                self.proven_hazard.add(cid)

    def _choose_next_move(self):
        r, c = self.pos

        # Prefer adjacent safe unvisited.
        for rr, cc in self.world.neighbors(r, c):
            nid = cell_id(rr, cc)
            if nid in self.visited:
                continue
            if nid in self.proven_safe:
                return (rr, cc)

        # Otherwise, BFS path to any proven-safe unvisited.
        targets = [cid for cid in self.proven_safe if cid not in self.visited]
        if not targets:
            return None

        start_id = cell_id(r, c)
        traversable = set(self.visited) | set(self.proven_safe)

        q = deque([start_id])
        came_from = {start_id: None}
        found = None

        while q:
            cur = q.popleft()
            if cur != start_id and cur in self.proven_safe and cur not in self.visited:
                found = cur
                break

            cr, cc = parse_cell_id(cur)
            for nr, nc in self.world.neighbors(cr, cc):
                nid = cell_id(nr, nc)
                if nid not in traversable:
                    continue
                if nid in came_from:
                    continue
                came_from[nid] = cur
                q.append(nid)

        if found is None:
            return None

        # Reconstruct path
        path = []
        cur = found
        while cur is not None:
            path.append(cur)
            cur = came_from.get(cur)
        path.reverse()

        if len(path) < 2:
            return None
        return parse_cell_id(path[1])

    def step(self):
        if self.status != "alive":
            return

        self._update_frontier_knowledge()
        nxt = self._choose_next_move()
        if nxt is None:
            self.status = "stuck"
            return

        self.pos = nxt
        r, c = self.pos
        cid = cell_id(r, c)

        if self.world.has_pit(r, c) or self.world.has_wumpus(r, c):
            self.status = "dead"
            self.proven_hazard.add(cid)
            return

        self.visited.add(cid)
        self.kb.tell_literal("~" + pit_sym(r, c))
        self.kb.tell_literal("~" + wumpus_sym(r, c))

        self._sense_and_tell(r, c)
        self._update_frontier_knowledge()

    def cell_state(self, r: int, c: int) -> str:
        cid = cell_id(r, c)
        if (r, c) == self.pos:
            return "agent"
        if cid in self.proven_hazard:
            return "hazard"
        if cid in self.visited or cid in self.proven_safe:
            return "safe"
        return "unknown"


# -----------------------------
# Episode wrapper exposed to JS
# -----------------------------


class Episode:
    def __init__(self, rows: int, cols: int, pit_probability: float):
        self.world = WumpusWorld(rows=rows, cols=cols, pit_probability=pit_probability)
        self.agent = LogicAgent(self.world)

    def step(self):
        self.agent.step()

    def state_json(self) -> str:
        rows = self.world.rows
        cols = self.world.cols
        grid = []
        for r in range(1, rows + 1):
            for c in range(1, cols + 1):
                grid.append(self.agent.cell_state(r, c))

        state = {
            "rows": rows,
            "cols": cols,
            "agent": {"r": self.agent.pos[0], "c": self.agent.pos[1]},
            "inferenceSteps": int(self.agent.inference_steps),
            "percepts": self.agent.current_percepts,
            "status": self.agent.status,
            "grid": grid,
        }
        return json.dumps(state)


def create_episode(rows: int, cols: int, pit_probability: float):
    return Episode(rows=int(rows), cols=int(cols), pit_probability=float(pit_probability))
