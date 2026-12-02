import re

MEM = {"": 1, "k": 10 ** 3, "M": 10 ** 6, "G": 10 ** 9, "T": 10 ** 12,
       "Ki": 2 ** 10, "Mi": 2 ** 20, "Gi": 2 ** 30, "Ti": 2 ** 40}


def cpu_milli(q):
    m = re.fullmatch(r"([0-9]+)m", q)
    if m:
        return int(m.group(1))
    m = re.fullmatch(r"([0-9]+)(?:\.([0-9]{1,3}))?", q)
    if m:
        frac = (m.group(2) or "").ljust(3, "0")
        return int(m.group(1)) * 1000 + int(frac)
    return None


def mem_bytes(q):
    m = re.fullmatch(r"([0-9]+)(Ki|Mi|Gi|Ti|k|M|G|T)?", q)
    if not m:
        return None
    return int(m.group(1)) * MEM[m.group(2) or ""]


def image_ok(image):
    if "@" in image:
        return True
    slash, colon = image.rfind("/"), image.rfind(":")
    return colon > slash and image[colon + 1:] != "latest"


def lint_deployment(manifest):
    errors = []
    spec = manifest.get("spec") or {}
    template = spec.get("template") or {}
    labels = (template.get("metadata") or {}).get("labels") or {}
    selector = (spec.get("selector") or {}).get("matchLabels") or {}
    if not selector or any(labels.get(k) != v for k, v in selector.items()):
        errors.append("spec.selector: matchLabels must be non-empty and match the template labels")
    containers = (template.get("spec") or {}).get("containers") or []
    if not containers:
        errors.append("spec.template.spec.containers: at least one container is required")
    for c in containers:
        p = f"containers[{c.get('name', '?')}]"
        if not image_ok(c.get("image", "")):
            errors.append(f"{p}.image: pin a tag other than latest or a digest")
        res = c.get("resources") or {}
        parsed = {}
        for kind in ("requests", "limits"):
            block = res.get(kind) or {}
            for r, parse in (("cpu", cpu_milli), ("memory", mem_bytes)):
                if r not in block:
                    errors.append(f"{p}.resources.{kind}.{r}: missing")
                    continue
                v = parse(str(block[r]))
                if v is None:
                    errors.append(f"{p}.resources.{kind}.{r}: invalid quantity {block[r]}")
                else:
                    parsed[(kind, r)] = v
        for r in ("cpu", "memory"):
            if ("requests", r) in parsed and ("limits", r) in parsed and parsed[("requests", r)] > parsed[("limits", r)]:
                errors.append(f"{p}.resources: {r} request exceeds limit")
        ports = c.get("ports") or []
        names = {pt["name"] for pt in ports if "name" in pt}
        seen = set()
        for pt in ports:
            if pt["containerPort"] in seen:
                errors.append(f"{p}.ports: duplicate containerPort {pt['containerPort']}")
            seen.add(pt["containerPort"])
        for probe in ("livenessProbe", "readinessProbe"):
            pr = c.get(probe)
            if pr is None:
                errors.append(f"{p}.{probe}: missing")
                continue
            for handler in ("httpGet", "tcpSocket"):
                port = (pr.get(handler) or {}).get("port")
                if isinstance(port, str) and port not in names:
                    errors.append(f"{p}.{probe}: unknown port name {port}")
    return sorted(set(errors))
