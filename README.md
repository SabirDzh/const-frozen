# Const

**English** | [Русский](README.ru.md)

**Const** is a small, dependency-free Python library for declaring
immutable constant classes with computed, read-only properties.

It lets you describe configuration or a set of constants as a class,
freeze nested `dict`/`list`/`set`/`tuple` values, and forbid accidental
attribute modification or instantiation.

- Standard library only, no external dependencies.
- Requires Python **3.13+** (PEP 695 generic syntax is used).
- License: not specified in the repository.
- Import: `from Const import Const, constproperty`.

## Features

- Attribute freezing at class creation time:
  - `dict` → `types.MappingProxyType`;
  - `list` → `tuple`;
  - `set` → `frozenset`;
  - `tuple` → `tuple` (with recursive freezing of items).
- Forbids attribute assignment (`config.PORT = ...`), deletion
  (`del config.PORT`), and instantiation (`config()`).
- Computed `@constproperty` attributes with return type preserved for
  static type checkers.
- `as_dict()` method returning all constants of the class and its
  ancestors.
- Inheritance: a subclass may add or override constants at class
  definition time.

## Installation

The package is not published on PyPI yet (see
[Why the name `Const` on PyPI is unavailable](#why-the-name-const-on-pypi-is-unavailable)).
Local installation from the repository:

```bash
# editable install for development
uv sync

# or install the built wheel into another environment
uv build
pip install dist/const-1.0.0-py3-none-any.whl
```

## Quick start

```python
from Const import Const, constproperty


class config(Const):
    HOST = "localhost"
    PORT = 8080
    ALLOWED_HOSTS = ["localhost", "127.0.0.1"]
    FEATURES = {"auth": True, "limits": [10, 20]}

    @constproperty
    def get_url(cls) -> str:
        return f"http://{cls.HOST}:{cls.PORT}"


print(config.PORT)               # 8080
print(config.ALLOWED_HOSTS)      # ('localhost', '127.0.0.1')
print(config.FEATURES["limits"]) # (10, 20)
print(config.get_url)            # http://localhost:8080
print(config.as_dict())
# {'HOST': 'localhost', 'PORT': 8080, 'ALLOWED_HOSTS': ('localhost', '127.0.0.1'),
#  'FEATURES': mappingproxy({'auth': True, 'limits': (10, 20)}),
#  'get_url': 'http://localhost:8080'}

config.PORT = 9090  # AttributeError: config immutable
del config.PORT     # AttributeError: config immutable
config()            # TypeError: config immutable
config.FEATURES["x"] = 1  # TypeError: 'mappingproxy' object does not support item assignment
```

Inheritance and property overrides:

```python
class Base(Const):
    NAME = "base"

    @constproperty
    def upper_name(cls) -> str:
        return cls.NAME.upper()


class Child(Base):
    NAME = "child"


assert Base.upper_name == "BASE"
assert Child.upper_name == "CHILD"
```

`constproperty` is recomputed on **every** access (no caching), so the
value always reflects the class through which it was requested.

## API

### `Const`

Base class for declaring constants. Subclasses automatically receive the
`ConstMeta` metaclass. Instances cannot be created.

### `ConstMeta(type)`

The metaclass that:

- freezes non-dunder attributes via `_freeze` in `__new__`;
- raises `AttributeError("<Name> immutable")` in `__setattr__` and
  `__delattr__`;
- raises `TypeError("<Name> immutable")` in `__call__`;
- provides `as_dict() -> dict[str, Any]`.

### `constproperty[T]`

Read-only descriptor for a computed property:

```python
class constproperty[T]:
    def __init__(self, func: Callable[[Any], T]) -> None: ...
    def __get__(self, instance: Any, owner: type) -> T: ...
```

The wrapped function receives the owning class `owner` (not an
instance), so the property works both when accessed on a class and on an
instance of a regular class. The return type `T` is inferred from the
function annotation.

### `_freeze(value)`

Internal recursive function for freezing built-in collections. It does
not freeze arbitrary user objects, `bytearray`, `deque`, etc.; cyclic
references cause `RecursionError`.

Detailed English docstrings with arguments, return values, and notes are
provided for every class and method in
[`src/Const/core.py`](src/Const/core.py) and
[`src/Const/descriptors.py`](src/Const/descriptors.py).

## Comparison with other solutions

| Solution | Runtime write protection | Deep freezing of nested `dict`/`list`/`set` | Computed properties | No instance required | External dependencies | Python |
|---|---|---|---|---|---|---|
| **Const (this library)** | Yes: `AttributeError` / `TypeError` | Yes, for built-in collections | Yes, `@constproperty` | Yes | None | 3.13+ |
| `typing.Final` / module constants | No (type hint only) | No | No (plain functions) | Yes | None | 3.8+ |
| `enum.Enum` | Partial: members and class cannot be reassigned | No | Via `@property` on members, not on the class | No, members are instances | None | 3.4+ |
| `@dataclass(frozen=True)` | Yes, for instance fields | No, nested lists/dicts remain mutable | Yes, via `@property` | No, an instance is required | None | 3.7+ |
| `attrs` with `@frozen` | Yes, for instance fields | No (converters required) | Yes, via `@property` | No | Yes (`attrs`) | 3.9+ |
| `pydantic` with `frozen=True` | Yes, for model fields | No by default | Yes, via `@computed_field` | No | Yes (`pydantic`, `pydantic-core`) | 3.10+ |
| `immutables` / `pyrsistent` | Yes, for their own collections | Yes, for their collection types | Not about class constants | Yes | Yes | 3.8+ |
| `final-class` | Prevents inheritance/instantiation, no data freezing | No | No | Yes | Yes | 3.6+ |
| `types.MappingProxyType` manually | Single mapping only | No (manual recursion needed) | No | Yes | None | 3.x |
| `const` (PyPI) | — | — | — | — | — | — |

### Pros and cons in detail

**Const (this library)**

- Pros: zero dependencies; very small and predictable codebase;
  recursive freezing of the most common containers; convenient
  class-based configuration declaration; computed properties with type
  inference; `as_dict()` for export/serialization; no instantiation.
- Cons: Python 3.13+ only; does not freeze arbitrary mutable objects
  (custom classes, `bytearray`, `deque`); not a security boundary (see
  below); no validation/coercion, schema, or JSON serialization out of
  the box; does not forbid subclassing; the `Const` distribution name is
  taken on PyPI; values are visible via introspection (`__dict__`,
  `as_dict()`), so it is not a secret store.

**`typing.Final` and module constants**

- Pros: built in, works everywhere, zero runtime overhead, familiar.
- Cons: `Final` is checked only by static analyzers and does nothing at
  runtime; `module.DICT["x"] = 1` and `module.X = 1` still work; no
  computed properties with class semantics.

**`enum.Enum`**

- Pros: standard library, fixed set of named members, members cannot be
  reassigned, iteration, `auto()`, `Flag`/`IntEnum`, good typing and
  serialization support.
- Cons: it is an enumeration rather than a namespace of arbitrary
  heterogeneous constants; values are not recursively frozen; members
  are instances, so access goes through instances; more overhead and
  subclassing/extension restrictions; class-level properties do not give
  the same syntax as `@constproperty`.

**`dataclass(frozen=True)`**

- Pros: standard library, typed fields, generated
  `__init__`/`__repr__`/`__eq__`/`__hash__`, field assignment is
  forbidden, convenient for data records and config objects.
- Cons: requires an instance (`cfg = Config()`), introducing object
  lifecycle and instantiation overhead; nested `list`/`dict` values are
  not frozen; mutable defaults are forbidden (need `default_factory`);
  class-level constant access does not work like `Const`; bypass via
  `object.__setattr__` is possible.

**`attrs` (`@frozen`)**

- Pros: very flexible, validators/converters, slots, fast, supports
  older Python versions, great ecosystem.
- Cons: external dependency; designed for data classes with instances;
  deep container freezing is not enabled by default; overkill for a
  simple set of constants.

**`pydantic` (`model_config = ConfigDict(frozen=True)`)**

- Pros: validation and coercion, JSON Schema, serialization, nested
  models, FastAPI ecosystem.
- Cons: heavy dependency (including `pydantic-core` in Rust); model
  creation/validation is significantly slower than a plain class;
  overkill for constants; nested containers are not necessarily
  immutable by default; API/behavior changes across major versions.

**`immutables` and `pyrsistent`**

- Pros: true immutable collections (Map, Set, Vector/PVector) with
  efficient updates via structural sharing; great for functional style
  and large data.
- Cons: these are collections, not constant classes or metaclasses; no
  `constproperty` or `as_dict`; external dependencies; values need
  conversion and serialization.

**`final-class`**

- Pros: small dependency, prevents subclassing and/or instantiation.
- Cons: does not freeze data or nested containers, no computed
  properties or `as_dict`; solves a different problem.

**Manual `MappingProxyType`**

- Pros: standard library, genuinely read-only mapping, zero
  dependencies.
- Cons: protects only one level; nested `dict`/`list` values must be
  wrapped manually; does not prevent class attribute reassignment; no
  declarative API or computed properties.

### Why the name `Const` on PyPI is unavailable

At the time of checking, `https://pypi.org/pypi/const/json` returns:

- **name:** `Const`
- **version:** `0.0.0`
- **summary:** `a static site generator`
- **author:** `sijad`
- **homepage:** `https://const.site`
- **license:** MIT
- **classifiers:** `Development Status :: 1 - Planning`
- **description:** empty string
- **requires_dist:** absent
- **release `0.0.0` files:** empty list — no wheel or sdist can be
  downloaded

So it is not a constants library or a working package at all: it is a
registered placeholder name (empty metadata, no distributions). It does
not overlap functionally with our library, but because PyPI normalizes
names case-insensitively (`Const` == `const`), the name `const` is
reserved and cannot be used to publish this project.

Options:

1. Publish under a unique distribution name while keeping the `Const`
   import name, for example `const-frozen`, `constprops`, or
   `constproperty` (these names are available on PyPI). Distribution
   names and imported package names do not have to match:
   `pip install const-frozen`, then
   `from Const import Const, constproperty`.
2. Request a name transfer from the owner via PyPI (PEP 541) — not
   guaranteed, especially for an empty placeholder package.

## Performance

Measured on macOS arm64, Python **3.13.17**, `timeit.repeat` (minimum of
5 runs; 1,000,000 iterations for attribute access, 20,000 for class
creation). Absolute numbers depend on hardware; orders of magnitude and
ratios matter.

| Operation | Time |
|---|---:|
| Plain class attribute (`Plain.PORT`) | ~5.8 ns |
| `Const` class attribute (`config.PORT`) | ~9.1 ns |
| `@constproperty` (f-string computation) | ~99.4 ns |
| Plain method call with the same computation | ~63.4 ns |
| `frozen` dataclass instance attribute | ~10.1 ns |
| Manual dict of two constants | ~30.0 ns |
| `config.as_dict()` (2 constants + 1 property) | ~605.0 ns |
| Creating a plain class with nested data | ~2.35 µs |
| Creating a `Const` class with the same data | ~4.67 µs |
| `import Const` (including `typing`) | ~1.9 ms |

Conclusions:

- Reading a constant is essentially free and comparable to a plain class
  or frozen dataclass (a few nanoseconds difference).
- `@constproperty` is not cached and calls a Python function every time:
  about 1.5× slower than a plain method call due to descriptor overhead.
  For hot loops, store the value in a regular class constant.
- `as_dict()` walks the MRO, calls `getattr` (evaluating
  `constproperty`), and creates a new dict on every call — ~0.6 µs for a
  small class. Cache the result if it is used on a hot path.
- The main overhead of `Const` is one-time freezing at class creation
  (~2× a plain class) and module import. Runtime reads are almost free.

## Security

### What the library actually guarantees

- Protection against **accidental** modification: `config.X = ...`,
  `del config.X`, and `config()` raise exceptions; the rule is inherited
  by all `Const` subclasses.
- New frozen objects are created for `dict`/`list`/`set`/`tuple` at
  class creation, so subsequent mutation of an original dict/list
  passed into an attribute does not affect the class.
- Nested built-in collections are protected at every level:
  `MappingProxyType` does not support item assignment/deletion, and
  `tuple`/`frozenset` are immutable.
- No dependencies, no `eval`/`exec`, no network or file operations, no
  deserialization — a tiny attack surface and easy audit (about 100 lines
  of code).
- `as_dict()` returns a new outer dict: mutating it does not affect the
  class, and nested values remain frozen.

### What the library does not guarantee

- It is **not a security boundary** against code running in the same
  process. In Python, class-level immutability can be bypassed:
  ```python
  type.__setattr__(config, "PORT", 9999)  # works; ConstMeta.__setattr__ is not called
  ```
  We verified this on the current version. Similarly, `ctypes`, `gc`, and
  direct access to interpreter internals can change anything.
- `_freeze` freezes only built-in `dict`, `list`, `set`, and `tuple`.
  User-defined classes, `bytearray`, `array`, `deque`, `UserDict`, and
  other mutable types remain mutable, as do objects referenced by them:
  ```python
  class Box:
      def __init__(self): self.items = []

  class holder(Const):
      BOX = Box()

  holder.BOX.items.append(1)  # works
  ```
- Functions and other callables declared in a class are not frozen:
  their attributes and `__globals__` can be mutated.
- Cyclic structures cause `RecursionError` during freezing, and very
  deep nesting can exhaust the stack.
- The library does not provide confidentiality: all values are visible
  via `config.X`, `config.__dict__`, `config.as_dict()`, and
  `dir(config)`. Do not store secrets in `Const` expecting them to be
  hidden.
- Inheritance is allowed: a subclass may declare different values at
  creation. If you need protection against a subclass replacing the
  class, it is not provided here.
- `constproperty` runs an arbitrary function on every read: side
  effects, exceptions, and computation cost are the user's
  responsibility; the result is not cached.

For untrusted code or strict integrity requirements, use process
boundaries/access control, input validation, and immutable data
structures rather than relying on the metaclass alone.

## Testing and local verification

Tests use standard `unittest` (no extra dependencies):

```bash
# 16 tests: freezing, restrictions, constproperty, as_dict, docstrings
uv run python -m unittest discover -s tests -v

# build wheel and sdist
uv build
```

Verifying the built package in a clean environment:

```bash
uv venv /tmp/const-check
uv pip install --python /tmp/const-check/bin/python dist/const-1.0.0-py3-none-any.whl
/tmp/const-check/bin/python -c "from Const import Const, constproperty; print('ok')"
```

## Limitations and roadmap

- Python 3.13+ due to PEP 695 (`class constproperty[T]`); supporting
  3.10–3.12 would require reverting to `Generic[T]`/`TypeVar`.
- No freezing of user-defined mutable types or cyclic structures.
- No value type validation or JSON/YAML export.
- Not published on PyPI because the name `const` is taken.
