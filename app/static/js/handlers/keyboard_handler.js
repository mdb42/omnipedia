export class KeyboardHandler {
    constructor(canvas, actions) {
        this.canvas = canvas;
        this.context = canvas.getContext("2d");
        this.actions = actions;
        this.pressedKeys = new Set();

        this.onKeyDown = this.onKeyDown.bind(this);
        this.onKeyUp = this.onKeyUp.bind(this);

        this.canvas.setAttribute('tabindex', '0');
        this.canvas.focus();
        this.canvas.addEventListener("keydown", this.onKeyDown, false);
        this.canvas.addEventListener("keyup", this.onKeyUp, false);
    }

    onKeyDown(event) {
        if (this.actions[event.key]) {
            this.actions[event.key]();
        }
        if (!this.pressedKeys.has(event.key)) {
            this.pressedKeys.add(event.key);
        }
    }

    onKeyUp(event) {
        if (this.actions[event.key]) {
            this.actions[event.key]();
        }
        if (this.pressedKeys.has(event.key)) {
            this.pressedKeys.delete(event.key);
        }
    }

    clear() {
        this.pressedKeys.clear();
    }

    dispose() {
        this.canvas.removeEventListener("keydown", this.onKeyDown);
        this.canvas.removeEventListener("keyup", this.onKeyUp);
    }

    render(jsonData) {
        // Clear the canvas or a part of it where the text is going to be displayed
        this.context.clearRect(0, 0, this.canvas.width, 200);

        // Set text properties
        this.context.font = '16px Arial';
        this.context.fillStyle = 'black';
        this.context.textAlign = 'left';
        this.context.textBaseline = 'top';

        // Display the JSON data
        const textLines = jsonData.split('\n');
        let yOffset = 10; // Start a little below the top of the canvas
        textLines.forEach(line => {
            this.context.fillText(line, 10, yOffset); // Indent text slightly from the left edge
            yOffset += 20; // Move to the next line
        });
    }

    toString() {
        // Convert the Set of pressed keys to an array for stringification
        return JSON.stringify(Array.from(this.pressedKeys));
    }
}
