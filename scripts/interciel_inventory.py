"""Inventory inherited registered tools without importing or activating them.

Create the preservation record from a committed reference, then use --check
against the working tree before and after each Interciel adaptation.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BASELINE = ROOT / 'docs' / 'interciel_capabilities.json'


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args])


def inventory(ref=None):
    if ref:
        names = git('ls-tree', '-r', '--name-only', ref, '--', 'tools').decode().splitlines()
    else:
        names = [p.relative_to(ROOT).as_posix() for p in (ROOT / 'tools').glob('*.py')]
    modules, capabilities = [], []
    for name in sorted(n for n in names if n.endswith('.py')):
        data = git('show', f'{ref}:{name}') if ref else (ROOT / name).read_bytes()
        tree = ast.parse(data, filename=name)
        modules.append({'path': name, 'sha256': hashlib.sha256(data).hexdigest()})
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for decorator in node.decorator_list:
                if not isinstance(decorator, ast.Call) or not isinstance(decorator.func, ast.Name) or decorator.func.id != 'outil':
                    continue
                metadata = {}
                for keyword in decorator.keywords:
                    if keyword.arg in {'nom', 'confirmation', 'mcp_expose', 'lent'}:
                        try:
                            metadata[keyword.arg] = ast.literal_eval(keyword.value)
                        except (ValueError, TypeError):
                            metadata[keyword.arg] = 'dynamic: see source'
                capabilities.append({'path': name, 'function': node.name, 'line': node.lineno, **metadata})
    return {'schema_version': 1, 'upstream_commit': git('rev-parse', ref or 'HEAD').decode().strip(),
            'tool_module_count': len(modules), 'registered_tool_count': len(capabilities),
            'tool_modules': modules, 'capabilities': capabilities}


def compare(baseline, current):
    before = {item['path']: item['sha256'] for item in baseline['tool_modules']}
    after = {item['path']: item['sha256'] for item in current['tool_modules']}
    key = lambda item: (item['path'], item['function'], item.get('nom'))
    old_tools = {key(item) for item in baseline['capabilities']}
    new_tools = {key(item) for item in current['capabilities']}
    return {'removed_modules': sorted(before.keys() - after.keys()),
            'changed_modules': sorted(path for path in before.keys() & after.keys() if before[path] != after[path]),
            'added_modules': sorted(after.keys() - before.keys()),
            'removed_capabilities': sorted(old_tools - new_tools),
            'added_capabilities': sorted(new_tools - old_tools)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ref', help='Committed reference to record; defaults to HEAD when generating')
    parser.add_argument('--output', type=Path, default=DEFAULT_BASELINE)
    parser.add_argument('--check', action='store_true', help='Compare the working tree with the preservation record')
    args = parser.parse_args()
    if args.check:
        changes = compare(json.loads(args.output.read_text()), inventory())
        print(json.dumps(changes, indent=2))
        return int(any(changes.values()))
    result = inventory(args.ref or 'HEAD')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(f"Recorded {result['registered_tool_count']} tools across {result['tool_module_count']} modules in {args.output}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
