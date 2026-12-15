"""PS5_G_A2: sha256 of a module's AST dump (parse identity across comment-only edits)."""
import ast
from hashlib import sha256
import sys
from pathlib import Path

for name in sys.argv[1:]:
    print(sha256(ast.dump(ast.parse(Path(name).read_text())).encode()).hexdigest(), name)
