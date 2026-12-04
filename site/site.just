# Docs and microsite (WS4)

site_out := "_site"
lychee   := "lycheeverse/lychee:0.24.2"
docs_md  := "README.md docs/*.md"

# Regenerate docs/pinout.md and docs/matrix.md from layout/build/layout.json
docs-gen:
    uv run python site/gen_docs.py

# Docs acceptance: generated docs up to date, then every local link and anchor resolves
docs-check:
    uv run python site/gen_docs.py --check
    just docs-links --offline

# Link check with lychee in Docker (pass --offline to skip external URLs)
docs-links *args:
    docker run --rm -u $(id -u):$(id -g) -v "$PWD":/w -w /w {{lychee}} \
        --no-progress --include-fragments --root-dir /w {{args}} {{docs_md}}

# Build the GitHub Pages microsite into _site/ (adds the case STLs and renders, and the copper layer
# drawings of `just pcb-layers left`, when they exist)
site:
    uv run --group site python site/build_site.py {{site_out}} {{quote(version)}}

# Build the site and serve it on http://localhost:8000
site-serve: site
    cd {{site_out}} && python3 -m http.server 8000

# Headless Chromium, GPU if there is one; name shots or assets to redo only those, then commit the result.
# Re-render the product page's studio pictures into site/web/renders/ and assets/ from the built model
site-renders *names: site
    uv run --group renders playwright install chromium
    uv run --group renders python site/studio/render.py {{site_out}} {{names}}

# Needs the grok CLI, logged in, and is paid per image. Name prompts to make them again; then `just site-renders`.
# Make the missing Grok Imagine backdrops and textures of site/studio/grok/
site-imagine *names:
    uv run python site/studio/imagine.py {{names}}
