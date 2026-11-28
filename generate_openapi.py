import json
from pathlib import Path
from tempfile import TemporaryDirectory

from main import create_app


with TemporaryDirectory() as directory:
    app = create_app(Path(directory) / "temp.db")

    schema = app.openapi()

    Path("docs").mkdir(exist_ok=True)

    Path("docs/openapi.json").write_text(
        json.dumps(schema, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

print("OpenAPI documentation generated")
