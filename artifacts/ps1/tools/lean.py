"""PS1 comment-only parse check and docstring shortening."""
import ast
import io
from pathlib import Path
import sys
import tokenize


# Prior art: Python ast and tokenize (PSF, 2023, Python 3.12). PS1 compares trees before product edits.
# Unverified — lead to check: "Python 3.12 ast.dump tokenize".
def tree(source):
    return ast.dump(ast.parse(source), include_attributes=False)


for name in sys.argv[1:]:
    path = Path(name)
    src = path.read_text()
    lines = src.splitlines()
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type == tokenize.COMMENT and not tok.string.startswith('#!'):
            n, off = tok.start
            lines[n-1] = lines[n-1][:off].rstrip()
    stripped = '\n'.join(lines) + '\n'
    assert tree(src) == tree(stripped)
    ast_src = ast.parse(stripped)
    docs = []
    for node in ast.walk(ast_src):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            doc = ast.get_docstring(node)
            if not doc:
                continue
            val = node.body[0].value
            if val.lineno != val.end_lineno:
                docs.append((val.lineno, val.end_lineno, val.col_offset, doc.splitlines()[0]))
                val.value = doc.splitlines()[0]
    for a, b, off, line in sorted(docs, reverse=True):
        lines[a-1:b] = [' '*off + '"""' + line + '"""']
    result = []
    for line in lines:
        if line.strip() or (result and result[-1].strip()):
            result.append(line.rstrip())
    out = '\n'.join(result).rstrip() + '\n'
    assert tree(out) == ast.dump(ast_src, include_attributes=False)
    print(path, 'comment removal AST identical, docstrings shortened:', len(docs), 'normalized AST identical')
    path.write_text(out)
