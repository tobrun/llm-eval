"""Enforce architecture.json on the Python sources.

`check.py imports` checks the dependencies between modules.
`check.py invariants` checks the forbidden code shapes, and tests each rule on its fixture.
"""

import argparse
import ast
import json
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from fnmatch import fnmatch
from pathlib import Path
from typing import Any

LEDGER = "docs/decisions.md"


@dataclass(frozen=True)
class Violation:
    path: str
    line: int
    rule: str
    message: str
    why: str
    instead: str
    decision: str
    target: str | None = None

    def __str__(self) -> str:
        return (
            f"{self.path}:{self.line}: {self.rule}: {self.message}\n"
            f"  why:      {self.why}\n"
            f"  instead:  {self.instead}\n"
            f"  decision: {self.decision} in {LEDGER}"
        )


class Project:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.contract: dict[str, Any] = json.loads((root / "architecture.json").read_text("utf-8"))
        self.modules: dict[str, Any] = self.contract["modules"]
        self.files = sorted(
            path.relative_to(root).as_posix()
            for source_root in self.contract["source_roots"]
            for path in (root / source_root).rglob("*.py")
        )
        # A source root is a package, so its parent folder is the import root.
        self.packages = {Path(r).name: Path(r) for r in self.contract["source_roots"]}

    def ignored(self, path: str) -> bool:
        return any(fnmatch(path, pattern) for pattern in self.contract.get("ignore", []))

    def module_of(self, path: str) -> str | None:
        for name, module in self.modules.items():
            if any(path.startswith(f"{folder}/") for folder in module["paths"]):
                return str(name)
        return None

    def resolve(self, dotted: str) -> str | None:
        """Return the file of a dotted name inside the project."""
        first, *rest = dotted.split(".")
        base = self.packages[first].joinpath(*rest)
        for candidate in (base / "__init__.py", base.with_suffix(".py")):
            if candidate.as_posix() in self.files:
                return candidate.as_posix()
        return None


def imported_names(project: Project, path: str, tree: ast.AST) -> Iterator[tuple[int, str]]:
    """Yield the line and the absolute dotted name of each import of project code."""
    parts = Path(path).with_suffix("").parts
    for root in project.packages.values():
        if Path(path).is_relative_to(root):
            parts = parts[len(root.parts) - 1 :]
    package = parts[:-1]  # This is correct for __init__.py and for a normal file.
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                anchor = package[: len(package) - node.level + 1]
                base = ".".join([*anchor, *([base] if base else [])])
            # A name can be a file of the package, so prefer the longest name that is a file.
            names = []
            for alias in node.names:
                longer = f"{base}.{alias.name}"
                inside = base.split(".")[0] in project.packages
                names.append(longer if inside and project.resolve(longer) else base)
        else:
            continue
        for name in names:
            if name.split(".")[0] in project.packages:
                yield node.lineno, name


def check_file(project: Project, path: str) -> Iterator[Violation]:
    source = project.module_of(path)
    if source is None:
        yield Violation(
            path,
            1,
            "BOUNDARY-UNCLASSIFIED",
            "this file belongs to no module",
            "Each source file needs an owner.",
            "Move the file into a module folder.",
            "D-0021",
        )
        return
    module = project.modules[source]
    decisions = ", ".join(module["decisions"])
    try:
        tree = ast.parse((project.root / path).read_text("utf-8"), path)
    except (SyntaxError, UnicodeDecodeError) as error:
        yield Violation(
            path,
            getattr(error, "lineno", None) or 1,
            "BOUNDARY-PARSE",
            f"cannot parse: {error}",
            "The checker cannot check this file.",
            "Correct the syntax.",
            decisions,
        )
        return
    for line, name in imported_names(project, path, tree):
        file = project.resolve(name)
        target = project.module_of(file) if file else None
        if file is None or target is None:
            yield Violation(
                path,
                line,
                "BOUNDARY-UNRESOLVED",
                f"{name} is not a file of a module",
                "The checker cannot check an import that it cannot resolve.",
                "Import the public entry of a module by its name.",
                decisions,
            )
        elif target == source:
            continue
        elif target not in module["may_depend_on"]:
            rules = project.contract.get("rules", [])
            rule = next((r for r in rules if (r["from"], r["to"]) == (source, target)), None)
            allowed = ", ".join(module["may_depend_on"]) or "no other module"
            yield Violation(
                path,
                line,
                rule["id"] if rule else "BOUNDARY-DENY",
                f"{source} imports {target} ({file})",
                rule["why"] if rule else "architecture.json does not permit this dependency.",
                rule["instead"]
                if rule
                else f"{source} can import: {allowed}. "
                "Let cli connect the modules with core types.",
                rule["decision"] if rule else decisions,
                target,
            )
        elif file != project.modules[target]["public_entry"]:
            entry = project.modules[target]["public_entry"]
            yield Violation(
                path,
                line,
                "BOUNDARY-ENTRY",
                f"{source} imports an internal file of {target} ({file})",
                "Only the public entry of a module is stable.",
                f"Import from {entry}.",
                decisions,
                target,
            )


