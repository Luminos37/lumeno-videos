#!/bin/sh
# Baut lib/city3d.js (three.js + Agentenstadt-3D, minifiziert). Braucht esbuild und eine three.js-Kopie (THREE_DIR).
THREE_DIR=${THREE_DIR:-/tmp/three}
cd "$(dirname "$0")/../.." && esbuild tools/city3d/city3d.src.js --bundle --minify --format=esm --target=es2020 \
  --alias:three=$THREE_DIR/build/three.module.js --alias:three/addons/controls/OrbitControls.js=$THREE_DIR/examples/jsm/controls/OrbitControls.js \
  --outfile=lib/city3d.js --legal-comments=eof
