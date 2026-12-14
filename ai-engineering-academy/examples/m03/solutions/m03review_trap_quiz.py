"""
Module 3 REVIEW (m03review) - exercise 5: "what does this print?" - a trap quiz.

    python solutions/m03review_trap_quiz.py      (run from examples/m03)

The exercise: PREDICT each printed line before you run this file. Every trap
was taught in m03/python-core-review (the trap scripts) - nothing new appears.
The script prints each snippet's source first, then what it really prints,
then the one-line reason. Deterministic: no randomness, no clock, ASCII only.
"""
import inspect
import textwrap


def trap_late_binding():
    funcs = []
    for i in range(3):
        funcs.append(lambda: i)
    return [f() for f in funcs]


def trap_mutable_default():
    def add_tag(ticket, tags=[]):
        tags.append(ticket)
        return tags
    first = add_tag("T-1")
    second = add_tag("T-2")
    return first, second, first is second


def trap_division():
    return -7 // 2, -7 % 2, 7 // 2


def trap_block_scope():
    if True:
        leaked = "set inside the if"
    return leaked


def trap_aliasing():
    a = [1, 2, 3]
    b = a
    b.append(4)
    return a, a is b


def trap_truthiness():
    settings = {"retry_limit": 0, "env": "", "note": "0"}
    return bool(settings["retry_limit"]), bool(settings["env"]), bool(settings["note"])


WHY = {
    "trap_late_binding":
        "closures look the name up when CALLED; all three lambdas see i's final value 2."
        " Bind it as a default: lambda n=i: n.",
    "trap_mutable_default":
        "the default list is created ONCE at function definition; both calls append to"
        " the same list. Use None and build a fresh list inside.",
    "trap_division":
        "Python's // floors toward negative infinity (-7 // 2 is -4, not -3), and %"
        " follows it: -7 % 2 is 1, not -1. Java's % truncates instead.",
    "trap_block_scope":
        "Python has no block scope: an assignment inside if/for lives in the function."
        " Java would refuse to compile the read of a variable declared inside the if.",
    "trap_aliasing":
        "assignment does not copy: b and a are two names for ONE list, so appending"
        " through b is visible through a. a is b is True proves it.",
    "trap_truthiness":
        "0, \"\" and [] are falsy, but the STRING \"0\" is truthy. Using `value or"
        " default` silently replaces the number 0 even when 0 is a real setting.",
}


def main():
    traps = [trap_late_binding, trap_mutable_default, trap_division,
             trap_block_scope, trap_aliasing, trap_truthiness]
    print("Predict every line BEFORE running. Then compare.")
    print()
    for n, fn in enumerate(traps, start=1):
        title = fn.__name__.replace("trap_", "").replace("_", " ")
        print(f"{n}. {title}")
        src = inspect.getsource(fn).splitlines()[1:]          # drop the def line
        print(textwrap.dedent("\n".join(src)).rstrip())
        print("prints:", fn())
        print("why:", " ".join(WHY[fn.__name__].split()))
        print()


if __name__ == "__main__":
    main()
