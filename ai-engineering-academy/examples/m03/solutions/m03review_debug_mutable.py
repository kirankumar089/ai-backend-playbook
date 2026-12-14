"""
Module 3 REVIEW (m03review) - debugging scenario 4: a mutable default argument leaks state.

    python solutions/m03review_debug_mutable.py      (run from examples/m03)

THE BUG (taught in m03/python-core-review): a ticket-annotation helper takes
notes=[] as a default and appends to it. The first caller's note reappears in
the second caller's result, and each call 'remembers' everything that came
before. Python evaluates the default ONCE, when the function is defined; both
calls append into the SAME list.

This is the REAL output of the broken code. Deterministic; plain ASCII.
"""


def add_note(ticket_id, note, notes=[]):        # the broken default
    notes.append((ticket_id, note))
    return notes


def add_note_fixed(ticket_id, note, notes=None):   # the fix the lesson teaches
    if notes is None:
        notes = []
    notes.append((ticket_id, note))
    return notes


def main():
    print("the broken version: def add_note(ticket_id, note, notes=[]):")
    print("    first  = add_note('T-1', 'billing')   ->", add_note("T-1", "billing"))
    print("    second = add_note('T-2', 'network')  ->", add_note("T-2", "network"))
    print("    third  = add_note('T-3', 'login')     ->", add_note("T-3", "login"))
    print()
    print("the symptoms, in order of how they usually get noticed:")
    print("  1. the SECOND call's result contains the FIRST call's note;")
    print("  2. results grow call by call (call 3 shows all three notes);")
    print("  3. in a server, each request sees notes left by previous requests -")
    print("     customer A's data leaks into customer B's response.")
    print()
    print("the diagnosis: a default value is evaluated once, at function definition.")
    print("The [] in the signature is ONE list, created when the module loaded, shared")
    print("by every call that did not pass notes explicitly. This is not a threading")
    print("bug or a framework bug - it is name binding, and it is visible in the")
    print("function's own source line.")
    print()
    print("the fix (what the lesson teaches): default to None and build a fresh list:")
    print("    first  = add_note_fixed('T-1', 'billing')   ->", add_note_fixed("T-1", "billing"))
    print("    second = add_note_fixed('T-2', 'network')  ->", add_note_fixed("T-2", "network"))
    print()
    print("prevention: never use [] , {} or set() as a default. Use None (or, in a")
    print("dataclass, field(default_factory=list), which creates a new list per object).")
    print("A code review that greps for '=\\[\\]' and '={}' in def lines finds them all.")


if __name__ == "__main__":
    main()
