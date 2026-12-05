import argparse
import json
from pathlib import Path
from collections import Counter
from pyecore.resources import ResourceSet, URI


# ============================================================
# Loading
# ============================================================

def create_resource_set(ecore_file):
    """
    Create a ResourceSet and register the Ecore metamodel.
    """

    rset = ResourceSet()

    ecore_uri = URI(
        str(Path(ecore_file).resolve())
    )

    ecore_resource = rset.get_resource(ecore_uri)

    if not ecore_resource.contents:
        raise ValueError(
            f"No EPackage found in Ecore file: {ecore_file}"
        )

    epackage = ecore_resource.contents[0]

    if not epackage.nsURI:
        raise ValueError(
            f"The EPackage in '{ecore_file}' "
            "does not define an nsURI."
        )

    rset.metamodel_registry[epackage.nsURI] = epackage

    print(
        f"Registered metamodel: "
        f"{epackage.name} "
        f"(nsURI='{epackage.nsURI}')"
    )

    return rset


def load_xmi(rset, xmi_file):
    """
    Load an XMI model using an already configured ResourceSet.
    """

    xmi_uri = URI(
        str(Path(xmi_file).resolve())
    )

    resource = rset.get_resource(xmi_uri)

    if not resource.contents:
        raise ValueError(
            f"No root object found in model: {xmi_file}"
        )

    return resource.contents[0]

# ============================================================
# IDs
# ============================================================

def get_element_id(obj):
    """
    Retrieve the XMI ID assigned to an EObject by PyEcore.

    No artificial IDs are generated. Missing IDs raise
    an explicit error.
    """

    resource = obj.eResource

    if resource is None:
        raise ValueError(
            f"Element '{obj.eClass.name}' has no resource."
        )

    # Method 1: PyEcore internal ID
    element_id = getattr(obj, "_internal_id", None)

    if element_id:
        return str(element_id)

    # Method 2: Resource UUID dictionary
    for uuid, element in resource.uuid_dict.items():

        if element is obj:
            return str(uuid)

    raise ValueError(
        f"Missing XMI ID for element "
        f"'{obj.eClass.name}'. "
        f"Resource: {resource.uri}"
    )


# ============================================================
# Value serialization
# ============================================================

def serialize_value(value):
    if value is None:
        return None

    # Handle Ecore enumeration literals.
    # These are metamodel-defined values, not model elements.
    eclass = getattr(value, "eClass", None)

    if eclass is not None and eclass.name == "EEnumLiteral":
        return {
            "kind": "enum_literal",
            "name": value.name,
            "literal": value.literal,
            "value": value.value
        }

    # Handle collections.
    if isinstance(value, (list, tuple, set)):
        return [serialize_value(item) for item in value]

    # Handle model-element references.
    if eclass is not None:
        return {
            "id": get_element_id(value),
            "type": eclass.name
        }

    # Handle primitive and other attribute values.
    if isinstance(value, (str, int, float, bool)):
        return value

    return str(value)


# ============================================================
# Element description
# ============================================================


def describe_element(obj):
    """
    Create a metamodel-independent snapshot of an EObject.

    Attributes are serialized as values.
    All EReferences are represented uniformly using target IDs
    and reference metadata.
    """

    element_id = get_element_id(obj)

    result = {
        "id": element_id,
        "type": obj.eClass.name,
        "attributes": {},
        "references": {}
    }

    # --------------------------------------------------------
    # Attributes
    # --------------------------------------------------------

    for attribute in obj.eClass.eAllAttributes():

        try:
            value = getattr(obj, attribute.name)
        except Exception:
            continue

        if value is None:
            continue

        # PyEcore may expose many-valued attributes through
        # collection types such as ESet or EOrderedSet.
        if attribute.many:
            value = list(value)

            if not value:
                continue

        result["attributes"][attribute.name] = serialize_value(value)

    # --------------------------------------------------------
    # References
    # --------------------------------------------------------

    for reference in obj.eClass.eAllReferences():

        value = getattr(obj, reference.name)

        # Normalize every reference to a list of targets.
        if value is None:
            targets = []
        elif reference.many:
            targets = list(value)
        else:
            targets = [value]

        target_descriptions = []

        for target in targets:

            if target is None:
                continue

            target_descriptions.append({
                "id": get_element_id(target),
                "type": target.eClass.name
            })

        # Preserve the order only when the metamodel declares
        # the reference as ordered.
        if not reference.ordered:
            target_descriptions.sort(
                key=lambda item: (item["id"], item["type"])
            )

        result["references"][reference.name] = {
            "targets": target_descriptions,
            "containment": reference.containment,
            "many": reference.many,
            "ordered": reference.ordered,
            "unique": reference.unique
        }

    return result



