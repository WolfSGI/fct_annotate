import typing as t
from dataclasses import asdict, dataclass
from inspect import isclass, isroutine, unwrap
from operator import itemgetter


def namespace(component) -> dict[str, t.Any]:
    """The attributes by name, as they are stored: nothing is run."""
    names = {}
    klass = component if isclass(component) else type(component)
    for base in reversed(klass.__mro__):
        if base is not object:
            names.update(vars(base))
    if klass is not component:
        try:
            names.update(object.__getattribute__(component, "__dict__"))
        except AttributeError:
            pass  # Only slots.
    return names


@dataclass
class Annotation:
    __key__: t.ClassVar[str] = '__annotation__'

    @staticmethod
    def discriminator(component) -> Exception | None:
        if not isroutine(component):
            return TypeError(f"{component!r} is not a routine.")
        if component.__name__.startswith("_"):
            return NameError(f"{component!r} has a private name.")
        return None

    def dump(self, component):
        return asdict(self)

    @classmethod
    def predicate(cls, component):
        return cls.discriminator(component) is None

    def __call__(self, func):
        canonical = unwrap(func)
        if error := self.discriminator(canonical):
            raise error
        # The decorators are applied from the bottom, and read from the top.
        previous = getattr(canonical, self.__key__, ())
        setattr(canonical, self.__key__, (self.dump(func), *previous))
        return func

    @classmethod
    def scan(cls, obj_or_module):
        """Yield the annotations with the names of the attributes.

        A function annotated several times is found as many times.

        This is a full pass over the attributes, each time it is called.
        Nothing is run nor bound: the namespaces are read directly.
        """
        found = []
        for name, member in namespace(obj_or_module).items():
            # Only what can be or hold a function. A class can't.
            if isclass(member) or not (
                    callable(member) or hasattr(type(member), "__get__")):
                continue
            if hasattr(member, "__wrapped__"):
                member = unwrap(member)
            # Most of the functions are rejected here.
            values = getattr(member, cls.__key__, None)
            if values is not None and cls.predicate(member):
                found.append((name, values))

        found.sort(key=itemgetter(0))
        for name, values in found:
            for val in values:
                yield name, val.copy() if type(val) is dict else val

    @classmethod
    def find(cls, obj_or_module):
        """Yield the annotations with the functions, bound if need be."""
        for name, val in cls.scan(obj_or_module):
            yield val, getattr(obj_or_module, name)


def annotation(key: str):
    def annotation_decorator(cls):
        dc = dataclass(kw_only=True)(cls)
        return type(
            cls.__name__,
            (dc, Annotation),
            {
                "__key__": f"__annotation_{key}__",
                "__doc__": dc.__doc__,
                "__module__": cls.__module__,
                "__qualname__": cls.__qualname__,
            }
        )
    return annotation_decorator
