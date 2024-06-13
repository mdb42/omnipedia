import { MouseHandler } from "../handlers/mouse_handler.js";
import { KeyboardHandler } from "../handlers/keyboard_handler.js";
import { TouchHandler } from "../handlers/touch_handler.js";
import { Simulation } from "../simulations/simulation.js";
import { Cat } from "./cat.js";
import { Enclosure } from "./enclosure.js";
import { Food } from "./food.js";

function loadImage(src) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error(`Failed to load image: ${src}`));
    img.src = src;
  });
}

class CyberCat extends Simulation {
  constructor(canvas, spriteUrl) {
    super(canvas);
    this.spriteUrl = spriteUrl;
    this.sprites = {}; // Store loaded sprites
    this.cat = new Cat(canvas, 400, 300);
    this.test_cat = new Cat(canvas, 500, 300);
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
      '1': () => this.cat.sit(),
      '2': () => this.cat.scratch(),
      '3': () => this.cat.sleep(),
      '4': () => this.cat.eat()
    };

    this.keyboard = new KeyboardHandler(canvas, actions);
    this.mouse = new MouseHandler(canvas);
    this.touch = new TouchHandler(canvas);
  }

  async loadAssets() {
    try {
      const sprite1 = await loadImage(this.spriteUrl);
      const sprite2 = await loadImage(this.spriteUrl);
      // Store loaded sprites
      this.sprites = { sprite1, sprite2 };
      // Set sprites for the cats
      this.cat.setSprite(sprite1);
      this.test_cat.setSprite(sprite2);
    } catch (error) {
      console.error('Error loading assets:', error);
    }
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
    const context = this.canvas.getContext('2d');
    this.enclosure.render(context);
    this.food.render(context);
    this.cat.render(context);
    this.test_cat.render(context);
  }

  start() {
    const animate = () => {
      this.update();
      const context = this.canvas.getContext('2d');
      context.clearRect(0, 0, this.canvas.width, this.canvas.height);
      this.render();
      requestAnimationFrame(animate);
    };
    requestAnimationFrame(animate);
  }
}

function resizeCanvas() {
  const canvas = document.getElementById("simulationCanvas");
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;
  const cyberCat = new CyberCat(canvas);
  cyberCat.render();
}

window.addEventListener("resize", resizeCanvas, false);

export { CyberCat };
