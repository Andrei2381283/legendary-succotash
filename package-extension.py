import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parent
EXTENSION = ROOT / "extension"
CONFIG_NAME = "server-config.js"
MANIFEST_NAME = "manifest.json"


def main():
    config = (EXTENSION / CONFIG_NAME).read_bytes()
    chromium = json.loads((EXTENSION / MANIFEST_NAME).read_text(encoding="utf-8"))
    firefox = {**chromium, "background": {"scripts": [CONFIG_NAME, "server-background.js"]}}
    files = sorted(
        path for path in EXTENSION.iterdir()
        if path.is_file() and path.name not in {CONFIG_NAME, MANIFEST_NAME}
    )
    for filename, manifest in (
        ("ostart-text-reactions.zip", chromium),
        ("ostart-text-reactions-firefox.zip", firefox),
    ):
        with ZipFile(ROOT / filename, "w", compression=ZIP_DEFLATED) as archive:
            for path in files:
                archive.write(path, path.name)
            archive.writestr(CONFIG_NAME, config)
            archive.writestr(MANIFEST_NAME, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        print(filename)


if __name__ == "__main__":
    main()
