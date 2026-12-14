import hashlib
import io
import pickle
import pickletools

EVENTS = []
def record(text):
    EVENTS.append(text)
class Harmless:
    def __reduce__(self):
        return (record, ("unpickled marker",))
blob = pickle.dumps(Harmless(), protocol=4)
print("before unpickle events:", len(EVENTS))
pickle.loads(blob)
print("after unpickle events:", EVENTS)
ops = sorted({op.name for op, arg, pos in pickletools.genops(blob) if op.name in {"GLOBAL", "STACK_GLOBAL", "REDUCE"}})
print("dangerous opcodes present:", ",".join(ops))
stream = io.StringIO()
pickletools.dis(blob, out=stream)
print("disassembly contains REDUCE:", "REDUCE" in stream.getvalue())
imports = {("__main__", "record")}
def refuses(op_names, import_pairs):
    allowed_imports = {("builtins", "list"), ("builtins", "dict"), ("builtins", "set"), ("builtins", "tuple")}
    dangerous = {"GLOBAL", "STACK_GLOBAL", "REDUCE"}
    return bool(set(op_names) & dangerous or not set(import_pairs).issubset(allowed_imports))
print("allow-list scanner refuses payload:", refuses(ops, imports))
print("sha256:", hashlib.sha256(blob).hexdigest()[:16])