# ============================================================
# Collect elements
# ============================================================

def collect_elements(root):
    """
    Collect all model elements recursively using their XMI IDs.

    Only containment references are traversed. Non-containment
    references are handled separately by describe_element().
    """
    elements = {}
    visited = set()

    def visit(obj):
        if obj is None:
            return

        # Prevent revisiting the same EObject.
        object_identity = id(obj)

        if object_identity in visited:
            return

        visited.add(object_identity)

        element_id = get_element_id(obj)

        if element_id in elements:
            raise ValueError(
                f"Duplicate XMI ID '{element_id}' detected "
                f"in the model."
            )

        elements[element_id] = describe_element(obj)

        # Traverse contained elements.
        for reference in obj.eClass.eAllReferences():

            if not reference.containment:
                continue

            value = getattr(obj, reference.name)

            if value is None:
                continue

            # A many-valued reference returns a collection (e.g., ESet).
            if reference.many:
                children = list(value)
            else:
                children = [value]

            for child in children:
                if child is not None:
                    visit(child)

    visit(root)

    return elements


# ============================================================
# Change detector
# ============================================================


def detect_changes(base, version, version_name):

    changes = []

    base_ids = set(base)
    version_ids = set(version)

    # --------------------------------------------------------
    # ADD
    # --------------------------------------------------------

    for element_id in sorted(version_ids - base_ids):

        element = version[element_id]

        changes.append({
            "change_id": f"{version_name}-ADD-{element_id}",
            "version": version_name,
            "operation": "ADD",
            "element": element
        })

    # --------------------------------------------------------
    # DELETE
    # --------------------------------------------------------

    for element_id in sorted(base_ids - version_ids):

        element = base[element_id]

        changes.append({
            "change_id": f"{version_name}-DELETE-{element_id}",
            "version": version_name,
            "operation": "DELETE",
            "element": element
        })

    # --------------------------------------------------------
    # UPDATE
    # --------------------------------------------------------

    for element_id in sorted(base_ids & version_ids):

        before = base[element_id]
        after = version[element_id]

        # ================================================
        # Attribute changes
        # ================================================

        before_attributes = before["attributes"]
        after_attributes = after["attributes"]

        attribute_names = (
            set(before_attributes) |
            set(after_attributes)
        )

        for name in sorted(attribute_names):

            old_value = before_attributes.get(name)
            new_value = after_attributes.get(name)

            if old_value != new_value:

                changes.append({
                    "change_id":
                        f"{version_name}-UPDATE-"
                        f"{element_id}-{name}",

                    "version": version_name,
                    "operation": "UPDATE_ATTRIBUTE",

                    "element": {
                        "id": element_id,
                        "type": after["type"]
                    },

                    "property": {
                        "name": name,
                        "kind": "attribute"
                    },

                    "old_value": old_value,
                    "new_value": new_value
                })

        # ================================================
        # Reference changes
        # ================================================

        before_references = before["references"]
        after_references = after["references"]

        reference_names = (
            set(before_references) |
            set(after_references)
        )

        for name in sorted(reference_names):

            old_reference = before_references.get(
                name,
                {
                    "targets": [],
                    "containment": False,
                    "many": False,
                    "ordered": True,
                    "unique": True
                }
            )

            new_reference = after_references.get(
                name,
                {
                    "targets": [],
                    "containment": False,
                    "many": False,
                    "ordered": True,
                    "unique": True
                }
            )

            old_targets = old_reference["targets"]
            new_targets = new_reference["targets"]

            # The snapshots already normalize unordered
            # references, so direct comparison is sufficient.
            if old_targets != new_targets:

                def unmatched_targets(source, other):
                    other_counts = Counter(
                        target["id"] for target in other
                    )

                    unmatched = []

                    for target in source:
                        target_id = target["id"]

                        if other_counts[target_id] > 0:
                            other_counts[target_id] -= 1
                        else:
                            unmatched.append(target)

                    return unmatched


                added_targets = unmatched_targets(
                    new_targets,
                    old_targets
                )

                removed_targets = unmatched_targets(
                    old_targets,
                    new_targets
                )

                changes.append({
                    "change_id":
                        f"{version_name}-UPDATE-REF-"
                        f"{element_id}-{name}",

                    "version": version_name,
                    "operation": "UPDATE_REFERENCE",

                    "element": {
                        "id": element_id,
                        "type": after["type"]
                    },

                    "property": {
                        "name": name,
                        "kind": "reference",
                        "containment": new_reference["containment"],
                        "many": new_reference["many"],
                        "ordered": new_reference["ordered"],
                        "unique": new_reference["unique"]
                    },

                    "old_value": old_targets,
                    "new_value": new_targets,

                    "added_targets": added_targets,
                    "removed_targets": removed_targets
                })

    return changes



