"""PS4 lean source and gameplay delta."""
import ast
from difflib import unified_diff
import io
import sys
import tokenize

from common import PIN, ROOT, digest, folder

GAME = ROOT / 'game_engine.py'


# Prior art — SFF PS1 lean.py (2026), Python Software Foundation (2023) ast and tokenize.
# PS4 compares the cleaned source to the pin and isolates the gameplay delta.
# Unverified — lead to check "Python 3.12 ast.dump tokenize difflib".
def lean(source):
    lines = source.splitlines()
    comments = 0
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.COMMENT:
            n, off = token.start
            lines[n-1] = lines[n-1][:off].rstrip()
            comments += 1
    stripped = '\n'.join(lines) + '\n'
    tree = ast.parse(stripped)
    assert ast.dump(ast.parse(source)) == ast.dump(tree)
    print('Comment tokens', comments, 'comment-only parse identical')
    docs = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            doc = ast.get_docstring(node)
            if doc:
                val = node.body[0].value
                if val.lineno != val.end_lineno:
                    val.value = doc.splitlines()[0]
                    docs.append((val.lineno, val.end_lineno, val.col_offset, val.value))
    for a, b, off, line in sorted(docs, reverse=True):
        lines[a-1:b] = [' ' * off + '"""' + line + '"""']
    result = []
    for line in lines:
        if line.strip():
            if line.startswith(('class ', 'def ', '@dataclass')) and result and not result[-1] and result[-2]:
                result.append('')
            result.append(line.rstrip())
        elif result and result[-1]:
            result.append('')
    out = '\n'.join(result).rstrip() + '\n'
    assert ast.dump(ast.parse(out)) == ast.dump(tree)
    print('Multiline docs', len(docs), 'first-line normalized parse identical')
    return out


def check(action, out):
    pinned = (PIN / GAME.name).read_text()
    cleaned = lean(pinned)
    print('Pin', digest(pinned.encode()), 'lean base', digest(cleaned.encode()))
    if action == 'clean':
        assert GAME.read_text() == pinned
        GAME.write_text(cleaned)
        assert GAME.read_text() == cleaned
    else:
        assert action == 'review'
        new = GAME.read_text()
        diff = ''.join(unified_diff(cleaned.splitlines(True), new.splitlines(True), '58d6505-lean', 'PS4'))
        print(diff)
        with (out / 'gameplay.diff').open('x') as target:
            target.write(diff)
        for src in (new, (ROOT / 'tests/test_ps4.py').read_text()):
            assert ast.dump(ast.parse(src)) == ast.dump(ast.parse(lean(src)))
        print('Delivery', digest(new.encode()))


if __name__ == '__main__':
    check(sys.argv[1], folder(sys.argv[2]))
