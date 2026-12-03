/**
 * VoteX – Webcam Utility Class
 * Handles webcam access, streaming, and frame capture
 */

class VoteXWebcam {
    /**
     * @param {string} videoId   - ID of the <video> element
     * @param {string} canvasId  - ID of the <canvas> element
     */
    constructor(videoId, canvasId) {
        this.video  = document.getElementById(videoId);
        this.canvas = document.getElementById(canvasId);
        this.stream = null;
        this.active = false;
    }

    /**
     * Start the webcam stream.
     * @returns {Promise<boolean>} - true if started successfully
     */
    async start() {
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            console.error('getUserMedia not supported in this browser');
            return false;
        }

        try {
            this.stream = await navigator.mediaDevices.getUserMedia({
                video: {
                    width:  { ideal: 640 },
                    height: { ideal: 480 },
                    facingMode: 'user'  // Front-facing camera
                },
                audio: false
            });

            this.video.srcObject = this.stream;
            await this.video.play();
            this.active = true;
            return true;

        } catch (err) {
            console.error('Webcam error:', err);
            return false;
        }
    }

    /**
     * Stop the webcam stream and release the camera.
     */
    stop() {
        if (this.stream) {
            this.stream.getTracks().forEach(track => track.stop());
            this.stream = null;
        }
        if (this.video) {
            this.video.srcObject = null;
        }
        this.active = false;
    }

    /**
     * Capture the current video frame as a base64 JPEG string.
     * @param {number} quality - JPEG quality 0–1 (default 0.85)
     * @returns {string|null}  - base64 data URI or null on failure
     */
    capture(quality = 0.85) {
        if (!this.active || !this.video || !this.canvas) {
            return null;
        }

        const ctx = this.canvas.getContext('2d');
        this.canvas.width  = this.video.videoWidth  || 640;
        this.canvas.height = this.video.videoHeight || 480;

        // Mirror the image horizontally (natural selfie orientation)
        ctx.translate(this.canvas.width, 0);
        ctx.scale(-1, 1);
        ctx.drawImage(this.video, 0, 0, this.canvas.width, this.canvas.height);
        ctx.setTransform(1, 0, 0, 1, 0, 0);  // Reset transform

        return this.canvas.toDataURL('image/jpeg', quality);
    }

    /**
     * Check whether the webcam is currently streaming.
     * @returns {boolean}
     */
    isActive() {
        return this.active;
    }
}
