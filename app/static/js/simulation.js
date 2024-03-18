// Let's make also so that the rectangle has the text "Under Construction" in it.
// We'll use the fillText() method to draw text on the canvas.


// Get the canvas element and context
const canvas = document.getElementById('simulationCanvas');
const ctx = canvas.getContext('2d');

// Set canvas to full browser window size
canvas.width = window.innerWidth;
canvas.height = window.innerHeight;

// Rectangle properties
const rect = {
  x: 50, // starting x position
  vx: 5, // velocity in x direction
  y: 50, // starting y position
  vy: 2, // velocity in y direction
  width: 210, // rectangle width
  height: 50, // rectangle height
  color: 'orange' // color
};

// Assuming you have a canvas element and context (ctx)
function animate() {
    // Update the state of your world for the new frame
    update();

    // Clear the canvas
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Draw the new frame
    draw();

    // Request the next frame
    requestAnimationFrame(animate);
}

function update() {
    // Update the properties of your elements (position, color, etc.)
    // This is where you'll move objects, check for collisions, etc.
    if (rect.x + rect.width > canvas.width) {
      rect.x = canvas.width - rect.width;
      rect.vx = -rect.vx;
    }
    if (rect.x < 0) {
      rect.x = 0;
        rect.vx = -rect.vx;
    }
    if (rect.y + rect.height > canvas.height) {
      rect.y = canvas.height - rect.height;
      rect.vy = -rect.vy;
    }
    if (rect.y < 0) {
      rect.y = 0;
      rect.vy = -rect.vy;
    }
    rect.x += rect.vx;
    rect.y += rect.vy;

}

// Draw the rectangle
function draw() {
    // Clear the canvas
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    
    // Set the fill color
    ctx.fillStyle = rect.color;
    
    // Draw the rectangle
    ctx.fillRect(rect.x, rect.y, rect.width, rect.height);

    // Set the text style to have a font size of 24px
    ctx.font = '24px serif';

    // Set the fill color to black
    ctx.fillStyle = 'black';

    // Draw the text in the middle of the rectangle
    ctx.fillText('Under Construction', rect.x + 10, rect.y + 30);
}


// Let's do user interaction next!
// Add a click listener to the canvas
canvas.addEventListener('click', function(event) {
    // Get the mouse position
    const mousePosition = getMousePosition(canvas, event);
    
    // Check if the mouse position is inside the rectangle
    if (isInside(mousePosition, rect)) {
        // If it is, change the rectangle's velocity
        rect.vx = -rect.vx;
        rect.vy = -rect.vy;
    }
}, false);

// Get the mouse position
function getMousePosition(canvas, event) {
    // Get the size of the canvas bounding box
    const rect = canvas.getBoundingClientRect();
    
    // Return the mouse position
    return {
        x: event.clientX - rect.left,
        y: event.clientY - rect.top
    };
}

// Check if a point is inside a rectangle
function isInside(pos, rect){
    return pos.x > rect.x && pos.x < rect.x+rect.width && pos.y < rect.y+rect.height && pos.y > rect.y
}

// Add a resize listener to the canvas
window.addEventListener('resize', resizeCanvas, false);

// Resize the canvas
function resizeCanvas() {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
    
    // Redraw everything after resizing the window
    draw();
}

// Draw the initial rectangle
draw();

// Start the animation
requestAnimationFrame(animate);






