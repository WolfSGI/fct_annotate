# Changelog

## 0.3 (2024-12-24)

### Breaking changes

- The same function can be annotated several times with the same annotation:
  `find` yields each of them, from the top decorator to the bottom one. Only
  the top one used to be kept, silently.
- What is stored on the function is a tuple of what `dump` returns.
- `find` reads the namespaces of the instance and its classes, or of the
  module. It ignores what only exists through `__getattr__`, `__dir__` or a
  slot.
- `predicate` receives the function under the wrappers, instead of the member,
  and only if it is annotated.
- The default `__key__` of `Annotation` is `__annotation__`. It used to be
  `__annotations__`, which replaced the type hints of the function. The
  classes made by `annotation` have their own key, and are not concerned.

### New features

- `scan` yields the annotations with the names of the attributes, without
  binding anything.
- `find` reads each namespace once, and is several times faster.

### Fixes

- `find` doesn't run the properties anymore.
- `find` returns the functions wrapped in a callable object.
- `find` returns a copy of the dict: changing it leaves the annotation
  untouched.
- The class decorated by `annotation` keeps its name, module and docstring.
