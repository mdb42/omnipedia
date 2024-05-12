import { throttle } from "../utils.js";
export class TouchHandler {
    constructor(canvas) {
        this.canvas = canvas;
        this.context = canvas.getContext("2d");
        this.touches = {};

        // Binding the instance methods to ensure the correct `this` context in event handlers
        this.onTouchStart = this.onTouchStart.bind(this);
        this.onTouchEnd = this.onTouchEnd.bind(this);
        this.onTouchCancel = this.onTouchCancel.bind(this);
        this.onTouchMove = throttle(this.onTouchMove.bind(this), 30);

        // Attaching event listeners to the context
        this.canvas.addEventListener("touchstart", this.onTouchStart);
        this.canvas.addEventListener("touchend", this.onTouchEnd);
        this.canvas.addEventListener("touchmove", this.onTouchMove);
        this.canvas.addEventListener("touchcancel", this.onTouchCancel);
    }

    onTouchStart(event) {
        event.preventDefault();
        for (let i = 0; i < event.changedTouches.length; i++) {
            const touch = event.changedTouches[i];
            this.touches[touch.identifier] = { x: touch.clientX, y: touch.clientY };
        }
        this.emitEvent('touchStart', this.touches);
    }

    onTouchEnd(event) {
        event.preventDefault();
        for (let i = 0; i < event.changedTouches.length; i++) {
            const touch = event.changedTouches[i];
            delete this.touches[touch.identifier];
        }
        this.emitEvent('touchEnd', this.touches);
    }

    onTouchMove(event) {
        event.preventDefault();
        for (let i = 0; i < event.changedTouches.length; i++) {
            const touch = event.changedTouches[i];
            this.touches[touch.identifier] = { x: touch.clientX, y: touch.clientY };
        }
        this.emitEvent('touchMove', this.touches);
    }

    onTouchCancel(event) {
        event.preventDefault();
        for (let i = 0; i < event.changedTouches.length; i++) {
            const touch = event.changedTouches[i];
            delete this.touches[touch.identifier];
        }
        this.emitEvent('touchCancel', this.touches);
    }

    emitEvent(type, detail) {
        // Dispatches a custom event with the specified detail object
        const event = new CustomEvent(type, { detail });
        this.canvas.dispatchEvent(event);
    }

    getTouches() {
        return this.touches;
    }

    clear() {
        this.touches = {};
    }

    dispose() {
        this.context.removeEventListener("touchstart", this.onTouchStart);
        this.context.removeEventListener("touchend", this.onTouchEnd);
        this.context.removeEventListener("touchmove", this.onTouchMove);
        this.context.removeEventListener("touchcancel", this.onTouchCancel);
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
        return JSON.stringify(this.touches);
    }
}
