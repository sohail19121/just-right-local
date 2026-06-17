/**
 * face_register.js
 * Handles face capture & registration from the backend user profile popup.
 * Loaded via web.assets_backend.
 */

(function () {
    'use strict';

    const MODELS_URL = '/face_recognition_login/static/src/models';
    let stream = null;
    let modelsLoaded = false;

    async function loadModels() {
        if (modelsLoaded) return;
        await Promise.all([
            faceapi.nets.tinyFaceDetector.loadFromUri(MODELS_URL),
            faceapi.nets.faceLandmark68TinyNet.loadFromUri(MODELS_URL),
            faceapi.nets.faceRecognitionNet.loadFromUri(MODELS_URL),
        ]);
        modelsLoaded = true;
    }

    function setRegStatus(msg, type = 'info') {
        const el = document.getElementById('reg_face_status');
        if (!el) return;
        el.textContent = msg;
        el.className = 'alert alert-' + (type === 'error' ? 'danger' : type === 'success' ? 'success' : 'info');
    }

    async function startRegCamera() {
        const video = document.getElementById('reg_face_video');
        if (!video) return;
        try {
            stream = await navigator.mediaDevices.getUserMedia({
                video: { width: 320, height: 240, facingMode: 'user' },
                audio: false,
            });
            video.srcObject = stream;
            const canvas = document.getElementById('reg_face_canvas');
            await new Promise(r => (video.onloadedmetadata = r));
            if (canvas) {
                canvas.width = video.videoWidth;
                canvas.height = video.videoHeight;
            }
        } catch (err) {
            setRegStatus('Camera access denied. Please allow camera.', 'error');
        }
    }

    window.faceRegisterCleanup = function () {
        if (stream) {
            stream.getTracks().forEach(t => t.stop());
            stream = null;
        }
    };

    async function captureAndSave() {
        const video = document.getElementById('reg_face_video');
        const btn = document.getElementById('btn_capture_face');
        if (!video || !stream) {
            setRegStatus('Camera not ready.', 'error');
            return;
        }

        btn.disabled = true;
        setRegStatus('Detecting face…');

        try {
            await loadModels();
        } catch (e) {
            setRegStatus('Failed to load face models.', 'error');
            btn.disabled = false;
            return;
        }

        const options = new faceapi.TinyFaceDetectorOptions({ inputSize: 224, scoreThreshold: 0.5 });
        const result = await faceapi
            .detectSingleFace(video, options)
            .withFaceLandmarks(true)
            .withFaceDescriptor();

        if (!result) {
            setRegStatus('No face detected. Please ensure good lighting and face the camera.', 'error');
            btn.disabled = false;
            return;
        }

        const descriptor = Array.from(result.descriptor);

        // Capture snapshot as base64 PNG
        const snap = document.createElement('canvas');
        snap.width = video.videoWidth;
        snap.height = video.videoHeight;
        snap.getContext('2d').drawImage(video, 0, 0);
        const imageB64 = snap.toDataURL('image/png').split(',')[1];

        setRegStatus('Saving face data…');

        try {
            const resp = await fetch('/face_login/register', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Requested-With': 'XMLHttpRequest',
                },
                body: JSON.stringify({
                    jsonrpc: '2.0',
                    method: 'call',
                    params: { descriptor, face_image: imageB64 },
                }),
            });
            const data = await resp.json();
            if (data.result && data.result.success) {
                setRegStatus('✓ Face registered successfully!', 'success');
                window.faceRegisterCleanup();
                // Close dialog after short delay and reload form
                setTimeout(() => {
                    const closeBtn = document.querySelector(
                        '.o_dialog .o_form_button_cancel, .modal .btn-close'
                    );
                    if (closeBtn) closeBtn.click();
                    // Reload the page to reflect new status
                    window.location.reload();
                }, 1500);
            } else {
                const err = (data.result && data.result.error) || 'Registration failed.';
                setRegStatus(err, 'error');
                btn.disabled = false;
            }
        } catch (err) {
            setRegStatus('Server error: ' + err.message, 'error');
            btn.disabled = false;
        }
    }

    // Poll for the popup DOM since it's rendered dynamically by Odoo
    function waitForRegDialog() {
        const observer = new MutationObserver(() => {
            const captureBtn = document.getElementById('btn_capture_face');
            const video = document.getElementById('reg_face_video');
            if (captureBtn && video && !captureBtn._faceInitialized) {
                captureBtn._faceInitialized = true;
                captureBtn.addEventListener('click', captureAndSave);

                // Load face-api.js if not already present
                if (typeof faceapi === 'undefined') {
                    const script = document.createElement('script');
                    script.src = 'https://cdn.jsdelivr.net/npm/face-api.js@0.22.2/dist/face-api.min.js';
                    script.onload = () => {
                        startRegCamera().then(() => setRegStatus('Camera ready. Click "Capture & Save".'));
                    };
                    document.head.appendChild(script);
                } else {
                    startRegCamera().then(() => setRegStatus('Camera ready. Click "Capture & Save".'));
                }
            }
        });
        observer.observe(document.body, { childList: true, subtree: true });
    }

    document.addEventListener('DOMContentLoaded', waitForRegDialog);
})();
