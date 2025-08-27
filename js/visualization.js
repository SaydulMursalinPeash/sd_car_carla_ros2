class LidarVisualization {
    constructor() {
        this.animManager = new AnimationManager();
        this.canvasManager = new CanvasManager('lidarCanvas', 800, 400);
        this.renderer = new LidarRenderer(this.canvasManager);
        this.pointCloud = new PointCloudManager();
        
        this.setupAnimations();
    }

    setupAnimations() {
        this.animManager.addAnimation('scan', (deltaTime) => {
            this.updateScan(deltaTime);
            this.renderer.render();
        });
    }

    start() {
        this.animManager.start();
    }

    stop() {
        this.animManager.running = false;
    }

    updateScan(deltaTime) {
        // Update scan animation based on deltaTime
        // This ensures smooth animation regardless of frame rate
    }
}

try {
    const visualization = new LidarVisualization();
    visualization.start();
} catch (error) {
    console.error('Visualization failed to initialize:', error);
    // Show user-friendly error message
}

// Add to AnimationManager
this.frameTime = 0;
this.frameCount = 0;

// In animation loop
if (this.frameCount % 60 === 0) {
    console.log(`Average frame time: ${this.frameTime / 60}ms`);
    this.frameTime = 0;
}
this.frameTime += deltaTime;
this.frameCount++;