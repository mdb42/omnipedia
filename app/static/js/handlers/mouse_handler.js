import { throttle } from "../utils.js";

export class MouseHandler {
    constructor(canvas) {
        this.canvas = canvas;

        // Mouse state variables
        this.mousePos = { x: 0, y: 0 };
        this.mouseButtons = [false, false, false]; // Supports left, middle, right buttons

        // Bind methods to ensure the correct context when called
        this.onMouseDown = this.onMouseDown.bind(this);
        this.onMouseUp = this.onMouseUp.bind(this);
        this.onMouseMove = throttle(this.onMouseMove.bind(this), 30);
        this.onMouseWheel = this.onMouseWheel.bind(this);

        // Attach event listeners to the canvas
        this.canvas.addEventListener("mousedown", this.onMouseDown);
        this.canvas.addEventListener("mouseup", this.onMouseUp);
        this.canvas.addEventListener("mousemove", this.onMouseMove);
        this.canvas.addEventListener("wheel", this.onMouseWheel);
    }

    onMouseDown(event) {
        this.mouseButtons[event.button] = true;
        this.updateMousePosition(event);
        this.emitEvent('mouseDown', { button: event.button, position: this.mousePos });
    }

    onMouseUp(event) {
        this.mouseButtons[event.button] = false;
        this.updateMousePosition(event);
        this.emitEvent('mouseUp', { button: event.button, position: this.mousePos });
    }

    onMouseMove(event) {
        this.updateMousePosition(event);
        this.emitEvent('mouseMove', { position: this.mousePos });
    }

    onMouseWheel(event) {
        this.emitEvent('mouseWheel', { delta: event.deltaY });
    }

    updateMousePosition(event) {
        const rect = this.canvas.getBoundingClientRect();
        this.mousePos.x = event.clientX - rect.left;
        this.mousePos.y = event.clientY - rect.top;
    }

    emitEvent(type, detail) {
        // Dispatches a custom event with the specified detail object
        const event = new CustomEvent(type, { detail });
        this.canvas.dispatchEvent(event);
    }

    clearMousePos() {
        this.mousePos = { x: 0, y: 0 };
    }
    clearMouseButtons() {
        this.mouseButtons = [false, false, false];
    }

    clearMouseWheelDelta() {
        this.mouseWheelDelta = 0;
    }

    clear() {
        this.clearMousePos();
        this.clearMouseButtons();
        this.clearMouseWheelDelta();
    }

    dispose() {
        // Remove all event listeners to clean up
        this.canvas.removeEventListener("mousedown", this.onMouseDown);
        this.canvas.removeEventListener("mouseup", this.onMouseUp);
        this.canvas.removeEventListener("mousemove", this.onMouseMove);
        this.canvas.removeEventListener("wheel", this.onMouseWheel);
    }

    toString() {
        return JSON.stringify({
            mousePos: this.mousePos,
            mouseDelta: this.mouseDelta,
            mouseButtons: this.mouseButtons,
            mouseWheel: this.mouseWheel,
            mouseWheelDelta: this.mouseWheelDelta
        });
    }

}
