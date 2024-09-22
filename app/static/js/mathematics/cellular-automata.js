class CellularAutomata {
    constructor(canvas) {
      this.canvas = canvas;
      this.ctx = canvas.getContext("2d");
  
      this.paused = true;
      this.cellSize = 10;
  
      // Use the already set canvas dimensions
      this.canvasWidth = canvas.width;
      this.canvasHeight = canvas.height;
  
      // Set up the grid (make it larger than the view)
      this.gridWidth = 300;
      this.gridHeight = 300;
      this.grid = new Grid(this.gridWidth, this.gridHeight);
  
      // Set up the camera
      this.camera = {
        x: Math.floor(
          this.gridWidth / 2 - this.canvasWidth / (2 * this.cellSize)
        ),
        y: Math.floor(
          this.gridHeight / 2 - this.canvasHeight / (2 * this.cellSize)
        ),
        width: Math.floor(this.canvasWidth / this.cellSize),
        height: Math.floor(this.canvasHeight / this.cellSize),
      };
  
      // Initialize turmite at the center of the grid
      this.turmite = new Turmite(
        Math.floor(this.gridWidth / 2),
        Math.floor(this.gridHeight / 2)
      );
  
      // Set to store currently pressed keys
      this.keysPressed = new Set();
  
      // Bind event handlers to maintain the correct 'this' context
      this.handleKeyDown = this.handleKeyDown.bind(this);
      this.handleKeyUp = this.handleKeyUp.bind(this);
  
      // Add event listeners for keydown and keyup events
      document.addEventListener("keydown", this.handleKeyDown);
      document.addEventListener("keyup", this.handleKeyUp);
  
      // Initialize variables to track dragging state
      this.isDragging = false;
      this.lastMousePosition = { x: 0, y: 0 };
  
      // Bind event handlers to maintain the correct 'this' context
      this.handleMouseDown = this.handleMouseDown.bind(this);
      this.handleMouseMove = this.handleMouseMove.bind(this);
      this.handleMouseUp = this.handleMouseUp.bind(this);
  
      // Add event listeners for mouse events
      this.canvas.addEventListener("mousedown", this.handleMouseDown);
      this.canvas.addEventListener("mousemove", this.handleMouseMove);
      document.addEventListener("mouseup", this.handleMouseUp);
  
      // Bind the zoom handler
      this.handleWheel = this.handleWheel.bind(this);
  
      // Add event listener for mouse wheel
      this.canvas.addEventListener("wheel", this.handleWheel);
  
      console.log("CellularAutomata initialized");
    }
  
    // Event Handlers
    handleKeyDown(event) {
      // Prevent default actions for certain keys
      if (
        [
          "ArrowUp",
          "ArrowDown",
          "ArrowLeft",
          "ArrowRight",
          "Space",
          "Minus",
          "Equal",
          "NumpadSubtract",
          "NumpadAdd",
        ].includes(event.code)
      ) {
        event.preventDefault();
      }
  
      if (!this.keysPressed.has(event.code)) {
        this.keysPressed.add(event.code);
  
        // Toggle play/pause when spacebar is pressed
        if (event.code === "Space") {
          this.togglePaused();
        }
  
        // Handle zoom in/out with '+' and '-' keys
        const zoomFactor = 1.1;
        if (event.code === "Equal" || event.code === "NumpadAdd") {
          // Zoom in centered on the center of the viewport
          const centerX = this.camera.x + this.camera.width / 2;
          const centerY = this.camera.y + this.camera.height / 2;
          this.zoomIn(centerX, centerY, zoomFactor);
        }
        if (event.code === "Minus" || event.code === "NumpadSubtract") {
          // Zoom out centered on the center of the viewport
          const centerX = this.camera.x + this.camera.width / 2;
          const centerY = this.camera.y + this.camera.height / 2;
          this.zoomOut(centerX, centerY, zoomFactor);
        }
      }
    }
  
    handleKeyUp(event) {
      // Remove the key from the set when it's released
      this.keysPressed.delete(event.code);
    }
  
    handleMouseDown(event) {
      this.isDragging = true;
      this.lastMousePosition = { x: event.clientX, y: event.clientY };
  
      // Prevent default behavior to avoid text selection
      event.preventDefault();
    }
  
    handleMouseMove(event) {
      if (this.isDragging) {
        const deltaX = event.clientX - this.lastMousePosition.x;
        const deltaY = event.clientY - this.lastMousePosition.y;
  
        // Convert deltaX and deltaY from pixels to grid units
        const cameraDeltaX = -deltaX / this.cellSize;
        const cameraDeltaY = -deltaY / this.cellSize;
  
        this.moveCamera(cameraDeltaX, cameraDeltaY);
  
        this.lastMousePosition = { x: event.clientX, y: event.clientY };
  
        // Prevent default behavior
        event.preventDefault();
      }
    }
  
    handleMouseUp(event) {
      this.isDragging = false;
    }
  
    handleWheel(event) {
      // Prevent default scrolling
      event.preventDefault();
  
      // Determine the zoom direction
      const delta = event.deltaY > 0 ? -1 : 1;
  
      // Set zoom factor
      const zoomFactor = 1.1;
  
      // Get mouse position relative to the canvas
      const rect = this.canvas.getBoundingClientRect();
      const mouseX = event.clientX - rect.left;
      const mouseY = event.clientY - rect.top;
  
      // Convert mouse position to grid coordinates
      const gridX = this.camera.x + mouseX / this.cellSize;
      const gridY = this.camera.y + mouseY / this.cellSize;
  
      // Apply zoom
      if (delta > 0) {
        this.zoomIn(gridX, gridY, zoomFactor);
      } else {
        this.zoomOut(gridX, gridY, zoomFactor);
      }
    }
  
    // Zoom Methods
    zoomIn(centerX, centerY, factor) {
      const newCellSize = this.cellSize * factor;
      if (newCellSize > 50) return; // Maximum zoom in
      this.cellSize = newCellSize;
      this.updateCameraDimensions();
  
      // Adjust camera position to keep the zoom centered
      this.camera.x = centerX - (centerX - this.camera.x) / factor;
      this.camera.y = centerY - (centerY - this.camera.y) / factor;
  
      // Ensure camera position is within bounds
      this.camera.x = Math.max(0, Math.min(this.camera.x, this.gridWidth - this.camera.width));
      this.camera.y = Math.max(0, Math.min(this.camera.y, this.gridHeight - this.camera.height));
    }
  
    zoomOut(centerX, centerY, factor) {
      const newCellSize = this.cellSize / factor;
      if (newCellSize < 1) return; // Maximum zoom out
      this.cellSize = newCellSize;
      this.updateCameraDimensions();
  
      // Adjust camera position to keep the zoom centered
      this.camera.x = centerX - (centerX - this.camera.x) * factor;
      this.camera.y = centerY - (centerY - this.camera.y) * factor;
  
      // Ensure camera position is within bounds
      this.camera.x = Math.max(0, Math.min(this.camera.x, this.gridWidth - this.camera.width));
      this.camera.y = Math.max(0, Math.min(this.camera.y, this.gridHeight - this.camera.height));
    }
  
    updateCameraDimensions() {
      this.camera.width = Math.min(this.gridWidth, this.canvasWidth / this.cellSize);
      this.camera.height = Math.min(this.gridHeight, this.canvasHeight / this.cellSize);
  
      // Ensure camera position is within bounds
      this.camera.x = Math.max(0, Math.min(this.camera.x, this.gridWidth - this.camera.width));
      this.camera.y = Math.max(0, Math.min(this.camera.y, this.gridHeight - this.camera.height));
    }
  
    // Camera Movement
    handleCameraMovement() {
      const cameraSpeed = 5; // Adjust the speed as needed
  
      if (this.keysPressed.has("ArrowUp")) {
        this.moveCamera(0, -cameraSpeed);
      }
      if (this.keysPressed.has("ArrowDown")) {
        this.moveCamera(0, cameraSpeed);
      }
      if (this.keysPressed.has("ArrowLeft")) {
        this.moveCamera(-cameraSpeed, 0);
      }
      if (this.keysPressed.has("ArrowRight")) {
        this.moveCamera(cameraSpeed, 0);
      }
    }
  
    moveCamera(dx, dy) {
      this.camera.x = Math.max(
        0,
        Math.min(this.camera.x + dx, this.gridWidth - this.camera.width)
      );
      this.camera.y = Math.max(
        0,
        Math.min(this.camera.y + dy, this.gridHeight - this.camera.height)
      );
    }
  
    // Lifecycle Methods
    resize(width, height) {
      this.canvasWidth = width;
      this.canvasHeight = height;
      this.canvas.width = width;
      this.canvas.height = height;
  
      this.updateCameraDimensions();
    }
  
    reset() {
      this.paused = true;
      this.grid = new Grid(this.gridWidth, this.gridHeight);
      this.turmite = new Turmite(
        Math.floor(this.gridWidth / 2),
        Math.floor(this.gridHeight / 2)
      );
      this.camera.x = Math.floor(this.gridWidth / 2 - this.camera.width / 2);
      this.camera.y = Math.floor(this.gridHeight / 2 - this.camera.height / 2);
    }
  
    start() {
      console.log("Starting simulation");
      const animate = () => {
        this.update();
        this.render();
        requestAnimationFrame(animate);
      };
      requestAnimationFrame(animate);
    }
  
    togglePaused() {
      this.paused = !this.paused;
    }
  
    destroy() {
      document.removeEventListener("keydown", this.handleKeyDown);
      document.removeEventListener("keyup", this.handleKeyUp);
      this.canvas.removeEventListener("mousedown", this.handleMouseDown);
      this.canvas.removeEventListener("mousemove", this.handleMouseMove);
      document.removeEventListener("mouseup", this.handleMouseUp);
      this.canvas.removeEventListener("wheel", this.handleWheel);
    }
  
    // Simulation Logic
    update() {
      // Handle camera movement regardless of paused state
      this.handleCameraMovement();
      if (this.paused) return;
  
      const x = this.turmite.x;
      const y = this.turmite.y;
      const currentState = this.grid.getCellState(x, y);
  
      // Define turning rules based on the current state
      if (currentState % 2 === 0) {
        this.turmite.turnRight();
      } else {
        this.turmite.turnLeft();
      }
  
      // Update the cell state (cycle through states)
      const nextState = (currentState + 1) % this.grid.numStates;
      this.grid.setCellState(x, y, nextState);
  
      // Move the ant forward
      this.turmite.moveForward();
  
      // Handle edge wrapping
      this.turmite.x = (this.turmite.x + this.gridWidth) % this.gridWidth;
      this.turmite.y = (this.turmite.y + this.gridHeight) % this.gridHeight;
    }
  
    // Rendering
    render() {
      if (this.camera.width <= 0 || this.camera.height <= 0 || this.cellSize < 0.5) {
        // Skip rendering if camera dimensions are invalid or cell size is too small
        return;
      }
      this.ctx.clearRect(0, 0, this.canvasWidth, this.canvasHeight);
  
      const cameraX = this.camera.x;
      const cameraY = this.camera.y;
  
      const startGridX = Math.floor(cameraX);
      const startGridY = Math.floor(cameraY);
  
      const offsetX = (cameraX - startGridX) * this.cellSize;
      const offsetY = (cameraY - startGridY) * this.cellSize;
  
      // Adjusted rendering loop
      const maxX = Math.ceil(this.camera.width) + 1;
      const maxY = Math.ceil(this.camera.height) + 1;
  
      for (let y = 0; y < maxY; y++) {
        for (let x = 0; x < maxX; x++) {
          const gridX = startGridX + x;
          const gridY = startGridY + y;
  
          // Check if the grid coordinates are within bounds
          if (gridX >= 0 && gridX < this.gridWidth && gridY >= 0 && gridY < this.gridHeight) {
            const state = this.grid.getCellState(gridX, gridY);
  
            const screenX = x * this.cellSize - offsetX;
            const screenY = y * this.cellSize - offsetY;
  
            this.ctx.fillStyle = this.grid.color_map[state];
            this.ctx.fillRect(screenX, screenY, this.cellSize, this.cellSize);
          }
        }
      }
  
      // Draw grid lines with offsets
      this.drawGridLines(offsetX, offsetY);
  
      // Draw the ant if it's within the visible area
      const antScreenX = (this.turmite.x - cameraX) * this.cellSize;
      const antScreenY = (this.turmite.y - cameraY) * this.cellSize;
  
      if (
        antScreenX + this.cellSize >= 0 &&
        antScreenX < this.canvasWidth &&
        antScreenY + this.cellSize >= 0 &&
        antScreenY < this.canvasHeight
      ) {
        this.ctx.fillStyle = "red";
        this.ctx.fillRect(antScreenX, antScreenY, this.cellSize, this.cellSize);
      }
  
      // Draw debug information
      this.drawDebugInfo();
    }
  
    drawGridLines(offsetX, offsetY) {
      this.ctx.strokeStyle = "rgba(200, 200, 200, 0.5)";
      this.ctx.lineWidth = 0.5;
  
      // Calculate the starting positions
      const startX = -offsetX;
      const startY = -offsetY;
  
      // Calculate the number of lines needed
      const numVerticalLines = Math.ceil(this.canvasWidth / this.cellSize) + 2;
      const numHorizontalLines = Math.ceil(this.canvasHeight / this.cellSize) + 2;
  
      // Draw vertical grid lines
      for (let i = 0; i <= numVerticalLines; i++) {
        const x = startX + i * this.cellSize;
        this.ctx.beginPath();
        this.ctx.moveTo(x, 0);
        this.ctx.lineTo(x, this.canvasHeight);
        this.ctx.stroke();
      }
  
      // Draw horizontal grid lines
      for (let i = 0; i <= numHorizontalLines; i++) {
        const y = startY + i * this.cellSize;
        this.ctx.beginPath();
        this.ctx.moveTo(0, y);
        this.ctx.lineTo(this.canvasWidth, y);
        this.ctx.stroke();
      }
    }
  
    drawDebugInfo() {
      this.ctx.fillStyle = "black";
      this.ctx.font = "12px Arial";
      this.ctx.fillText(`Grid: ${this.gridWidth}x${this.gridHeight}`, 10, 20);
      this.ctx.fillText(
        `Canvas: ${this.canvasWidth}x${this.canvasHeight}`,
        10,
        40
      );
      this.ctx.fillText(`Camera: (${this.camera.x.toFixed(2)}, ${this.camera.y.toFixed(2)})`, 10, 60);
      this.ctx.fillText(
        `Turmite: (${this.turmite.x}, ${this.turmite.y})`,
        10,
        80
      );
    }
  }
  

