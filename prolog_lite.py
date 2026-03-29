#!/usr/bin/env python3
"""prolog_lite: Minimal Prolog interpreter with backtracking."""
import sys, re

class Var:
    def __init__(self, name): self.name = name
    def __repr__(self): return self.name
    def __eq__(self, o): return isinstance(o, Var) and self.name == o.name
    def __hash__(self): return hash(("Var", self.name))

class Atom:
    def __init__(self, name): self.name = name
    def __repr__(self): return self.name
    def __eq__(self, o): return isinstance(o, Atom) and self.name == o.name
    def __hash__(self): return hash(("Atom", self.name))

class Compound:
    def __init__(self, functor, args):
        self.functor = functor; self.args = list(args)
    def __repr__(self): return f"{self.functor}({', '.join(str(a) for a in self.args)})"
    def __eq__(self, o): return isinstance(o, Compound) and self.functor == o.functor and self.args == o.args
    def __hash__(self): return hash((self.functor, tuple(self.args)))

def walk(t, s):
    while isinstance(t, Var) and t in s: t = s[t]
    return t

def unify(a, b, s):
    if s is None: return None
    a, b = walk(a, s), walk(b, s)
    if a == b: return s
    if isinstance(a, Var): return {**s, a: b}
    if isinstance(b, Var): return {**s, b: a}
    if isinstance(a, Compound) and isinstance(b, Compound):
        if a.functor != b.functor or len(a.args) != len(b.args): return None
        for x, y in zip(a.args, b.args):
            s = unify(x, y, s)
            if s is None: return None
        return s
    return None

_c = [0]
def fresh(term):
    _c[0] += 1
    suffix = f"_{_c[0]}"
    return _rename(term, suffix, {})

def _rename(t, suffix, mapping):
    if isinstance(t, Var):
        key = t.name
        if key not in mapping: mapping[key] = Var(key + suffix)
        return mapping[key]
    if isinstance(t, Compound):
        return Compound(t.functor, [_rename(a, suffix, mapping) for a in t.args])
    return t

def resolve(t, s):
    t = walk(t, s)
    if isinstance(t, Compound):
        return Compound(t.functor, [resolve(a, s) for a in t.args])
    return t

class Database:
    def __init__(self):
        self.clauses = []  # [(head, body)]

    def add_fact(self, head):
        self.clauses.append((head, []))

    def add_rule(self, head, body):
        self.clauses.append((head, body))

    def query(self, goals, s=None, max_results=100):
        if s is None: s = {}
        if not goals:
            yield s; return
        goal = goals[0]
        rest = goals[1:]
        for head, body in self.clauses:
            head_f = fresh(head)
            body_f = [fresh(b) if b is not head else head_f for b in body]
            # Actually fresh the whole clause together
            _c[0] += 1
            suffix = f"_{_c[0]}"
            mapping = {}
            head_f = _rename(head, suffix, mapping)
            body_f = [_rename(b, suffix, mapping) for b in body]
            s2 = unify(goal, head_f, s)
            if s2 is not None:
                yield from self.query(body_f + rest, s2, max_results)

def test():
    db = Database()
    db.add_fact(Compound("parent", [Atom("tom"), Atom("bob")]))
    db.add_fact(Compound("parent", [Atom("tom"), Atom("liz")]))
    db.add_fact(Compound("parent", [Atom("bob"), Atom("ann")]))
    # Query: parent(tom, X)?
    X = Var("X")
    results = list(db.query([Compound("parent", [Atom("tom"), X])]))
    children = [resolve(X, s) for s in results]
    assert Atom("bob") in children
    assert Atom("liz") in children
    assert len(children) == 2
    # Rule: grandparent(X, Z) :- parent(X, Y), parent(Y, Z)
    gp_X, gp_Y, gp_Z = Var("GP_X"), Var("GP_Y"), Var("GP_Z")
    db.add_rule(
        Compound("grandparent", [gp_X, gp_Z]),
        [Compound("parent", [gp_X, gp_Y]), Compound("parent", [gp_Y, gp_Z])]
    )
    Q = Var("Q")
    results2 = list(db.query([Compound("grandparent", [Atom("tom"), Q])]))
    grandchildren = [resolve(Q, s) for s in results2]
    assert Atom("ann") in grandchildren
    # No results
    results3 = list(db.query([Compound("parent", [Atom("ann"), Var("W")])]))
    assert len(results3) == 0
    print("All tests passed!")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test": test()
    else: print("Usage: prolog_lite.py test")
