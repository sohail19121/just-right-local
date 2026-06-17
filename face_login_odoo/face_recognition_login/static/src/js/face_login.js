/**
 * face_login.js
 * Handles face recognition on the /web/login page.
 * Loaded via web.assets_frontend.
 *
 * Dependencies:
 *   - face-api.js  (injected via login_template.xml from CDN)
 */

(function () {
    'use strict';

    // ── Configuration ────────────────────────────────────────────────────────
    const MODELS_URL = '/face_recognition_login/static/src/models';
    const MATCH_THRESHOLD = 0.45;
    const SCAN_INTERVAL_MS = 1200;  // how often to auto-scan while panel is open

    // ── State ────────────────────────────────────────────────────────────────
    let stream = null;
    let scanTimer = null;
    let modelsLoaded = false;

    // ── DOM refs (resolved after DOMContentLoaded) ───────────────────────────
    let videoEl, canvasEl, statusEl, panelEl, toggleBtn, scanBtn, cancelBtn;

    // ── Helpers ──────────────────────────────────────────────────────────────

    function setStatus(msg, type = 'info') {
        if (!statusEl) return;
        statusEl.textContent = msg;
        statusEl.className = 'face-status-overlay face-status-' + type;
    }

    async function loadModels() {
        if (modelsLoaded) return;
        setStatus('Loading face models…');
        try {
            await Promise.all([
                faceapi.nets.tinyFaceDetector.loadFromUri(MODELS_URL),
                faceapi.nets.faceLandmark68TinyNet.loadFromUri(MODELS_URL),
                faceapi.nets.faceRecognitionNet.loadFromUri(MODELS_URL),
            ]);
            modelsLoaded = true;
            setStatus('Models ready. Look at the camera.');
        } catch (err) {
            console.error('[FaceLogin] Model load error:', err);
            setStatus('Failed to load models. Check network.', 'error');
        }
    }

    async function startCamera() {
        try {
            stream = await navigator.mediaDevices.getUserMedia({
                video: { width: 320, height: 240, facingMode: 'user' },
                audio: false,
            });
            videoEl.srcObject = stream;
            await new Promise(r => (videoEl.onloadedmetadata = r));
            canvasEl.width = videoEl.videoWidth;
            canvasEl.height = videoEl.videoHeight;
        } catch (err) {
            console.error('[FaceLogin] Camera error:', err);
            setStatus('Camera access denied. Please allow camera.', 'error');
        }
    }

    function stopCamera() {
        clearInterval(scanTimer);
        if (stream) {
            stream.getTracks().forEach(t => t.stop());
            stream = null;
        }
        if (videoEl) videoEl.srcObject = null;
    }

    async function getDescriptor() {
        const options = new faceapi.TinyFaceDetectorOptions({ inputSize: 224, scoreThreshold: 0.5 });
        const result = await faceapi
            .detectSingleFace(videoEl, options)
            .withFaceLandmarks(true)
            .withFaceDescriptor();
        return result ? Array.from(result.descriptor) : null;
    }

    async function doScan() {
        if (!modelsLoaded || !stream) return;
        setStatus('Scanning…');

        const descriptor = await getDescriptor();
        if (!descriptor) {
            setStatus('No face detected. Adjust lighting/position.', 'warn');
            return;
        }

        setStatus('Face detected. Verifying…');

        try {
            const resp = await fetch('/face_login/verify', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ jsonrpc: '2.0', method: 'call', params: { descriptor } }),
            });
            const data = await resp.json();
            const result = data.result;

            if (result && result.success) {
                setStatus('✓ Face recognized! Logging in…', 'success');
                stopCamera();
                clearInterval(scanTimer);
                setTimeout(() => {
                    window.location.href = result.redirect || '/odoo';
                }, 800);
            } else {
                const msg = (result && result.error) || 'Not recognized. Try again.';
                setStatus(msg, 'error');
            }
        } catch (err) {
            console.error('[FaceLogin] Verify error:', err);
            setStatus('Server error. Please try again.', 'error');
        }
    }

    // ── Initialization ───────────────────────────────────────────────────────

    async function openFacePanel() {
        panelEl.style.display = 'block';
        toggleBtn.style.display = 'none';
        await loadModels();
        await startCamera();
        if (modelsLoaded && stream) {
            setStatus('Ready — click "Scan Face" or wait for auto-scan.');
            // Auto-scan every SCAN_INTERVAL_MS
            scanTimer = setInterval(doScan, SCAN_INTERVAL_MS);
        }
    }

    function closeFacePanel() {
        stopCamera();
        panelEl.style.display = 'none';
        toggleBtn.style.display = '';
        setStatus('Initializing camera…');
    }

    document.addEventListener('DOMContentLoaded', () => {
        panelEl = document.getElementById('face_login_panel');
        videoEl = document.getElementById('face_video');
        canvasEl = document.getElementById('face_canvas');
        statusEl = document.getElementById('face_status_text');
        toggleBtn = document.getElementById('btn_toggle_face_login');
        scanBtn = document.getElementById('btn_face_scan');
        cancelBtn = document.getElementById('btn_face_cancel');

        if (!panelEl || !toggleBtn) return; // Not on login page

        toggleBtn.addEventListener('click', openFacePanel);
        cancelBtn.addEventListener('click', closeFacePanel);
        scanBtn.addEventListener('click', doScan);
    });
})();
