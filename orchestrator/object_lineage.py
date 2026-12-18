"""Read-only, hash-bound object ancestry; separate from page and sampling XML."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict, deque
import hashlib
import json
import math
from pathlib import Path
import re
from urllib.parse import urlencode
import xml.etree.ElementTree as ET

from PIL import Image
import yaml


class LineageError(ValueError):
    pass


def asset_key(root, source):
    """Recorded byte-preserving renames do not change artwork identity."""
    from render.assets import eligible, relocated
    return relocated(root, source).as_posix() if isinstance(source, str) and eligible(source) else source


def subject_path(root: Path, subject: str) -> Path:
    """Select an existing subject graph, never an arbitrary XML path."""
    if not isinstance(subject, str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", subject):
        raise LineageError("Vyber platný název objektu.")
    from .object_library import confined
    path = confined(root, subject) / "lineage.xml"
    if path.is_symlink():
        raise LineageError("Rodokmen nesmí používat symbolický odkaz.")
    if not path.is_file():
        raise FileNotFoundError("Pro tento objekt zatím genealogie není připravená.")
    return path


def web_graph(root: Path, subject: str) -> dict:
    graph = load_lineage(root, subject_path(root, subject))
    if graph["subject"] != subject:
        raise LineageError("Rodokmen nepatří vybranému objektu.")
    for node in graph["nodes"]:
        if node["type"] == "image" and node.get("sourceAvailable"):
            node["thumbnail"] = "/objects/lineage/image?" + urlencode({"subject": subject, "node": node["id"], "revision": node["sha256"]})
    return graph


def web_image(root: Path, subject: str, node: str, revision: str) -> bytes:
    """Read only an exact graph member; avoid recomputing page sizes per thumbnail."""
    from .planning import ResourceConflict
    doc = ET.parse(subject_path(root, subject)).getroot()
    if doc.tag != "objectLineage" or doc.get("version") != "1" or doc.get("subject") != subject:
        raise LineageError("Neplatný rodokmen vybraného objektu.")
    matches = [n for n in doc.findall("nodes/image") if n.get("id") == node]
    if len(matches) != 1:
        raise FileNotFoundError("Obrázkový uzel neexistuje.")
    item = matches[0]
    source = project_path(Path(root), item.get("source", ""))
    if item.get("sha256") != revision or (source.is_file() and digest(source) != revision):
        raise ResourceConflict("lineage_changed", "Obrázek se změnil. Načti genealogii znovu.")
    if not source.is_file():
        raise FileNotFoundError("Původní archivní PNG zde není dostupné.")
    with Image.open(source) as image:
        if image.format != "PNG":
            raise LineageError("Uzel neodkazuje na PNG.")
    from .preview_images import thumbnail
    return thumbnail(root, source, 480, "WEBP", trim=False)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def project_path(root: Path, source: str) -> Path:
    path = (root / source).resolve()
    if not source or Path(source).is_absolute() or not path.is_relative_to(root.resolve()):
        raise LineageError(f"Cesta mimo projekt: {source}")
    from render.assets import resolve
    return resolve(root, path)


def check_element(item: ET.Element, required: set[str], optional: set[str], children: set[str]) -> None:
    if not required.issubset(item.attrib) or set(item.attrib) - required - optional or any(c.tag not in children for c in item):
        raise LineageError(f"Neznámá nebo neúplná struktura: {item.tag}")
    for tag in children - {"page", "record", "image", "prompt", "edge", "reference"}:
        if len(item.findall(tag)) > 1:
            raise LineageError(f"Duplicitní {tag} v {item.tag}")
    if item.get("sha256") is not None and not re.fullmatch(r"[0-9a-f]{64}", item.get("sha256")):
        raise LineageError(f"Neplatný SHA-256: {item.tag}")


def print_placement(root: Path, page: ET.Element, layer: ET.Element, source: str, registry: dict) -> dict:
    """Measure the layer at its authored size, including disabled alternatives.

    The common renderer applies alpha, anchor, rotation and all authored clips.
    Other layers are deliberately absent: this is the size of this placement,
    including the size it would have if the author enabled it later.
    """
    from render import print as renderer, xml
    from render.resolution import axis_stretch, sampling

    size = (int(page.get("width", "1748")), int(page.get("height", "2480")))
    dpi = float(page.get("dpi", "300"))
    if dpi <= 0 or not math.isfinite(dpi) or min(size) <= 0:
        raise LineageError("Neplatné tiskové rozměry stránky.")
    metadata = xml.layer_object(layer).to_metadata()
    result = {"pageDpi": dpi, "pageSizeMm": [value / dpi * 25.4 for value in size],
              "descriptionOnly": layer.get("description") == "true",
              "measurement": "isolated-layer-after-own-clips"}
    if metadata.get("effect"):
        return {**result, "measurement": "unsupported-effect", "sizeMm": None}
    asset = project_path(root, source)
    source_sampling = sampling(root, asset, registry)
    with Image.open(asset) as image:
        stretch = axis_stretch(image.convert("RGBA"), metadata)
    paint = Image.new("RGBA", size)
    renderer._render_png(paint, asset, metadata, layer.get("id", "lineage"))
    bounds = paint.getchannel("A").getbbox()
    extent = [bounds[2] - bounds[0], bounds[3] - bounds[1]] if bounds else [0, 0]
    result.update(
        boundsPagePx=list(bounds) if bounds else None,
        sizeMm=[value / dpi * 25.4 for value in extent],
        pageHeightFraction=extent[1] / size[1],
        sourceCanvasPx=source_sampling["native_px"],
        sourceAlphaBoundsPx=list(source_sampling["alpha_bounds"]) if source_sampling["alpha_bounds"] else None,
        scale=list(renderer._parse_scale(metadata.get("scale", 1))),
        effectivePpi=[dpi * source_sampling["samples_per_pixel"][i] / stretch[i] for i in range(2)],
        samplingVerified=source_sampling["sampling_verified"],
        nativeCanvasPxAt600Ppi=[math.ceil(source_sampling["native_px"][i] * stretch[i] * 600 / dpi) for i in range(2)],
    )
    return result


def load_lineage(root: Path, path: Path) -> dict:
    """Validate ancestry and derive comic use and print sizes from current XML.

    Evidence excerpts and prompt text survive loss of local exports. Evidence file
    changes are reported, not silently substituted for the frozen excerpt. Image
    changes are fatal: an edge must always identify the exact source raster.
    """
    root = Path(root).resolve()
    doc = ET.parse(path).getroot()
    if doc.tag != "objectLineage" or doc.get("version") != "1":
        raise LineageError("Očekáván objectLineage version=1.")
    if set(doc.attrib) != {"version", "subject", "catalog"} or any(
        child.tag not in {"scope", "evidence", "nodes", "edges", "references", "drawingPolicy", "construction"} for child in doc
    ):
        raise LineageError("Neznámá struktura rodokmenu.")
    for tag in ("scope", "evidence", "nodes", "edges", "references"):
        if len(doc.findall(tag)) != 1:
            raise LineageError(f"Rodokmen vyžaduje právě jeden {tag}.")
    if len(doc.findall("drawingPolicy")) > 1:
        raise LineageError("Rodokmen má více kreslířských zásad.")
    if doc.find("drawingPolicy") is not None:
        check_element(doc.find("drawingPolicy"), set(), set(), set())
    check_element(doc.find("scope"), {"chapter", "firstPage", "lastPage"}, set(), {"page", "note"})
    if not doc.find("scope").findall("page"):
        raise LineageError("Chybí rozsah stránek rodokmenu.")
    project_path(root, doc.find("scope").get("chapter"))
    for tag in ("evidence", "nodes", "edges", "references"):
        check_element(doc.find(tag), set(), set(), {"evidence": {"record"}, "nodes": {"image", "prompt"}, "edges": {"edge"}, "references": {"reference"}}[tag])
    catalog = yaml.safe_load(project_path(root, doc.get("catalog", "")).read_text())
    warnings = []
    evidence = {}
    for item in doc.find("evidence"):
        check_element(item, {"id", "source", "sha256", "locator"}, set(), {"excerpt"})
        key = item.get("id")
        if item.tag != "record" or not key or key in evidence or not item.findtext("excerpt"):
            raise LineageError(f"Neplatný nebo duplicitní doklad: {key}")
        source = project_path(root, item.get("source", ""))
        state = "available" if source.is_file() and digest(source) == item.get("sha256") else "excerpt-only"
        if state != "available":
            warnings.append(f"Doklad {key}: původní soubor chybí nebo se změnil; zachován výňatek.")
        evidence[key] = {**item.attrib, "excerpt": item.findtext("excerpt"), "state": state}

    def check_evidence(value: str | None) -> None:
        if not value or any(key not in evidence for key in value.split()):
            raise LineageError(f"Chybějící doklad: {value}")

    nodes = {}
    for item in doc.find("nodes"):
        key = item.get("id")
        if item.tag not in {"image", "prompt"} or not key or key in nodes:
            raise LineageError(f"Neplatný nebo duplicitní uzel: {key}")
        if not item.findtext("label"):
            raise LineageError(f"Chybí název uzlu: {key}")
        check_evidence(item.get("evidence"))
        if item.tag == "image":
            check_element(item, {"id", "source", "sha256", "width", "height", "style", "scope", "evidence"}, {"entry", "removed"}, {"label", "note"})
            if item.get("scope") not in {"chapter", "reference", "archive", "support"}:
                raise LineageError(f"Neplatný rozsah uzlu: {key}")
            if item.get('removed') not in (None, 'true') or (item.get('removed') == 'true' and (
                    item.get('scope') != 'archive' or item.get('entry') or not item.findtext('note', '').strip()
                    or catalog.get('identity_reference') == item.get('source'))):
                raise LineageError(f"Neplatný záznam odstraněného historického obrázku: {key}")
        else:
            check_element(item, {"id", "origin", "sha256", "evidence"}, {"source"}, {"label", "text", "note"})
        node = {**item.attrib, "type": item.tag, "label": item.findtext("label"), "note": item.findtext("note", "")}
        if item.tag == "prompt":
            node["text"] = item.findtext("text", "")
            if item.get("origin") not in {"recorded", "reconstructed"} or not node["text"].strip():
                raise LineageError(f"Neplatný prompt: {key}")
            if hashlib.sha256(node["text"].encode()).hexdigest() != item.get("sha256"):
                raise LineageError(f"Změněný text promptu: {key}")
            if item.get("origin") == "recorded" and not item.get("source"):
                raise LineageError(f"Dochovaný prompt nemá původní cestu: {key}")
            if item.get("source"):
                project_path(root, item.get("source"))
        else:
            source = project_path(root, item.get("source", ""))
            local_archive = item.get("scope") == "archive" and item.get("source", "").startswith("exports/sources/")
            removed = item.get('removed') == 'true'
            node["archivedInput"] = local_archive or removed
            node["sourceAvailable"] = source.is_file()
            from render.assets import local_record
            local = local_record(root, item.get('source'))
            if not source.is_file() and local and local.get('sha256') == item.get('sha256'):
                node['archivedInput'] = True
                warnings.append(f'{key}: místní varianta není v tomto checkoutu dostupná; původ a hash jsou zachované.')
            elif not source.is_file() and removed:
                warnings.append(f"{key}: historický obrázek byl výslovně odstraněn; zachován původní název, hash a původ.")
            elif not source.is_file() and local_archive and not item.get("entry"):
                # A superseded raster may be retained only in a local raw-input
                # archive. Its hash and ancestry survive without making exports
                # a required dependency of the canonical, cleaned library.
                warnings.append(f"{key}: místní záloha původního vstupu chybí; zachován hash a původ.")
            elif not source.is_file() or digest(source) != item.get("sha256"):
                raise LineageError(f"Obrázek chybí nebo má jiný SHA-256: {key}")
            if source.is_file():
                with Image.open(source) as image:
                    if [str(n) for n in image.size] != [item.get("width"), item.get("height")]:
                        raise LineageError(f"Změněné rozměry obrázku: {key}")
            elif any(not re.fullmatch(r"[1-9][0-9]*", item.get(axis, "")) for axis in ("width", "height")):
                raise LineageError(f"Neplatné archivní rozměry obrázku: {key}")
            entry = catalog.get("styles", {}).get(item.get("style"), {}).get(item.get("entry"))
            if entry is None:
                entry = catalog.get("archived_styles", {}).get(item.get("style"), {}).get(item.get("entry"))
            node.update(status="unknown", review="unknown", face="unknown", approved=False)
            if item.get("entry"):
                if not entry or asset_key(root, entry.get("image")) != asset_key(root, item.get("source")) or entry.get("sha256") != item.get("sha256"):
                    raise LineageError(f"Katalog neodpovídá konkrétnímu obrázku: {key}")
                review = entry.get("provenance", {}).get("visual_review", {}).get("status", "unknown")
                node.update(status=entry.get("status", "unknown"), review=review, face=entry.get("face") or "unknown")
                node["approved"] = node["status"] == "approved" and review not in {"rejected", "changes-requested", "withdrawn-local-qc"}
            elif removed:
                node.update(status='retired', review='removed', approved=False)
            elif item.get("scope") != "support" and not local_archive:
                warnings.append(f"{key}: obrázek není registrován v katalogu.")
        nodes[key] = node

    edges = []
    edge_ids = set()
    outgoing = defaultdict(list)
    indegree = dict.fromkeys(nodes, 0)
    for item in doc.find("edges"):
        check_element(item, {"id", "from", "to", "role", "certainty", "evidence"}, set(), {"note"})
        edge = dict(item.attrib)
        key, parent, child = edge.get("id"), edge.get("from"), edge.get("to")
        if item.tag != "edge" or not key or key in edge_ids or parent not in nodes or child not in nodes or parent == child:
            raise LineageError(f"Neplatná hrana: {key}")
        edge_ids.add(key)
        if edge.get("certainty") not in {"documented", "inferred", "proposed"}:
            raise LineageError(f"Neplatná jistota hrany: {key}")
        if edge.get("role") not in {"source", "identity", "face", "style", "context", "prompt", "geometry", "parent"}:
            raise LineageError(f"Neplatná role hrany: {key}")
        check_evidence(edge.get("evidence"))
        if nodes[child]["type"] != "image" or (edge["role"] == "prompt") != (nodes[parent]["type"] == "prompt"):
            raise LineageError(f"Neslučitelný typ hrany: {key}")
        if nodes[parent].get("origin") == "reconstructed" and edge["certainty"] != "proposed":
            raise LineageError(f"Rekonstruovaný prompt není historický doklad: {key}")
        edge["note"] = item.findtext("note", "")
        if edge["certainty"] != "documented" and not edge["note"].strip():
            raise LineageError(f"Odhad nemá vysvětlení: {key}")
        edges.append(edge)
        outgoing[parent].append(child)
        indegree[child] += 1
    pending = deque(key for key, degree in indegree.items() if not degree)
    ordered = []
    while pending:
        key = pending.popleft()
        ordered.append(key)
        for child in outgoing[key]:
            indegree[child] -= 1
            if not indegree[child]:
                pending.append(child)
    if len(ordered) != len(nodes):
        raise LineageError("Rodokmen obsahuje cyklus.")
    references = []
    for item in doc.find("references"):
        check_element(item, {"node", "role", "evidence"}, set(), set())
        check_evidence(item.get("evidence"))
        if item.tag != "reference" or item.get("node") not in nodes or nodes[item.get("node")]["type"] != "image":
            raise LineageError("Neplatná reference rodokmenu.")
        references.append({**item.attrib, "note": item.text or ""})
    expected = {"body-master": catalog.get("identity_reference"), "face-master": catalog.get("face_identity", {}).get("image")}
    for role, source in expected.items():
        selected = [r for r in references if r["role"] == role]
        if source and (len(selected) != 1 or asset_key(root, nodes[selected[0]["node"]]["source"]) != asset_key(root, source)):
            raise LineageError(f"Určená reference neodpovídá aktuálnímu katalogu: {role}")
    uses = defaultdict(list)
    scope_paths = set()
    for page in doc.find("scope").findall("page"):
        check_element(page, {"source"}, set(), set())
        scope_paths.add(project_path(root, page.get("source", "")))
    known_sources = {asset_key(root, n.get("source")) for n in nodes.values() if n["type"] == "image"}
    # Usage is about the whole comic, independent of this lineage's chapter scope.
    # Only direct render/layer instances count; scene reference inputs do not.
    from render.resolution import read_registry
    registry = read_registry(root)
    page_paths = scope_paths | {p.resolve() for p in (root / "02_pages").glob("page[0-9]*.xml")}
    for path in sorted(page_paths):
        page = ET.parse(path).getroot()
        for layer in page.findall("render/layer"):
            source = layer.get("image")
            source_key = asset_key(root, source)
            if path in scope_paths and source and source.startswith(f"04_objects/{doc.get('subject')}/") and source_key not in known_sources:
                # Deleted raster history may survive as disabled cards. Never restore
                # those files or treat them as available generation references.
                if layer.get("disabled") == "true" and not project_path(root, source).is_file():
                    warnings.append(f"{path.stem}/{layer.get('id')}: vypnutá historická karta bez PNG ({source}).")
                    continue
                raise LineageError(f"V rodokmenu chybí obrázek použitý v kapitole: {source}")
            if source_key not in known_sources:
                continue
            uses[source_key].append({"page": path.stem, "sourceXml": path.relative_to(root.resolve()).as_posix(),
                                 "window": layer.get("window"), "key": layer.get("key"),
                                 "active": layer.get("disabled") != "true",
                                 "layersActive": layer.get("layersDisabled", layer.get("disabled")) != "true",
                                 "print": print_placement(root, page, layer, source, registry)})
    for node in nodes.values():
        node["uses"] = uses.get(asset_key(root, node.get("source")), []) if node["type"] == "image" else []
        if node["type"] == "image":
            node["usageState"] = "used" if node["uses"] else "unused"
    from .object_construction import read as read_construction, zoom_policy
    section = doc.findall('construction')
    if len(section) > 1:
        raise LineageError('Rodokmen má více doporučených konstrukcí.')
    construction = read_construction(section[0], nodes, doc.get('subject')) if section else None
    result = {"subject": doc.get("subject"), "nodes": list(nodes.values()), "edges": edges,
            "references": references, "evidence": evidence, "warnings": warnings, "order": ordered,
            "drawingPolicy": doc.findtext("drawingPolicy", "")}
    if construction:
        result['construction'] = construction
        result['zoomPolicy'] = zoom_policy(root)
    return result


def export_html(root: Path, graph: dict, output: Path) -> None:
    """Export a local, offline review; artwork and canonical page XML are untouched."""
    output.parent.mkdir(parents=True, exist_ok=True)
    thumbs = output.parent / "thumbnails"
    thumbs.mkdir(exist_ok=True)
    for node in graph["nodes"]:
        if node["type"] != "image":
            continue
        if not node.get("sourceAvailable", True):
            continue
        filename = f"{node['sha256']}.jpg"
        with Image.open(project_path(root, node["source"])) as image:
            image = image.convert("RGBA")
            image.thumbnail((360, 300))
            paper = Image.new("RGBA", image.size, "white")
            paper.alpha_composite(image)
            paper.convert("RGB").save(thumbs / filename, quality=90)
        node["thumbnail"] = f"thumbnails/{filename}"
    template = Path(__file__).with_name("object_lineage.html").read_text()
    shared = Path(__file__).resolve().parents[1] / "server"
    template = template.replace("__LINEAGE_BODY__", (shared / "object_genealogy.html").read_text())
    template = template.replace("__LINEAGE_STYLE__", (shared / "static/genealogy.css").read_text())
    template = template.replace("__LINEAGE_SCRIPT__", (shared / "static/genealogy-construction.js").read_text() + '\n' + (shared / "static/genealogy.js").read_text())
    data = json.dumps(graph, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    output.write_text(template.replace("__LINEAGE_DATA__", data))


def main() -> None:
    parser = argparse.ArgumentParser(description="Ověření XML rodokmenu objektů a místní prohlížeč.")
    parser.add_argument("lineage", type=Path)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--html", type=Path)
    args = parser.parse_args()
    try:
        graph = load_lineage(args.root, args.lineage)
    except (LineageError, ET.ParseError) as exc:
        parser.exit(1, f"Rodokmen: {exc}\n")
    counts = Counter(n["type"] for n in graph["nodes"])
    print(f"{graph['subject']}: {counts['image']} obrázků, {counts['prompt']} promptů, {len(graph['edges'])} vazeb; XML, SHA-256 a acykličnost ověřeny.")
    objects = [n for n in graph["nodes"] if n["type"] == "image" and n["scope"] != "support" and not n.get("archivedInput")]
    used = sum(n["usageState"] == "used" for n in objects)
    print(f"Použití v komiksu: {used} vložených do XML (včetně vypnutých), {len(objects) - used} zatím nevložených.")
    for warning in graph["warnings"]:
        print(f"Upozornění: {warning}")
    if args.html:
        export_html(args.root, graph, args.html)
        print(f"Náhled: {args.html}")


if __name__ == "__main__":
    main()
