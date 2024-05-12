import { MouseHandler } from "../handlers/mouse_handler.js";
import { KeyboardHandler } from "../handlers/keyboard_handler.js";
import { TouchHandler } from "../handlers/touch_handler.js";
import { Simulation } from "../simulations/simulation.js";
import { Cat } from "./cat.js";
import { Enclosure } from "./enclosure.js";
import { Food } from "./food.js";


const canvas = document.getElementById("simulationCanvas");
const context = canvas.getContext("2d");
canvas.width = window.innerWidth;
canvas.height = window.innerHeight;
window.addEventListener("resize", resizeCanvas, false);

class CyberCat extends Simulation {
  constructor() {
    super(canvas);
    this.cat = new Cat(canvas, 400, 300);
    this.test_cat = new Cat(canvas, 500, 300)
    this.enclosure = new Enclosure(canvas, 300, 100);
    this.food = new Food(canvas, 200, 200);

    this.framesPerSecond = 4;
    this.time = 0;
    this.deltaTime = 0;
    this.elapsedTime = 0;

    const actions = {
      'ArrowUp': () => this.cat.move("up"),
      'ArrowDown': () => this.cat.move("down"),
      'ArrowLeft': () => this.cat.move("left"),
      'ArrowRight': () => this.cat.move("right"),
      'w': () => this.cat.move("up"),
      's': () => this.cat.move("down"),
      'a': () => this.cat.move("left"),
      'd': () => this.cat.move("right"),
      '1' : () => this.cat.sit(),
      '2' : () => this.cat.scratch(),
      '3' : () => this.cat.sleep(),
      '4' : () => this.cat.eat()
  };

    this.keyboard = new KeyboardHandler(canvas, actions);
    this.mouse = new MouseHandler(canvas);
    this.touch = new TouchHandler(canvas);
  }

  update() {
    const now = Date.now();
    this.deltaTime = now - this.time;
    this.time = now;
    this.elapsedTime += this.deltaTime;
    if (this.elapsedTime > 1000 / this.framesPerSecond) {
      this.cat.update();
      this.test_cat.update();
      this.elapsedTime = 0;
    }
  }  

  render() {
    this.enclosure.render();
    this.food.render();
    this.cat.render();
    this.test_cat.render();
  }
}

const cyberCat = new CyberCat();

// Resize the canvas
function resizeCanvas() {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
    cyberCat.render();
}

function animate() {
    cyberCat.update();
    context.clearRect(0, 0, canvas.width, canvas.height);
    cyberCat.render();
    requestAnimationFrame(animate);
}
requestAnimationFrame(animate);
