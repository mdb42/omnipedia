import { BaseSimulationObject } from "../simulations/simulation.js";

export class Food extends BaseSimulationObject {
  constructor(canvas, x, y) {
    super(canvas, x, y, 10, 10);
    this.canvas = canvas;
    this.context = canvas.getContext("2d");
  }

  render(context) {
    context.fillStyle = "red";
    context.fillRect(this.x - this.width / 2, this.y - this.height / 2, this.width, this.height);
  }
}
