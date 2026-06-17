#!/usr/bin/env bash
# download_models.sh
# Run this from the module root to fetch face-api.js model weights.

set -e

MODELS_DIR="face_recognition_login/static/src/models"
BASE_URL="https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights"

mkdir -p "$MODELS_DIR"
cd "$MODELS_DIR"

echo "📥 Downloading face-api.js model weights..."

FILES=(
  "tiny_face_detector_model-shard1"
  "tiny_face_detector_model-weights_manifest.json"
  "face_landmark_68_tiny_model-shard1"
  "face_landmark_68_tiny_model-weights_manifest.json"
  "face_recognition_model-shard1"
  "face_recognition_model-shard2"
  "face_recognition_model-weights_manifest.json"
)

for f in "${FILES[@]}"; do
  echo "  → $f"
  curl -fsSL -O "$BASE_URL/$f"
done

echo "✅ All model files downloaded to $MODELS_DIR"
