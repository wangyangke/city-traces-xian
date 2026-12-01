"""Produce the offline Web preview and native data and palette from the shared design."""
import base64
import json
from pathlib import Path
import subprocess

PROJECT = Path(__file__).resolve().parents[1]
DESIGN = PROJECT / "design"
RUNTIME = PROJECT / "app/src/main/assets"
NATIVE_PALETTE = (PROJECT / "app/src/main/java/com/spatialvoyage/xian/ui/voyage/components"
                  / "VoyageColors.kt")


def main():
    spec = (DESIGN / "design-spec.json").read_text(encoding="utf-8")
    decoded = json.loads(spec)
    colors = decoded["theme"]["brandColors"]
    palette = "\n".join(f"    val {name} = Color(0xFF{value[1:]}.toInt())" for name, value in colors.items())
    NATIVE_PALETTE.write_text(f"""// Generated from design/design-spec.json by tools/build_preview.py.
package com.spatialvoyage.xian.ui.voyage.components

import androidx.compose.ui.graphics.Color

internal object VoyageColors {{
{palette}
}}
""", encoding="utf-8")
    scene = next(node for node in decoded["nodes"] if node["id"] == "scene")
    program = scene["props"]
    (RUNTIME / "catalog.json").write_text(json.dumps(program, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    subprocess.run(["npm", "run", "bundle"], cwd=DESIGN, check=True)
    payload = {}
    for asset in decoded["assets"]:
        reference = asset["src"]
        file = RUNTIME / reference
        if file.is_file():
            text = base64.b64encode(file.read_bytes()).decode("ascii")
            payload[reference] = ("data:image/jpeg;base64," if asset["kind"] == "image" else "") + text
    css = (DESIGN / "preview.css").read_text()
    title = decoded["metadata"]["projectName"]
    revision = decoded["metadata"]["revision"]
    scripts = "\n".join(path.read_text() for path in (
        PROJECT.parent / ".agents/skills/pico-spatial-app-designer/assets/spatialui-web/spatialui.bundle.js",
        DESIGN / ".build/board.js", DESIGN / "preview.js"))
    scripts = scripts.replace("</script", "<\\/script")
    output = f"""<!doctype html>
<html lang="zh-CN" data-scope="web_design_validation_only">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>{css}</style>
<main id="app" data-design-spec-revision="{revision}"></main>
<script type="application/json" id="pico-design-spec">{spec}</script>
<script type="application/json" id="pico-design-assets">{json.dumps(payload)}</script>
<script>{scripts}</script>
</html>
"""
    (DESIGN / "preview.html").write_text(output, encoding="utf-8")


if __name__ == "__main__":
    main()