def check_imports(root: Path) -> list[str]:
    """Return one message for each problem. An empty list means that the contract holds."""
    project = Project(root)
    scanned = [path for path in project.files if not project.ignored(path)]
    problems = [] if scanned else ["error: no source files found"]
    for name in project.modules:
        planned = project.modules[name].get("planned", False)
        if not planned and not any(project.module_of(path) == name for path in scanned):
            problems.append(f"error: module {name} has no files")
    open_exceptions = {(e["file"], e["to"]) for e in project.contract.get("exceptions", [])}
    used = set()
    for path in scanned:
        for violation in check_file(project, path):
            key = (violation.path, violation.target or "")
            if key in open_exceptions:
                used.add(key)
            else:
                problems.append(str(violation))
    for file, target in sorted(open_exceptions - used):
        problems.append(f"error: the exception {file} -> {target} matches no violation; remove it")
    rules = len(project.contract.get("rules", []))
    print(f"boundaries: {len(scanned)} files, {len(project.modules)} modules, {rules} rules")
    return problems


def _uses(tree: ast.AST, modules: set[str], members: set[str], builtins: set[str]) -> Iterator[int]:
    """Yield the lines that import a module, or that use a member such as os.system."""
    aliases: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                aliases[alias.asname or alias.name.split(".")[0]] = (
                    alias.name if alias.asname else alias.name.split(".")[0]
                )
                if alias.name.split(".")[0] in modules:
                    yield node.lineno
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            names = {f"{node.module}.{alias.name}" for alias in node.names}
            if node.module.split(".")[0] in modules or names & members:
                yield node.lineno
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            if f"{aliases.get(node.value.id)}.{node.attr}" in members:
                yield node.lineno
        elif isinstance(node, ast.Name) and node.id in builtins:
            yield node.lineno


OS_PROCESS_NAMES = """
system popen fork forkpty posix_spawn posix_spawnp startfile
execl execle execlp execlpe execv execve execvp execvpe
spawnl spawnle spawnlp spawnlpe spawnv spawnve spawnvp spawnvpe
"""
OS_PROCESS = {f"os.{name}" for name in OS_PROCESS_NAMES.split()}
ASYNC_PROCESS = {"asyncio.create_subprocess_exec", "asyncio.create_subprocess_shell"}
DETECTORS: dict[str, Callable[[ast.AST], Iterator[int]]] = {
    "INV-001": lambda tree: _uses(
        tree, {"subprocess", "multiprocessing", "pty"}, OS_PROCESS | ASYNC_PROCESS, set()
    ),
    "INV-002": lambda tree: _uses(
        tree, {"importlib", "runpy"}, set(), {"__import__", "exec", "eval"}
    ),
}


def find_shape(item: dict[str, Any], path: str, text: str) -> list[str]:
    """Check one file against one invariant, as if the text were at the given path."""
    if any(fnmatch(path, pattern) for pattern in item["allowed_in"]):
        return []
    return [
        str(
            Violation(
                path,
                line,
                item["id"],
                f"forbidden: {item['forbids']}",
                item["why"],
                item["instead"],
                item["decision"],
            )
        )
        for line in sorted(set(DETECTORS[item["id"]](ast.parse(text, path))))
    ]


def check_invariants(root: Path) -> list[str]:
    project = Project(root)
    items = project.contract.get("invariants", [])
    if {item["id"] for item in items} != DETECTORS.keys():
        return ["error: the invariants in architecture.json and in check.py are different"]
    problems = []
    for item in items:
        fixture = (root / item["fixture"]).read_text("utf-8")
        if not find_shape(item, "src/outside/example.py", fixture):
            problems.append(f"error: {item['id']} accepts its invalid fixture {item['fixture']}")
        for pattern in item["allowed_in"]:
            if find_shape(item, pattern.replace("*", "example.py"), fixture):
                problems.append(f"error: {item['id']} rejects its fixture in {pattern}")
        harmless = '# subprocess, eval\nTEXT = "import subprocess; eval(1)"\n'
        if find_shape(item, "src/outside/example.py", harmless):
            problems.append(f"error: {item['id']} rejects text that only names the shape")
        for path in project.files:
            problems += find_shape(item, path, (root / path).read_text("utf-8"))
    if not project.files:
        problems.append("error: no source files found")
    print(f"invariants: {len(project.files)} files, {len(items)} rules, each fixture tested")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["imports", "invariants"])
    parser.add_argument("--root", type=Path, default=Path())
    options = parser.parse_args()
    run = check_imports if options.command == "imports" else check_invariants
    try:
        problems = run(options.root)
    except (OSError, ValueError, KeyError, SyntaxError) as error:
        problems = [f"error: cannot check: {error!r}"]
    print("\n".join(problems), file=sys.stderr, end="\n" if problems else "")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
