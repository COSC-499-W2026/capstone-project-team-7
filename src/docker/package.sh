#!/usr/bin/env bash
# Build the Docker images and make the submission folder and ZIP in dist/.
# Run from the repository root with Docker Desktop running: bash src/docker/package.sh
set -euo pipefail

NAME=lost-in-translation
OUT="dist/$NAME"
IMAGES="lost-in-translation-backend:1.0 lost-in-translation-frontend:1.0 postgres:17"
COMPOSE=(docker compose -f compose.yaml -f src/docker/compose.dist.yaml)

docker info > /dev/null 2>&1 || { echo "Start Docker Desktop first."; exit 1; }
[ -f .env ] || cp .env.example .env

echo "1/4 Building the images (the first build takes several minutes)..."
"${COMPOSE[@]}" build
docker pull postgres:17

echo "2/4 Starting the app once so the Advanced and Expert clue clips are made (needs internet)..."
"${COMPOSE[@]}" up -d
for _ in $(seq 60); do
  curl -sf http://localhost:5173/api/hello > /dev/null && break
  sleep 5
done
curl -sf http://localhost:5173/api/hello > /dev/null || { echo "The app did not start. Check: docker compose logs backend"; exit 1; }
"${COMPOSE[@]}" down
count_clips() { (ls "$1"/*.mp3 2> /dev/null || true) | wc -l | tr -d ' '; }
basic=$(count_clips src/backend/audio/fr)
for level in advanced expert; do
  count=$(count_clips "src/backend/audio/fr/$level")
  [ "$count" -eq "$basic" ] || { echo "Only $count of $basic $level clips were made. Check your internet and run this again."; exit 1; }
done

echo "3/4 Copying the source code into $OUT..."
rm -rf "$OUT" && mkdir -p "$OUT"
git ls-files -z | tar --null -T - -cf - | tar -xf - -C "$OUT"
cp -R src/backend/audio/fr "$OUT/src/backend/audio/"  # The made clips are git-ignored, so copy them separately.
cp src/docker/compose.dist.yaml "$OUT/compose.override.yaml"
cp src/docker/demo_seed.py "$OUT/demo_seed.py"
cp .env.example "$OUT/.env"
mv "$OUT/README.md" "$OUT/README-developers.md"
cp src/docker/README.md "$OUT/README.md"

echo "4/4 Saving the images to project-images.tar (about 700 MB)."
docker save -o "$OUT/project-images.tar" $IMAGES
arch=$(docker image inspect -f '{{.Architecture}}' lost-in-translation-backend:1.0)

if command -v zip > /dev/null; then
  (cd dist && rm -f "$NAME.zip" && zip -qr "$NAME.zip" "$NAME")
  echo "Done: dist/$NAME.zip"
else
  echo "Done: dist/$NAME. zip is not installed, so right-click the folder and compress it yourself."
fi
echo "The images are for $arch computers (amd64 = Windows and Intel Macs, arm64 = Apple Silicon Macs)."
