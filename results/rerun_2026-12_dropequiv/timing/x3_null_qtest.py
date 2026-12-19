"""pytest plugin for the zero-mutant (fixed-cost) run of qtest: same command, same test, qtest generates no mutant."""
import importlib

for name in ("qtest._plugin_impl", "qtest.plugin"):
    module = importlib.import_module(name)
    if hasattr(module, "generate_all_mutants"):
        module.generate_all_mutants = lambda *a, **k: []
