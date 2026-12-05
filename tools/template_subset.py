# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""A renderer for the Jinja2 subset the two GTK templates use, in the standard library.

Purpose
    ``iarch-theme apply`` renders ``iarch/lib/templates/gtk{4,3}.css.j2`` before it
    writes anything, so a host without Jinja2 could not apply a theme at all: the
    command exited 2 on a fresh install, and neither installer installs Jinja2.
    This module renders those two templates with nothing but the standard library,
    so the pipeline works on a machine where ``import jinja2`` fails.

Inputs
    The template text (or a name inside ``iarch/lib/templates``) and the same
    context dictionary the Jinja2 path receives.

Outputs
    The rendered string, or ``TemplateError`` naming the file, the line and what the
    dialect does not support. A template that uses anything outside the subset is
    refused rather than half-rendered: ``render_gtk_css`` then fails loudly, which
    is better than shipping a sheet with a literal ``{{`` in it.

The subset
    This is not Jinja2. It is exactly what the two templates in this repository
    use, and ``tests/test_template_subset.py`` proves the equality on every preset,
    intensity and reduce-motion combination rather than assuming it:

    ``{{ expr }}``              a dotted path (``c.accent``, ``t.window``), a string
                                literal (``'#ffffff'``), an integer or a float. No
                                filters, arithmetic or ``|``. A macro call is an
                                expression too, and its arguments may be literals.
    ``{%- macro n(a, b) -%}`` … ``{%- endmacro -%}``
                                a name and parameters; a body may call another
                                macro, and a macro may be declared and closed on
                                one line.
    ``{% if expr %}`` … ``{% endif %}``
                                a dotted path, or a name bound with ``{% set %}``.
                                No ``else``, ``elif``, ``for``, ``include``, ``{% raw %}``.
    ``{% set name = expr %}``   a dotted path or a literal.
    ``{# … #}``                 a comment, removed; the text around it is kept.
    ``{%-`` ``-%}`` ``{{-`` ``-}}`` ``{#-`` ``-#}``
                                the whitespace control Jinja2 gives them: ``-`` on an
                                opening tag strips the whitespace before it, ``-`` on a
                                closing tag strips the whitespace after it.

Dependencies
    The standard library only. This module must keep importing nothing, because the
    machine that needs it is the machine where the optional dependency is absent.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_DIR = ROOT / "iarch" / "lib" / "templates"

__all__ = ("TemplateError", "render", "render_file", "subset_template_names", "TAG")

#: Any tag this renderer must understand. Used here to tokenise and by the test to
#: assert that no construct outside the subset has crept into a template.
TAG = re.compile(r"(\{\{.*?\}\}|\{%.*?%\}|\{#.*?#\})", re.S)

NAME = r"[A-Za-z_][A-Za-z0-9_]*"
PATH_EXPR = rf"{NAME}(?:\.{NAME})*"
NUMBER = r"-?[0-9]+(?:\.[0-9]+)?"
STRING = r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\""
VALUE = rf"(?P<value>{PATH_EXPR}|{STRING}|{NUMBER})"
MACRO_DECL = rf"macro\s+(?P<name>{NAME})\s*\((?P<params>[^)]*)\)"
MACRO_CALL = re.compile(rf"^(?P<name>{NAME})\((?P<args>.*)\)$", re.S)
IF = rf"if\s+(?P<cond>{PATH_EXPR}|not\s+{PATH_EXPR})"
SET = rf"set\s+(?P<name>{NAME})\s*=\s*{VALUE}"


class TemplateError(Exception):
    """A template this renderer cannot produce exactly. The message names line and cause."""

    def __init__(self, message: str, path: Optional[Path] = None, line: Optional[int] = None):
        self.message, self.path, self.line = message, path, line
        where = [str(path)] if path is not None else []
        if line is not None:
            where.append(f"line {line}")
        hint = ("this renderer implements the subset the shipped templates use; "
                "extend tools/template_subset.py and tests/test_template_subset.py, "
                "or install Jinja2")
        super().__init__((f"{':'.join(where)}: " if where else "") + message + f" ({hint})")


def _literal(text: str) -> Any:
    if text[:1] in ("'", '"') and text[-1:] == text[:1]:
        return bytes(text[1:-1], "utf-8").decode("unicode_escape")
    if re.fullmatch(NUMBER, text):
        return float(text) if "." in text else int(text)
    raise TemplateError(f"{text!r} is not a literal this renderer knows")


def tokenize(text: str, path: Optional[Path] = None) -> List[Tuple[str, str, int]]:
    """Split ``text`` into ('text'|'expr'|'stmt', value, line) with trims applied.

    Whitespace control is resolved here, once, so the parser never has to think
    about which line a tag was on: ``-`` on an opening tag rstrips the text before
    it, ``-`` on a closing tag lstrips the text after it.
    """
    tokens: List[Tuple[str, str, int]] = []
    position = 0
    pending_lstrip = False
    for match in TAG.finditer(text):
        chunk = text[position:match.start()]
        tag = match.group(0)
        line = text.count("\n", 0, match.start()) + 1
        if pending_lstrip:
            chunk = chunk.lstrip()
            pending_lstrip = False
        opener, closer = tag[:3], tag[-3:]
        trim_left = opener in ("{{-", "{%-", "{#-")
        trim_right = closer in ("-}}", "-%}", "-#}")
        if trim_left:
            chunk = chunk.rstrip()
        if chunk:
            tokens.append(("text", chunk, line))
        position = match.end()
        pending_lstrip = trim_right
        inner = tag[3 if trim_left else 2: -3 if trim_right else -2].strip()
        if tag.startswith("{#"):
            continue
        tokens.append(("expr" if tag.startswith("{{") else "stmt", inner, line))
    tail = text[position:]
    if pending_lstrip:
        tail = tail.lstrip()
    if tail:
        tokens.append(("text", tail, text.count("\n") + 1))
    return tokens


class _Renderer:
    def __init__(self, tokens: Sequence[Tuple[str, str, int]], context: Mapping[str, Any],
                 path: Optional[Path]):
        self.path = path
        self.tokens = list(tokens)
        self.index = 0
        self.context: Dict[str, Any] = dict(context)
        self.macros: Dict[str, Tuple[List[str], List[Any]]] = {}
        self.line = 0

    # ---- expressions ---------------------------------------------------------

    def resolve(self, expr: str, scope: Mapping[str, Any]) -> Any:
        expr = expr.strip()
        if expr in scope:
            return scope[expr]
        if re.fullmatch(PATH_EXPR, expr):
            node: Any = self.context.get(expr.split(".", 1)[0])
            for part in expr.split(".")[1:]:
                if not isinstance(node, Mapping) or part not in node:
                    raise TemplateError(f"{expr!r} is not in the render context "
                                        f"(missing {part!r})", self.path, self.line)
                node = node[part]
            if node is None:
                raise TemplateError(f"{expr!r} resolved to nothing", self.path, self.line)
            return node
        if "|" in expr:
            raise TemplateError(f"the filter in {expr!r} is outside the Jinja2 subset this "
                                f"renderer implements", self.path, self.line)
        return _literal(expr)

    def expand(self, inner: str, scope: Mapping[str, Any]) -> str:
        call = MACRO_CALL.match(inner)
        if call:
            return self.call(call.group("name"), split_args(call.group("args")), scope)
        value = self.resolve(inner, scope)
        if isinstance(value, bool):
            raise TemplateError(f"{inner!r} is a boolean; use it in a statement, not in text",
                                self.path, self.line)
        return str(value)

    def call(self, name: str, args: Sequence[str], scope: Mapping[str, Any]) -> str:
        if name not in self.macros:
            raise TemplateError(f"call to undefined macro {name!r}", self.path, self.line)
        params, body = self.macros[name]
        if len(params) != len(args):
            raise TemplateError(f"{name}() takes {len(params)} argument(s), got {len(args)}",
                                self.path, self.line)
        inner = dict(scope)
        for param, arg in zip(params, args):
            inner[param] = self.resolve(arg, scope)
        return "".join(self.render_node(node, inner) for node in body)

    # ---- rendering -----------------------------------------------------------

    def render_node(self, node: Tuple, scope: Mapping[str, Any]) -> str:
        kind = node[0]
        if kind == "text":
            return node[1]
        if kind == "expr":
            self.line = node[2]
            return self.expand(node[1], scope)
        if kind == "if":
            self.line = node[3]
            body = node[2]
            return "".join(self.render_node(n, scope) for n in body) if self.truth(node[1], scope) else ""
        if kind == "set":
            _, name, value, self.line = node
            self.context[name] = scope[name] = self.resolve(value, scope)
            return ""
        raise TemplateError(f"internal: unknown node {kind}", self.path)  # pragma: no cover

    def truth(self, cond: str, scope: Mapping[str, Any]) -> bool:
        negate = cond.startswith("not ")
        value = self.resolve(cond[4:] if negate else cond, scope)
        return (not bool(value)) if negate else bool(value)

    # ---- parsing -------------------------------------------------------------

    def parse(self, stop: Sequence[str] = ()) -> Tuple[List[Any], str]:
        """Parse nodes until a statement in ``stop``; return (nodes, the verb seen)."""
        nodes: List[Any] = []
        while self.index < len(self.tokens):
            kind, value, self.line = self.tokens[self.index]
            self.index += 1
            if kind in ("text", "expr"):
                nodes.append((kind, value, self.line))
                continue
            verb = value.split(None, 1)[0] if value else ""
            if verb in stop:
                return nodes, verb
            if verb in ("endmacro", "endif", "else", "elif"):
                raise TemplateError(f"unexpected {{% {verb} %}}", self.path, self.line)
            if verb == "macro":
                parsed = re.fullmatch(MACRO_DECL, value)
                if not parsed:
                    raise TemplateError(f"cannot read {{% {value} %}}", self.path, self.line)
                body, closed = self.parse(stop=("endmacro",))
                if closed != "endmacro":
                    raise TemplateError(f"macro {parsed.group('name')!r} has no endmacro",
                                        self.path, self.line)
                params = [p.strip() for p in parsed.group("params").split(",") if p.strip()]
                self.macros[parsed.group("name")] = (params, body)
                continue
            if verb == "if":
                parsed = re.fullmatch(IF, value)
                if not parsed:
                    raise TemplateError(f"cannot read {{% {value} %}}", self.path, self.line)
                body, closed = self.parse(stop=("endif", "else", "elif"))
                if closed != "endif":
                    raise TemplateError(f"{{% {closed or 'if'} %}} does not close an if the way this "
                                        f"renderer allows (no else/elif)", self.path, self.line)
                nodes.append(("if", parsed.group("cond"), body, self.line))
                continue
            if verb == "set":
                parsed = re.fullmatch(SET, value)
                if not parsed:
                    raise TemplateError(f"cannot read {{% {value} %}}", self.path, self.line)
                nodes.append(("set", parsed.group("name"), parsed.group("value"), self.line))
                continue
            raise TemplateError(f"{{% {verb} %}} is outside the Jinja2 subset this renderer "
                                f"implements", self.path, self.line)
        if stop:
            raise TemplateError(f"a block is never closed (expected one of "
                                f"{', '.join(stop)})", self.path, self.line)
        return nodes, ""


def split_args(text: str) -> List[str]:
    """Split a macro argument list on top-level commas, keeping literals intact."""
    args: List[str] = []
    current: List[str] = []
    depth, quote = 0, ""
    for char in text:
        if quote:
            current.append(char)
            if char == quote:
                quote = ""
            continue
        if char in ("'", '"'):
            quote = char
        elif char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
        elif char == "," and depth == 0:
            args.append("".join(current).strip())
            current = []
            continue
        current.append(char)
    if "".join(current).strip():
        args.append("".join(current).strip())
    return args


def render(text: str, context: Mapping[str, Any], path: Optional[Path] = None) -> str:
    """Render ``text`` with ``context``. Raises ``TemplateError`` rather than guessing."""
    renderer = _Renderer(tokenize(text, path), context, path)
    nodes, _ = renderer.parse()
    scope = dict(renderer.context)
    return "".join(renderer.render_node(node, scope) for node in nodes)


def render_file(name: str, context: Mapping[str, Any]) -> str:
    """Render a named template from ``iarch/lib/templates``."""
    path = TEMPLATE_DIR / name
    if not path.is_file():
        raise TemplateError("no such template", TEMPLATE_DIR / name)
    return render(path.read_text(encoding="utf-8"), context, path)


def subset_template_names() -> List[str]:
    """The shipped templates, for the equality test that keeps the subset honest."""
    return sorted(p.name for p in TEMPLATE_DIR.glob("*.j2"))
