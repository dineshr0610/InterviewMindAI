import collections.abc
import types
import typing


def render(tp):
    if tp is None or tp is type(None):
        return "None"
    if tp is typing.Any:
        return "Any"
    if isinstance(tp, typing.TypeVar):
        return tp.__name__
    origin, args = typing.get_origin(tp), typing.get_args(tp)
    if origin is typing.Annotated:
        return render(args[0])
    if origin is typing.Union or origin is types.UnionType:
        members = [a for a in args if a is not type(None)] + [a for a in args if a is type(None)]
        return " | ".join(render(a) for a in members)
    if origin is typing.Literal:
        return "Literal[" + ", ".join(repr(a) for a in args) + "]"
    if origin is collections.abc.Callable:
        params, ret = args
        inner = "..." if params is Ellipsis else "[" + ", ".join(render(p) for p in params) + "]"
        return f"Callable[{inner}, {render(ret)}]"
    if origin is tuple:
        if not args:
            return "tuple[()]" if getattr(tp, "__args__", None) == () else "tuple"
        if len(args) == 2 and args[1] is Ellipsis:
            return f"tuple[{render(args[0])}, ...]"
        return "tuple[" + ", ".join(render(a) for a in args) + "]"
    if origin is not None:
        if not args:
            return origin.__name__
        return origin.__name__ + "[" + ", ".join(render(a) for a in args) + "]"
    return tp.__name__
