import pytest
from functools import cached_property, lru_cache, update_wrapper
from types import ModuleType
from fct_annotate import annotation


@annotation("example")
class example:
    name: str
    title: str


def test_empty_annotation():

    class Empty:
        ...


    found = list(example.find(Empty))
    assert found == []


def test_simple_cls_annotation():

    class Simple:

        @example(name='name', title='title')
        def whatever(self):
            ...


    found = list(example.find(Simple))
    assert found == [
        (
            {
                'name': 'name',
                'title': 'title',
            },
            Simple.whatever,
        )
    ]


def test_simple_obj_annotation():

    class Simple:

        @example(name='name', title='title')
        def whatever(self):
            ...


    obj = Simple()
    found = list(example.find(obj))
    assert found == [
        (
            {
                'name': 'name',
                'title': 'title',
            },
            obj.whatever,
        )
    ]


def test_inheritence_annotation():

    class Simple:

        @example(name='name', title='title')
        def whatever(self):
            ...


    class NotSoSimple(Simple):
        ...


    obj = NotSoSimple()
    found = list(example.find(obj))
    assert found == [
        (
            {
                'name': 'name',
                'title': 'title',
            },
            obj.whatever,
        )
    ]


def test_override_annotation():

    class Simple:

        @example(name='name', title='title')
        def whatever(self):
            ...


    class NotSoSimple(Simple):

        @example(name='other name', title='other title')
        def whatever(self):
            ...


    obj = NotSoSimple()
    found = list(example.find(obj))
    assert found == [
        (
            {
                'name': 'other name',
                'title': 'other title',
            },
            obj.whatever,
        )
    ]


def test_private_annotation():

    with pytest.raises(NameError):
        class Simple:

            @example(name='name', title='title')
            def __test__(self):
                ...


def test_class_annotation():

    with pytest.raises(TypeError):
        @example(name='name', title='title')
        class Simple:
            ...


def test_decorated_annotation():

    class Simple:

        @example(name='name', title='title')
        @classmethod
        def whatever(self):
            ...


    obj = Simple()
    found = list(example.find(obj))
    assert found == [
        (
            {
                'name': 'name',
                'title': 'title',
            },
            obj.whatever,
        )
    ]


def test_barren_annotation():

    @annotation("useless")
    class barren:
        pass

    class Simple:

        @barren()
        def whatever(self):
            ...

        @barren()
        def something_else(self):
            ...

    obj = Simple()
    found = list(barren.find(obj))
    assert found == [
        (
            {},
            obj.something_else,
        ),
        (
            {},
            obj.whatever,
        ),
    ]


def test_annotation_dump():

    @annotation("useless")
    class barren:

        def dump(self, component):
            return {'overridden': True}


    class Simple:

        @barren()
        def whatever(self):
            ...

        @barren()
        def something_else(self):
            ...

    obj = Simple()
    found = list(barren.find(obj))
    assert found == [
        (
            {'overridden': True},
            obj.something_else,
        ),
        (
            {'overridden': True},
            obj.whatever,
        ),
    ]


def test_find_does_not_run_properties():

    class Simple:

        @property
        def broken(self):
            raise RuntimeError("This should not run.")

        @example(name='name', title='title')
        def whatever(self):
            ...

    obj = Simple()
    assert [func for _, func in example.find(obj)] == [obj.whatever]


@pytest.mark.parametrize("wrapper", [classmethod, staticmethod, lru_cache])
def test_wrapped_annotation(wrapper):

    class Simple:

        @example(name='outside', title='title')
        @wrapper
        def outside(*args):
            ...

        @wrapper
        @example(name='inside', title='title')
        def inside(*args):
            ...

    for component in (Simple, Simple()):
        found = [(ann['name'], func) for ann, func in example.find(component)]
        assert found == [
            ('inside', component.inside),
            ('outside', component.outside),
        ]


def test_callable_object_annotation():

    class Wrapper:

        def __init__(self, func):
            update_wrapper(self, func)

        def __call__(self):
            ...

    class Simple:

        @example(name='name', title='title')
        @Wrapper
        def whatever(self):
            ...

    assert list(example.find(Simple())) == [
        ({'name': 'name', 'title': 'title'}, Simple.whatever)
    ]


def test_module_annotation():
    module = ModuleType("module")

    @example(name='name', title='title')
    def whatever():
        ...

    module.whatever = whatever
    module.Class = type("Class", (), {"whatever": whatever})
    assert list(example.find(module)) == [
        ({'name': 'name', 'title': 'title'}, whatever)
    ]


def test_annotated_twice():

    class Simple:

        @example(name='top', title='title')
        @lru_cache
        @example(name='bottom', title='title')
        def second(self):
            ...

        @example(name='first', title='title')
        def first(self):
            ...

    obj = Simple()
    found = [(ann['name'], func) for ann, func in example.find(obj)]
    assert found == [
        ('first', obj.first),
        ('top', obj.second),
        ('bottom', obj.second),
    ]


def test_different_annotations():

    @example(name='name', title='title')
    def whatever():
        ...

    @annotation("other")
    class other:
        pass

    other()(whatever)

    class Simple:
        method = whatever

    assert next(example.find(Simple))[0]['name'] == 'name'
    assert next(other.find(Simple))[0] == {}


def test_found_annotation_is_a_copy():

    class Simple:

        @example(name='name', title='title')
        def whatever(self):
            ...

    next(example.find(Simple))[0]['name'] = 'changed'
    assert next(example.find(Simple))[0]['name'] == 'name'


def test_annotation_identity():

    @annotation("documented")
    class documented:
        """Some documentation."""

    assert documented.__name__ == 'documented'
    assert documented.__module__ == __name__
    assert documented.__doc__ == "Some documentation."


def test_overridden_find():

    @annotation("sorted")
    class ordered:
        order: int

        @classmethod
        def find(cls, component):
            return sorted(super().find(component), key=lambda x: x[0]['order'])

    class Simple:

        @ordered(order=2)
        def first(self):
            ...

        @ordered(order=1)
        def second(self):
            ...

    assert [ann['order'] for ann, _ in ordered.find(Simple)] == [1, 2]


def test_find_skips_cached_properties():

    class Simple:

        @cached_property
        def broken(self):
            raise RuntimeError("This should not run.")

        @example(name='name', title='title')
        def whatever(self):
            ...

    obj = Simple()
    assert [func for _, func in example.find(obj)] == [obj.whatever]


def test_scan():

    class Base:

        @example(name='base', title='title')
        def second(self):
            ...

        @example(name='hidden', title='title')
        def hidden(self):
            ...

    class Simple(Base):

        hidden = None

        @example(name='simple', title='title')
        def first(self):
            ...

    expected = [
        ('first', {'name': 'simple', 'title': 'title'}),
        ('second', {'name': 'base', 'title': 'title'}),
    ]
    assert list(example.scan(Simple)) == expected
    assert list(example.scan(Simple())) == expected


def test_instance_attributes():

    @example(name='name', title='title')
    def whatever():
        ...

    class Slots:
        __slots__ = ()

        @example(name='slots', title='title')
        def method(self):
            ...

    class Simple:
        pass

    obj = Simple()
    obj.attribute = whatever
    assert [func for _, func in example.find(obj)] == [whatever]
    assert [ann['name'] for ann, _ in example.find(Slots())] == ['slots']
