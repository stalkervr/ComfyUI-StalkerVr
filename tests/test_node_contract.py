"""Contract checks for every node registered by this pack.

Run from the repository root:

    /mnt/ai/ComfyUI/.venv/bin/python -m unittest discover -s tests -t . -v

The checks are static: they import the node package and inspect ComfyUI class
attributes. Node functions are never executed, so no model, GPU or network
access is required.
"""

from __future__ import annotations

import unittest

from .comfy_bootstrap import STUBBED_MODULES, imported_node_modules, load_registry

NODE_MAPPINGS, DISPLAY_MAPPINGS = load_registry()
NODE_NAMES = sorted(NODE_MAPPINGS)


def _category_prefix() -> str:
    from .comfy_bootstrap import category_prefix

    return category_prefix()


class RegistryTableTest(unittest.TestCase):
    """NODE_CLASS_MAPPINGS and NODE_DISPLAY_NAME_MAPPINGS must stay symmetric."""

    def test_registration_tables_have_the_same_keys(self):
        missing_display = sorted(set(NODE_MAPPINGS) - set(DISPLAY_MAPPINGS))
        missing_class = sorted(set(DISPLAY_MAPPINGS) - set(NODE_MAPPINGS))
        self.assertEqual(
            missing_display,
            [],
            f"nodes without a display name: {missing_display}",
        )
        self.assertEqual(
            missing_class,
            [],
            f"display names without a class: {missing_class}",
        )

    def test_registered_values_are_classes(self):
        for name in NODE_NAMES:
            with self.subTest(node=name):
                self.assertTrue(
                    isinstance(NODE_MAPPINGS[name], type),
                    f"{name} is not a class",
                )

    def test_registry_is_not_empty(self):
        self.assertGreater(len(NODE_MAPPINGS), 0)
        print(f"\nRegistered nodes checked: {len(NODE_MAPPINGS)}")
        if STUBBED_MODULES:
            print("Host APIs replaced by stubs in this run:")
            for entry in STUBBED_MODULES:
                print(f"  - {entry}")


class DisplayNameTest(unittest.TestCase):
    """Issue #33: renames change display names only, class keys stay stable."""

    RENAMED = {
        "ImagesLoadWithMetadataList": "Load Image List",
        "ImageLoadWithMetadata": "Load Image (Metadata)",
        "ImageSaveWithMetadata": "Save Image (Metadata)",
        "TextLoadFromDirectoryList": "Load Text List",
        "TextLoadFromFile": "Load Text",
        "TextSaveToFile": "Save Text",
    }

    REMOVED = ("ImagesLoadWithMetadata", "TextLoadFromDirectory")

    def test_renamed_nodes_expose_the_new_display_names(self):
        for node_name, display_name in self.RENAMED.items():
            with self.subTest(node=node_name):
                self.assertIn(node_name, NODE_MAPPINGS, f"{node_name} is no longer registered")
                self.assertEqual(DISPLAY_MAPPINGS[node_name], display_name)

    def test_removed_nodes_are_absent_from_both_tables(self):
        for node_name in self.REMOVED:
            with self.subTest(node=node_name):
                self.assertNotIn(node_name, NODE_MAPPINGS)
                self.assertNotIn(node_name, DISPLAY_MAPPINGS)


