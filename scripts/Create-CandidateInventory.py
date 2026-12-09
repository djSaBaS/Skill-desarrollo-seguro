"""Generate a CycloneDX file inventory for the exact tracked candidate archive."""
import hashlib
import json
from pathlib import Path
import sys
import uuid
import zipfile


def inventory(source):
    # The release workflow supplies a ZIP generated from the exact selected commit.
    prefix = "sabas-candidate/"
    with zipfile.ZipFile(source) as bundle:
        version = json.loads(bundle.read(prefix + ".codex-plugin/plugin.json"))["version"]
        items = []
        seen = set()
        for item in sorted(bundle.infolist(), key=lambda entry: entry.filename):
            if item.is_dir():
                continue
            if not item.filename.startswith(prefix) or item.filename in seen:
                raise ValueError("Unexpected archive structure")
            seen.add(item.filename)
            sha = hashlib.sha256()
            with bundle.open(item) as data:
                for block in iter(lambda: data.read(262144), b""):
                    sha.update(block)
            items.append({"type": "file", "name": item.filename[len(prefix):],
                          "hashes": [{"alg": "SHA-256", "content": sha.hexdigest()}]})
    # The pinned GitHub action requires serialNumber to recognize CycloneDX.
    # Derive it from the exact artifact so repeat generation produces the same inventory.
    sha = hashlib.sha256()
    with Path(source).open("rb") as raw:
        for block in iter(lambda: raw.read(262144), b""):
            sha.update(block)
    serial = uuid.uuid5(uuid.NAMESPACE_URL, "urn:sha256:" + sha.hexdigest())
    return {"bomFormat": "CycloneDX", "serialNumber": serial.urn, "specVersion": "1.6", "version": 1,
            "metadata": {"component": {"type": "application", "name": "sabas-secure-development",
                                       "version": version}},
            "components": items}


if __name__ == "__main__":
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_file():
        raise SystemExit("Expected the review candidate ZIP")
    print(json.dumps(inventory(sys.argv[1]), sort_keys=True))
