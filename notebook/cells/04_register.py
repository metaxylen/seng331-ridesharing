# %%
# The modules below are written for a normal Python package (src/ridesim/*.py). In this notebook each
# one is a code cell; the helper below registers a cell under its module name so that the next cells
# can use ordinary imports such as `from ridesim.config import SimConfig`.
import sys
import types


def register_module(name, namespace, names):
    """Register the names defined by one cell as the module `name` (e.g. 'ridesim.model')."""
    module = types.ModuleType(name)
    for attr in names:
        if attr in namespace:
            obj = namespace[attr]
            if isinstance(obj, (type, types.FunctionType)) and getattr(obj, "__module__", None) == "__main__":
                obj.__module__ = name
            setattr(module, attr, obj)
    sys.modules[name] = module
    setattr(sys.modules["ridesim"], name.split(".", 1)[1], module)


# An empty package called `ridesim` that will hold the modules.
sys.modules["ridesim"] = types.ModuleType("ridesim")
sys.modules["ridesim"].__path__ = []