class NodeContractTest(unittest.TestCase):
    """Every registered node must expose a valid ComfyUI interface."""

    def test_function_attribute_is_declared(self):
        for name in NODE_NAMES:
            with self.subTest(node=name):
                function_name = getattr(NODE_MAPPINGS[name], "FUNCTION", None)
                self.assertIsInstance(function_name, str, f"{name} has no FUNCTION")
                self.assertTrue(function_name.strip(), f"{name} has an empty FUNCTION")

    def test_function_method_exists(self):
        for name in NODE_NAMES:
            with self.subTest(node=name):
                node_class = NODE_MAPPINGS[name]
                function_name = getattr(node_class, "FUNCTION", None)
                if not isinstance(function_name, str):
                    self.fail(f"{name} has no usable FUNCTION")
                method = getattr(node_class, function_name, None)
                self.assertIsNotNone(method, f"{name}.{function_name}() does not exist")
                self.assertTrue(callable(method), f"{name}.{function_name} is not callable")

    def test_input_types_is_declared_and_callable(self):
        for name in NODE_NAMES:
            with self.subTest(node=name):
                node_class = NODE_MAPPINGS[name]
                input_types = getattr(node_class, "INPUT_TYPES", None)
                self.assertIsNotNone(input_types, f"{name} has no INPUT_TYPES")
                self.assertTrue(callable(input_types), f"{name}.INPUT_TYPES is not callable")

    def test_input_types_returns_valid_structure(self):
        for name in NODE_NAMES:
            with self.subTest(node=name):
                spec = NODE_MAPPINGS[name].INPUT_TYPES()
                self.assertIsInstance(spec, dict, f"{name}.INPUT_TYPES() must return a dict")
                for section, values in spec.items():
                    if section == "hidden":
                        # ComfyUI declares hidden inputs as name -> hidden type name.
                        self.assertIsInstance(values, dict, f"{name}: hidden must be a dict")
                        for widget_name, hidden_type in values.items():
                            self.assertIsInstance(
                                hidden_type,
                                str,
                                f"{name}.hidden.{widget_name} must be a string type name",
                            )
                            self.assertTrue(
                                hidden_type.strip(),
                                f"{name}.hidden.{widget_name} has an empty type name",
                            )
                    elif section in ("required", "optional"):
                        self.assertIsInstance(values, dict, f"{name}: {section} must be a dict")
                        for widget_name, widget in values.items():
                            self.assertIsInstance(
                                widget,
                                tuple,
                                f"{name}.{section}.{widget_name} must be a tuple",
                            )
                            self.assertGreaterEqual(
                                len(widget),
                                1,
                                f"{name}.{section}.{widget_name} needs a type",
                            )
                            self.assertIsInstance(
                                widget[0],
                                (str, list, tuple),
                                f"{name}.{section}.{widget_name} has no valid type entry",
                            )
                    else:
                        self.fail(f"{name}.INPUT_TYPES() has an unexpected section: {section}")

    def test_return_types_match_return_names(self):
        for name in NODE_NAMES:
            with self.subTest(node=name):
                node_class = NODE_MAPPINGS[name]
                return_types = getattr(node_class, "RETURN_TYPES", None)
                return_names = getattr(node_class, "RETURN_NAMES", None)
                if return_types is None:
                    self.assertIsNone(
                        return_names,
                        f"{name} declares RETURN_NAMES without RETURN_TYPES",
                    )
                    continue
                self.assertIsInstance(return_types, (tuple, list), f"{name}.RETURN_TYPES must be a tuple")
                for entry in return_types:
                    self.assertIsInstance(entry, str, f"{name}.RETURN_TYPES contains a non-string entry")
                if return_names is None:
                    continue
                self.assertEqual(
                    len(return_types),
                    len(return_names),
                    f"{name}: {len(return_types)} RETURN_TYPES vs {len(return_names)} RETURN_NAMES",
                )

    def test_category_is_declared(self):
        for name in NODE_NAMES:
            with self.subTest(node=name):
                category = getattr(NODE_MAPPINGS[name], "CATEGORY", None)
                self.assertIsInstance(category, str, f"{name} has no CATEGORY")
                self.assertTrue(category.strip(), f"{name} has an empty CATEGORY")

    def test_category_uses_project_prefix(self):
        prefix = _category_prefix()
        for name in NODE_NAMES:
            with self.subTest(node=name):
                category = getattr(NODE_MAPPINGS[name], "CATEGORY", None)
                if isinstance(category, str):
                    self.assertTrue(
                        category == prefix or category.startswith(f"{prefix}/"),
                        f"{name}: CATEGORY {category!r} does not start with {prefix!r}",
                    )


class RegistrationCoverageTest(unittest.TestCase):
    """A node class that exists must also be reachable through the registry."""

    def test_every_node_class_is_registered(self):
        registered = {id(node_class) for node_class in NODE_MAPPINGS.values()}
        unregistered = []
        for module in imported_node_modules():
            for node_class in vars(module).values():
                if not isinstance(node_class, type):
                    continue
                if node_class.__module__ != module.__name__:
                    continue
                if not (hasattr(node_class, "FUNCTION") and hasattr(node_class, "CATEGORY")):
                    continue
                if id(node_class) not in registered:
                    unregistered.append(f"{module.__name__}.{node_class.__name__}")
        self.assertEqual(
            unregistered,
            [],
            f"node classes missing from NODE_CLASS_MAPPINGS: {sorted(unregistered)}",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
