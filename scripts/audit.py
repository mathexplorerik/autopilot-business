import ast
import collections
import os

SKIP = {".git", "__pycache__", "output", "venv", ".github"}


def py_files():
    for dirpath, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for name in files:
            if name.endswith(".py"):
                yield os.path.join(dirpath, name)


syntax, dup_defs, silent = [], [], []
count = 0
for path in sorted(py_files()):
    count += 1
    try:
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read())
    except SyntaxError as e:
        syntax.append(path + ": " + str(e))
        continue
    scopes = [tree] + [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
    for scope in scopes:
        names = collections.Counter(
            n.name for n in scope.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        )
        for name, times in names.items():
            if times > 1:
                dup_defs.append(path + ": " + name + " is defined " + str(times) + " times")
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler):
            only_pass = len(node.body) == 1 and isinstance(node.body[0], ast.Pass)
            if node.type is None:
                silent.append(path + ":" + str(node.lineno) + "  bare except")
            elif only_pass:
                silent.append(path + ":" + str(node.lineno) + "  except ...: pass")

print("files scanned:", count)
for title, rows in (("SYNTAX ERRORS", syntax), ("DUPLICATE DEFINITIONS", dup_defs), ("SILENT EXCEPT", silent)):
    print()
    print(title + ": " + str(len(rows)))
    for row in rows[:40]:
        print("  " + row)
