# fct_annotate

Attach metadata to functions and methods with a decorator, and find them back
on a class, an instance or a module.

```
pip install fct_annotate
```

## Annotating and finding

An annotation is described like a dataclass. The key identifies it on the
functions:

```python
from fct_annotate import annotation


@annotation("form_button")
class trigger:
    name: str
    title: str
    order: int = 0


class Form:

    @trigger(name="save", title="Save")
    def save(self):
        return "saved"


form = Form()
[(ann, func)] = trigger.find(form)
assert ann == {"name": "save", "title": "Save", "order": 0}
assert func() == "saved"
```

The fields are given by keyword only. `find` yields the annotations in the
alphabetical order of the attributes, with the methods bound to the instance.
Properties are not run.

The annotations are inherited, but **a method that is overridden without the
decorator isn't annotated anymore**.

### What it costs

Nothing is cached: `find` goes through all the attributes each time it is
called, and the cost grows with their number. It does two things, and the
first one is available alone. `scan` yields the names and the annotations, and
`find` gets the attributes with these names. As `scan` binds nothing, it can
be called once on the class rather than on each instance:

```python
[(name, ann)] = trigger.scan(Form)
assert name == "save"
assert getattr(form, name)() == "saved"
```

## What can be annotated

Functions and methods with a public name, wrapped or not: `classmethod`,
`staticmethod`, and any decorator that sets `__wrapped__`, as
`functools.wraps` does. A class raises a `TypeError`, and a private name a
`NameError`.

The same function can be annotated several times. It is then found as many
times, from the top decorator to the bottom one:

```python
class Article:

    @trigger(name="save", title="Save")
    @trigger(name="apply", title="Apply")
    def save(self):
        return "saved"


assert [ann["name"] for ann, func in trigger.find(Article())] == [
    "save", "apply"]
```

The annotations are set on the function under the wrappers. So annotating a
function that already exists, like a method of a parent class, **adds an
annotation everywhere this function is used**.

## Customizing

`find` can be overridden, to sort the annotations for instance:

```python
@annotation("step")
class step:
    order: int

    @classmethod
    def find(cls, component):
        return sorted(super().find(component), key=lambda x: x[0]["order"])
```

`dump` decides what is stored. By default, it is the dict of the fields, whose
values are copied. Override it for values that can't be copied, or to add
something about the function:

```python
@annotation("documented")
class documented:

    def dump(self, component):
        return {"doc": component.__doc__}
```
