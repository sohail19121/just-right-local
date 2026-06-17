# Face Recognition Login — Odoo 19 Custom Module

## Overview
This module adds face recognition as a login method for Odoo 19.
Users register their face once from their profile, then can log in by clicking
**"Login with Face Recognition"** on the login page and looking at their webcam.

---

## How It Works

```
Login Page                    Backend
──────────                    ───────
User clicks                   face_login/verify  ←── JS sends 128-float
"Face Login"                  (controller)            descriptor
     │                              │
Webcam opens                  Compare vs stored
     │                        descriptors (Euclidean
face-api.js                   distance < 0.45)
detects face                        │
     │                        Match found?
128-float descriptor                │
     │                    Yes ──────┘ No → return error
     └──── POST ──────────▶ Inject session
                            Redirect to /odoo
```

---

## Installation

### 1. Copy the module
```bash
cp -r face_recognition_login /path/to/odoo/addons/
```

### 2. Download face-api.js model files
face-api.js requires model weights. Download them and place in:
```
face_recognition_login/static/src/models/
```

Required files (download from https://github.com/justadudewhohacks/face-api.js/tree/master/weights):
- `tiny_face_detector_model-shard1`
- `tiny_face_detector_model-weights_manifest.json`
- `face_landmark_68_tiny_model-shard1`
- `face_landmark_68_tiny_model-weights_manifest.json`
- `face_recognition_model-shard1`
- `face_recognition_model-shard2`
- `face_recognition_model-weights_manifest.json`

**Quick download script:**
```bash
cd face_recognition_login/static/src/models
BASE="https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights"

for f in \
  tiny_face_detector_model-shard1 \
  tiny_face_detector_model-weights_manifest.json \
  face_landmark_68_tiny_model-shard1 \
  face_landmark_68_tiny_model-weights_manifest.json \
  face_recognition_model-shard1 \
  face_recognition_model-shard2 \
  face_recognition_model-weights_manifest.json; do
    curl -O "$BASE/$f"
done
```

### 3. Install module
```bash
# Restart Odoo with update flag
python odoo-bin -u face_recognition_login -d your_database
```

---

## Registering a Face (User)

1. Log in with password normally
2. Go to **Settings → Users & Companies → Users** → open your user
3. Click the **Face Recognition** tab
4. Click **Register / Update Face**
5. Allow camera access in the browser prompt
6. Position your face in the frame and click **Capture & Save**

---

## Logging In with Face

1. Go to `/web/login`
2. Click **"Login with Face Recognition"**
3. Allow camera access
4. Look at the camera — auto-scan runs every 1.2 seconds
5. On match, you are redirected to Odoo automatically

---

## Configuration

### Adjust match sensitivity
Edit `controllers/main.py`:
```python
FACE_MATCH_THRESHOLD = 0.45  # Lower = stricter (0.35–0.50 recommended)
```

### Disable auto-scan (manual only)
In `static/src/js/face_login.js`, comment out:
```js
scanTimer = setInterval(doScan, SCAN_INTERVAL_MS);
```

---

## Security Notes

- Face descriptors are stored as JSON float arrays (not images) in the database
- Only `base.group_system` can read descriptors via ORM
- The `/face_login/verify` endpoint is `auth='none'` by design (it IS the login endpoint)
- HTTPS is strongly recommended in production (required for camera access in most browsers)
- Consider adding rate limiting at the nginx/proxy level on `/face_login/verify`

---

## Troubleshooting

| Problem | Solution |
|---|---|
| Camera not opening | Ensure HTTPS or localhost; check browser permissions |
| Models 404 error | Download model files to `static/src/models/` (see step 2) |
| Face not recognized | Improve lighting; re-register face; lower threshold to 0.50 |
| "Invalid descriptor" error | face-api.js failed to detect face — check model files |
| Login redirects back to login | Check Odoo server logs for session errors |