class Grid {
  constructor(width, height) {
    this.width = width;
    this.height = height;
    this.bordered = true;
    // Define colors for cell states
    this.color_map = {
      0: "white",
      1: "black",
      // Add more colors as needed
    };
    this.numStates = Object.keys(this.color_map).length;
    this.cells = new Array(this.width * this.height).fill(0);
  }

  getIndex(x, y) {
    // Wrap around the grid edges
    x = (x + this.width) % this.width;
    y = (y + this.height) % this.height;
    return y * this.width + x;
  }

  getCellState(x, y) {
    return this.cells[this.getIndex(x, y)];
  }

  setCellState(x, y, state) {
    this.cells[this.getIndex(x, y)] = state;
  }

  render(ctx, cellSize) {
    for (let y = 0; y < this.height; y++) {
      for (let x = 0; x < this.width; x++) {
        const state = this.getCellState(x, y);
        ctx.fillStyle = this.color_map[state];
        ctx.fillRect(x * cellSize, y * cellSize, cellSize, cellSize);
      }
    }
  }

  drawGridLines(ctx, cellSize) {
    ctx.strokeStyle = "rgba(200, 200, 200, 0.5)";
    ctx.lineWidth = 0.5;

    // Draw vertical lines
    for (let x = 0; x <= this.width; x++) {
      ctx.beginPath();
      ctx.moveTo(x * cellSize, 0);
      ctx.lineTo(x * cellSize, this.height * cellSize);
      ctx.stroke();
    }

    // Draw horizontal lines
    for (let y = 0; y <= this.height; y++) {
      ctx.beginPath();
      ctx.moveTo(0, y * cellSize);
      ctx.lineTo(this.width * cellSize, y * cellSize);
      ctx.stroke();
    }
  }
}

class Turmite {
  constructor(x, y, direction = 0) {
    this.x = x; // X-coordinate on the grid
    this.y = y; // Y-coordinate on the grid
    this.direction = direction; // 0: up, 1: right, 2: down, 3: left
  }

  turnRight() {
    this.direction = (this.direction + 1) % 4;
  }

  turnLeft() {
    this.direction = (this.direction + 3) % 4;
  }

  moveForward() {
    switch (this.direction) {
      case 0:
        this.y -= 1; // Move up
        break;
      case 1:
        this.x += 1; // Move right
        break;
      case 2:
        this.y += 1; // Move down
        break;
      case 3:
        this.x -= 1; // Move left
        break;
    }
  }
}

export { CellularAutomata };
