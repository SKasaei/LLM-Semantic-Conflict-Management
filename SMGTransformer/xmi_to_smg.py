"""
PyEcore XMI -> Semantic Model Graph (SMG) -> LLM-oriented text

Usage:
    python xmi_to_smg.py path/to/metamodel.ecore path/to/model.xmi \
        --output model_for_llm.txt

Requirements:
    pip install pyecore

The converter keeps the canonical SMG as a Python dictionary and serializes
that graph into a readable, deterministic text representation for an LLM.
It does not modify the source XMI.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from pyecore.ecore import EAttribute, EClass, EDataType, EEnum, EReference
from pyecore.resources import ResourceSet


def qualified_name(eobject: Any) -> str:
    """Return a package-qualified name where possible."""
    names = []
    current = eobject
    while current is not None:
        name = getattr(current, "name", None)
        if name:
            names.append(str(name))
        current = getattr(current, "eContainer", lambda: None)()
    return "::".join(reversed(names))


def upper_bound(value: int) -> str | int:
    return "*" if value == -1 else value


def safe_value(value: Any) -> Any:
    """Convert PyEcore attribute values into JSON-compatible values."""
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    # PyEcore enum values commonly expose their EEnumLiteral as `instance`.
    instance = getattr(value, "instance", None)
    if instance is not None:
        literal_name = getattr(instance, "name", None)
        if literal_name is not None:
            return literal_name
    name = getattr(value, "name", None)
    if name is not None:
        return str(name)
    return str(value)


def iter_packages(package: Any) -> Iterable[Any]:
    yield package
    for subpackage in getattr(package, "eSubpackages", []):
        yield from iter_packages(subpackage)


def get_resource_roots(resource: Any) -> List[Any]:
    return list(resource.contents)


class SMGBuilder:
    def __init__(self, metamodel_resource: Any, model_resource: Any):
        self.metamodel_resource = metamodel_resource
        self.model_resource = model_resource
        self.package_roots = get_resource_roots(metamodel_resource)
        self._id_by_object: Dict[int, str] = {}
        self._object_by_id: Dict[str, Any] = {}
        self._nodes: List[Dict[str, Any]] = []
        self._edges: List[Dict[str, Any]] = []
        self._extracted_object_ids: set[int] = set()

    def build(self) -> Dict[str, Any]:
        metamodel = self._extract_metamodel()
        roots = get_resource_roots(self.model_resource)

        # First index all objects reachable through containment. This ensures
        # references can be emitted even when their target is visited later.
        for root in roots:
            self._index_containment(root)

        for root in roots:
            self._extract_object(root)

        model_name = self._model_name
        root_ids = [self._object_id(root) for root in roots]

        model = {
            "id": root_ids[0] if len(root_ids) == 1 else model_name,
            "name": model_name,
            "root_elements": root_ids,
        }

        return {
            "smg_version": "1.0",
            "model": model,
            "metamodel": metamodel,
            "nodes": self._nodes,
            "edges": self._edges,
            "metadata": {
                "source_format": "XMI",
                "source_framework": "Ecore",
                "identifier": "XMI ID when available; otherwise containment URI fragment",
                "source_uri": self._source_uri,
            },
        }

    def _extract_metamodel(self) -> Dict[str, Any]:
        classes: Dict[str, Any] = {}
        enums: Dict[str, Any] = {}
        datatypes: Dict[str, Any] = {}
        ns_uris = []

        for package in self.package_roots:
            for nested in iter_packages(package):
                ns_uri = getattr(nested, "nsURI", None)
                if ns_uri and ns_uri not in ns_uris:
                    ns_uris.append(ns_uri)

                for classifier in getattr(nested, "eClassifiers", []):
                    qname = qualified_name(classifier)

                    if isinstance(classifier, EClass):
                        attributes = {}
                        references = {}

                        # eAllStructuralFeatures includes inherited features.
                        for feature in classifier.eAllStructuralFeatures():
                            feature_info = {
                                "type": qualified_name(feature.eType)
                                if getattr(feature, "eType", None) is not None
                                else None,
                                "lower": feature.lowerBound,
                                "upper": upper_bound(feature.upperBound),
                                "ordered": bool(feature.ordered),
                                "unique": bool(feature.unique),
                            }

                            if isinstance(feature, EAttribute):
                                feature_info["id"] = bool(
                                    getattr(feature, "iD", False)
                                )
                                if getattr(feature, "defaultValueLiteral", None) is not None:
                                    feature_info["default"] = feature.defaultValueLiteral
                                attributes[feature.name] = feature_info

                            elif isinstance(feature, EReference):
                                feature_info.update({
                                    "containment": bool(feature.containment),
                                    "resolve_proxies": bool(feature.resolveProxies),
                                    "opposite": (
                                        qualified_name(feature.eOpposite)
                                        if feature.eOpposite is not None
                                        else None
                                    ),
                                })
                                references[feature.name] = feature_info

                        classes[qname] = {
                            "name": classifier.name,
                            "super_types": [
                                qualified_name(parent)
                                for parent in classifier.eSuperTypes
                            ],
                            "abstract": bool(classifier.abstract),
                            "interface": bool(classifier.interface),
                            "attributes": attributes,
                            "references": references,
                        }

                    elif isinstance(classifier, EEnum):
                        enums[qname] = {
                            "name": classifier.name,
                            "values": [
                                {
                                    "name": literal.name,
                                    "literal": literal.literal,
                                    "value": literal.value,
                                }
                                for literal in classifier.eLiterals
                            ],
                        }

                    elif isinstance(classifier, EDataType):
                        datatypes[qname] = {
                            "name": classifier.name,
                            "instance_class_name": getattr(
                                classifier, "instanceClassName", None
                            ),
                            "serializable": bool(
                                getattr(classifier, "serializable", True)
                            ),
                        }

        return {
            "nsURI": ns_uris,
            "classes": classes,
            "enums": enums,
            "datatypes": datatypes,
        }

    def _index_containment(self, obj: Any) -> None:
        key = id(obj)
        if key in self._id_by_object:
            return

        identifier = self._make_identifier(obj)
        # Guard against duplicate IDs in malformed or ID-less input.
        if identifier in self._object_by_id and self._object_by_id[identifier] is not obj:
            suffix = 2
            candidate = f"{identifier}__{suffix}"
            while candidate in self._object_by_id:
                suffix += 1
                candidate = f"{identifier}__{suffix}"
            identifier = candidate

        self._id_by_object[key] = identifier
        self._object_by_id[identifier] = obj

        for reference in obj.eClass.eAllReferences():
            if not reference.containment:
                continue
            value = getattr(obj, reference.name)
            if value is None:
                continue
            targets = list(value) if reference.many else [value]
            for target in targets:
                if target is not None:
                    self._index_containment(target)

    def _make_identifier(self, obj: Any) -> str:
        # XMIResource.uuid_dict maps serialized XMI IDs to EObjects in PyEcore.
        resource = getattr(obj, "eResource", None)
        uuid_dict = getattr(resource, "uuid_dict", {}) if resource else {}
        for xmi_id, candidate in uuid_dict.items():
            if candidate is obj:
                return str(xmi_id)

        # Fallback: use a containment path. This is stable for an unchanged
        # containment structure, but is not a substitute for persistent UUIDs.
        segments = []
        current = obj
        while current is not None:
            container = current.eContainer()
            if container is None:
                roots = list(getattr(current.eResource, "contents", [])) if current.eResource else []
                try:
                    index = roots.index(current)
                except ValueError:
                    index = 0
                segments.append(f"{current.eClass.name}[{index}]")
                break

            feature = current.eContainmentFeature()
            siblings = getattr(container, feature.name)
            siblings = list(siblings) if feature.many else [siblings]
            try:
                index = siblings.index(current)
            except ValueError:
                index = 0
            segments.append(f"{feature.name}[{index}]")
            current = container

        return "path:/" + "/".join(reversed(segments))

    def _object_id(self, obj: Any) -> str:
        return self._id_by_object.get(id(obj)) or self._make_identifier(obj)

    def _extract_object(self, obj: Any) -> None:

        # Prevent duplicate extraction
        object_key = id(obj)

        if object_key in self._extracted_object_ids:
            return

        self._extracted_object_ids.add(object_key)

        node_id = self._object_id(obj)
        attributes: Dict[str, Any] = {}

        # Extract attributes
        for attribute in obj.eClass.eAllAttributes():

            try:
                is_set = obj.eIsSet(attribute)
            except Exception:
                is_set = True

            if not is_set:
                continue

            value = getattr(obj, attribute.name)

            if value is None:
                continue

            if attribute.many:
                attributes[attribute.name] = [
                    safe_value(v) for v in value
                ]
            else:
                attributes[attribute.name] = safe_value(value)

        # Create node
        self._nodes.append({
            "id": node_id,
            "type": qualified_name(obj.eClass),
            "attributes": attributes,
        })

        # Extract relationships
        for reference in obj.eClass.eAllReferences():

            value = getattr(obj, reference.name)

            if value is None:
                continue

            targets = list(value) if reference.many else [value]

            for position, target in enumerate(targets):

                if target is None:
                    continue

                target_id = self._object_id(target)

                edge = {
                    "source": node_id,
                    "target": target_id,
                    "reference": reference.name,
                    "containment": bool(reference.containment),
                }

                if reference.many and reference.ordered:
                    edge["position"] = position

                self._edges.append(edge)

        # Recursively extract all contained elements
        for reference in obj.eClass.eAllReferences():

            if not reference.containment:
                continue

            value = getattr(obj, reference.name)

            if value is None:
                continue

            children = list(value) if reference.many else [value]

            for child in children:

                if child is not None:
                    self._extract_object(child)

        # Nodes are indexed from containment roots. Non-containment targets
        # in the same resource are already represented; external targets are
        # intentionally not recursively imported into this model graph.


def serialize_for_llm(smg: Dict[str, Any]) -> str:
    """Serialize canonical SMG as explicit, readable model context."""
    lines: List[str] = []

    def add(text: str = "") -> None:
        lines.append(text)

    model = smg["model"]
    mm = smg["metamodel"]

    add("SEMANTIC MODEL GRAPH")
    add(f"SMG version: {smg['smg_version']}")
    add(f"Model: {model.get('name', model['id'])}")
    add(f"Root elements: {', '.join(model['root_elements'])}")
    add()

    add("=" * 72)
    add("1. METAMODEL")
    add("=" * 72)
    add(f"Namespace URI(s): {', '.join(mm.get('nsURI', [])) or 'not specified'}")

    for class_name, info in mm["classes"].items():
        add()
        add(f"EClass: {class_name}")
        add(f"  Abstract: {info['abstract']}; Interface: {info['interface']}")
        add(f"  Super types: {', '.join(info['super_types']) or 'none'}")

        add("  EAttributes:")
        if not info["attributes"]:
            add("    (none)")
        for name, feature in info["attributes"].items():
            add(
                f"    - {name}: {feature['type']} "
                f"[{feature['lower']}..{feature['upper']}]"
                f"{' (ID)' if feature.get('id') else ''}"
            )

        add("  EReferences:")
        if not info["references"]:
            add("    (none)")
        for name, feature in info["references"].items():
            opposite = (
                f"; opposite={feature['opposite']}"
                if feature.get("opposite") else ""
            )
            add(
                f"    - {name}: {feature['type']} "
                f"[{feature['lower']}..{feature['upper']}]; "
                f"containment={str(feature['containment']).lower()}; "
                f"ordered={str(feature['ordered']).lower()}; "
                f"unique={str(feature['unique']).lower()}{opposite}"
            )

    if mm["enums"]:
        add()
        add("EEnums:")
        for enum_name, info in mm["enums"].items():
            values = ", ".join(v["name"] for v in info["values"])
            add(f"  - {enum_name}: {{{values}}}")

    if mm["datatypes"]:
        add()
        add("EDataTypes:")
        for datatype_name, info in mm["datatypes"].items():
            add(
                f"  - {datatype_name}: "
                f"instanceClass={info.get('instance_class_name')}"
            )

    add()
    add("=" * 72)
    add("2. MODEL ELEMENTS")
    add("=" * 72)

    for node in smg["nodes"]:
        add()
        add(f"Element {node['id']}")
        add(f"  EClass: {node['type']}")
        add("  Attributes:")
        if node["attributes"]:
            for name, value in node["attributes"].items():
                add(f"    - {name} = {json.dumps(value, ensure_ascii=False)}")
        else:
            add("    (none)")

    add()
    add("=" * 72)
    add("3. MODEL RELATIONSHIPS")
    add("=" * 72)

    if not smg["edges"]:
        add("(no relationships)")
    for edge in smg["edges"]:
        position = (
            f"; position={edge['position']}"
            if "position" in edge else ""
        )
        add(
            f"{edge['source']} --{edge['reference']}--> {edge['target']} "
            f"[containment={str(edge['containment']).lower()}{position}]"
        )

    add()
    add("=" * 72)
    add("4. MODELING CONSTRAINTS AND INTERPRETATION")
    add("=" * 72)
    add("- Element types and feature definitions are defined by the metamodel.")
    add("- An EReference edge is a typed relationship, not an XML nesting marker.")
    add("- containment=true means the target is structurally owned by the source.")
    add("- containment=false means the edge is a non-containment reference.")
    add("- Ordered multi-valued references preserve their position on each edge.")
    add("- Element IDs are used for traceability to the source model.")
    add("- Do not invent elements, attributes, or references absent from this input.")

    return "\n".join(lines)


def load_and_convert(ecore_path: str, xmi_path: str) -> Tuple[Dict[str, Any], str]:
    rset = ResourceSet()

    # Load the Ecore package first and register its namespace(s), so the XMI
    # resource can resolve its classifiers from the supplied metamodel.
    ecore_resource = rset.get_resource(str(Path(ecore_path).resolve()))
    for root_package in ecore_resource.contents:
        for package in iter_packages(root_package):
            ns_uri = getattr(package, "nsURI", None)
            if ns_uri:
                rset.metamodel_registry[ns_uri] = package

    xmi_resource = rset.get_resource(str(Path(xmi_path).resolve()))

    builder = SMGBuilder(ecore_resource, xmi_resource)

    builder._model_name = Path(xmi_path).stem
    builder._source_uri = Path(xmi_path).resolve().as_uri()

    smg = builder.build()
    llm_text = serialize_for_llm(smg)
    return smg, llm_text


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert an Ecore metamodel and XMI model into an LLM-readable SMG."
    )
    parser.add_argument("ecore", help="Path to the .ecore metamodel")
    parser.add_argument("xmi", help="Path to the .xmi model")
    parser.add_argument(
        "--output",
        "-o",
        default="model_for_llm.txt",
        help="Output text file (default: model_for_llm.txt)",
    )
    parser.add_argument(
        "--json",
        dest="json_output",
        default=None,
        help="Optional path for canonical SMG JSON",
    )
    args = parser.parse_args()

    smg, llm_text = load_and_convert(args.ecore, args.xmi)

    Path(args.output).write_text(llm_text, encoding="utf-8")
    if args.json_output:
        Path(args.json_output).write_text(
            json.dumps(smg, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    print(f"SMG nodes: {len(smg['nodes'])}")
    print(f"SMG edges: {len(smg['edges'])}")
    print(f"LLM serialization written to: {args.output}")
    if args.json_output:
        print(f"Canonical SMG JSON written to: {args.json_output}")


if __name__ == "__main__":
    main()
