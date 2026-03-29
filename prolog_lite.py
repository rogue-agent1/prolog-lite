#!/usr/bin/env python3
"""Tiny Prolog-like logic engine with unification and backward chaining."""
import sys

class Var:
    def __init__(self, name): self.name = name
    def __repr__(self): return f"?{self.name}"
    def __eq__(self, o): return isinstance(o, Var) and self.name == o.name
    def __hash__(self): return hash(self.name)

class Term:
    def __init__(self, functor, args=()): self.functor, self.args = functor, tuple(args)
    def __repr__(self): return f"{self.functor}({', '.join(map(str, self.args))})" if self.args else self.functor
    def __eq__(self, o): return isinstance(o, Term) and self.functor == o.functor and self.args == o.args
    def __hash__(self): return hash((self.functor, self.args))

def unify(x, y, subst=None):
    subst = dict(subst) if subst else {}
    return _unify(x, y, subst)

def _unify(x, y, s):
    x, y = walk(x, s), walk(y, s)
    if x == y: return s
    if isinstance(x, Var): s[x] = y; return s
    if isinstance(y, Var): s[y] = x; return s
    if isinstance(x, Term) and isinstance(y, Term):
        if x.functor != y.functor or len(x.args) != len(y.args): return None
        for a, b in zip(x.args, y.args):
            s = _unify(a, b, s)
            if s is None: return None
        return s
    return None

def walk(x, s):
    while isinstance(x, Var) and x in s: x = s[x]
    return x

def resolve(x, s):
    x = walk(x, s)
    if isinstance(x, Term): return Term(x.functor, tuple(resolve(a, s) for a in x.args))
    return x

class KB:
    def __init__(self): self.facts, self.rules = [], []
    def fact(self, term): self.facts.append(term)
    def rule(self, head, body): self.rules.append((head, body))
    def _rename(self, term, suffix):
        if isinstance(term, Var): return Var(term.name + suffix)
        if isinstance(term, Term): return Term(term.functor, tuple(self._rename(a, suffix) for a in term.args))
        return term
    def query(self, goal, depth=0):
        if depth > 50: return
        for fact in self.facts:
            s = unify(goal, self._rename(fact, f"_{depth}"))
            if s is not None: yield s
        for head, body in self.rules:
            suffix = f"_{depth}"
            rhead = self._rename(head, suffix)
            s = unify(goal, rhead)
            if s is not None:
                rbody = [self._rename(b, suffix) for b in body]
                yield from self._solve(rbody, s, depth+1)
    def _solve(self, goals, subst, depth):
        if not goals: yield subst; return
        goal = resolve(goals[0], subst)
        for s in self.query(goal, depth):
            merged = {**subst, **s}
            yield from self._solve(goals[1:], merged, depth)

def main():
    if len(sys.argv) < 2: print("Usage: prolog_lite.py <demo|test>"); return
    if sys.argv[1] == "test":
        # Unification
        X = Var("X")
        assert unify("a", "a") == {}
        assert unify(X, "hello") == {X: "hello"}
        assert unify("a", "b") is None
        t1 = Term("f", [X, "b"]); t2 = Term("f", ["a", "b"])
        s = unify(t1, t2); assert s[X] == "a"
        # Knowledge base
        kb = KB()
        kb.fact(Term("parent", ["tom", "bob"]))
        kb.fact(Term("parent", ["tom", "liz"]))
        kb.fact(Term("parent", ["bob", "ann"]))
        kb.rule(Term("grandparent", [Var("X"), Var("Z")]),
                [Term("parent", [Var("X"), Var("Y")]), Term("parent", [Var("Y"), Var("Z")])])
        results = list(kb.query(Term("grandparent", ["tom", Var("W")])))
        names = {resolve(Var("W"), s) for s in results if isinstance(resolve(Var("W"), s), str)}
        # tom->bob->ann
        assert "ann" in names, f"Got {names}"
        # Simple query
        results2 = list(kb.query(Term("parent", ["tom", Var("C")])))
        assert len(results2) == 2
        print("All tests passed!")
    else:
        kb = KB()
        kb.fact(Term("likes", ["alice", "python"]))
        kb.fact(Term("likes", ["bob", "python"]))
        X = Var("X")
        for s in kb.query(Term("likes", [X, "python"])):
            print(f"  {resolve(X, s)} likes python")

if __name__ == "__main__": main()
