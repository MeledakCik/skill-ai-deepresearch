"""Export versioned skill and platform archives for the documentation site."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import sync

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    _, version = sync.frontmatter(sync.SRC.read_text(encoding="utf8"))
    dest = args.output.resolve() / version
    dest.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        for name in sync.SKILLS:
            sync.write_zip(Path(tmp) / (name + ".zip"), ["skills/" + name, *sync.HELPERS],
                           ["skills/" + name + "/SKILL.md", *sync.HELPERS], name)
        for target in sync.PLATFORM_ARCHIVES:
            sync.make_platform_zip(target, Path(tmp))
            (Path(tmp) / (sync.ROOT.name + "-" + target + ".zip")).rename(Path(tmp) / ("platform-" + target + ".zip"))
        manifest = {}
        for archive in sorted(Path(tmp).glob("*.zip")):
            with ZipFile(archive, "a") as bundle:
                if "LICENSE" not in bundle.namelist():
                    bundle.write(sync.ROOT / "LICENSE", "LICENSE")
            data = archive.read_bytes()
            (dest / archive.name).write_bytes(data)
            manifest[archive.name] = hashlib.sha256(data).hexdigest()
    (dest / "sha256.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf8")

if __name__ == "__main__":
    main()