# ============================================================
# Main comparison
# ============================================================

def compare_models(
    ecore_file,
    base_file,
    version1_file,
    version2_file
):

    print("Loading models...")

    # --------------------------------------------------------
    # One ResourceSet for all models
    # --------------------------------------------------------

    rset = create_resource_set(ecore_file)

    base_root = load_xmi(
        rset,
        base_file
    )
    
    v1_root = load_xmi(
        rset,
        version1_file
    )

    v2_root = load_xmi(
        rset,
        version2_file
    )

    # --------------------------------------------------------
    # Create snapshots
    # --------------------------------------------------------

    print("Creating model snapshots...")

    base = collect_elements(base_root)
    v1 = collect_elements(v1_root)
    v2 = collect_elements(v2_root)

    print(
        f"Base elements: {len(base)}"
    )

    print(
        f"Version 1 elements: {len(v1)}"
    )

    print(
        f"Version 2 elements: {len(v2)}"
    )

    # --------------------------------------------------------
    # Detect changes
    # --------------------------------------------------------

    print("Detecting changes...")

    changes_v1 = detect_changes(
        base,
        v1,
        "V1"
    )

    changes_v2 = detect_changes(
        base,
        v2,
        "V2"
    )

    return {
        "base": {
            "element_count": len(base)
        },

        "version_1": {
            "element_count": len(v1),
            "changes": changes_v1
        },

        "version_2": {
            "element_count": len(v2),
            "changes": changes_v2
        }
    }


# ============================================================
# CLI
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description=(
            "Detect semantic changes between "
            "three XMI model versions."
        )
    )

    parser.add_argument(
        "--ecore",
        required=True,
        help="Path to Ecore metamodel"
    )

    parser.add_argument(
        "--base",
        required=True,
        help="Path to base XMI model"
    )

    parser.add_argument(
        "--v1",
        required=True,
        help="Path to Version 1 XMI model"
    )

    parser.add_argument(
        "--v2",
        required=True,
        help="Path to Version 2 XMI model"
    )

    parser.add_argument(
        "--output",
        default="changes.json",
        help="Output JSON file"
    )

    args = parser.parse_args()

    result = compare_models(
        args.ecore,
        args.base,
        args.v1,
        args.v2
    )

    with open(
        args.output,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            result,
            file,
            indent=2,
            ensure_ascii=False
        )

    print()
    print("Change detection completed.")
    print(
        f"V1 changes: "
        f"{len(result['version_1']['changes'])}"
    )
    print(
        f"V2 changes: "
        f"{len(result['version_2']['changes'])}"
    )
    print(
        f"Output: {args.output}"
    )


if __name__ == "__main__":
    main()