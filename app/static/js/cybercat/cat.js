import { SpriteSheet } from "../graphics/sprites.js";
import { BaseAgent } from "../simulations/simulation.js";

export class Cat extends BaseAgent {
  constructor(canvas, x, y) {
    super(x, y, 300, 300);
    this.canvas = canvas;
    this.context = canvas.getContext("2d");
    this.x = x;
    this.y = y;
    this.speed = 6;
    this.size = 150;
    this.happiness = 100;
    this.energy = 100;

    this.spriteSheetImage = null; // We'll set this later
    this.animationCycles = {
      walkSouth: { start: 0, end: 3, type: "loop" },
      walkEast: { start: 4, end: 7, type: "loop" },
      walkNorth: { start: 8, end: 11, type: "loop" },
      walkWest: { start: 12, end: 15, type: "loop" },
      sitting: { start: 16, end: 19, type: "single" },
      scratching: { start: 20, end: 23, type: "loop" },
      sleeping: { start: 24, end: 29, type: "single" },
      eating: { start: 30, end: 31, type: "loop" }
    };
    this.spriteSheet = null; // We'll initialize this later
    this.currentFrame = 0;
    this.animation = "walkSouth";
    this.behaviors = ["walk", "sit", "scratch", "sleep", "eat"];
    this.currentBehavior = "sit";
  }

  setSprite(spriteImage) {
    this.spriteSheetImage = spriteImage;
    this.spriteSheet = new SpriteSheet(this.spriteSheetImage, 4, 8, this.animationCycles);
  }

  render() {
    if (this.spriteSheetImage) {
      this.context.drawImage(
        this.spriteSheetImage,
        this.spriteSheet.animationFrames[this.currentFrame].x,
        this.spriteSheet.animationFrames[this.currentFrame].y,
        this.spriteSheet.spriteWidth,
        this.spriteSheet.spriteHeight,
        this.x - this.size / 2,
        this.y - this.size / 2,
        this.size,
        this.size
      );
    } else {
      // Draw a placeholder rectangle if the sprite is not loaded
      this.context.fillStyle = 'red';
      this.context.fillRect(this.x - this.size / 2, this.y - this.size / 2, this.size, this.size);
    }
  }

  move(direction) {
    switch (direction) {
      case "left":
        this.animation = "walkWest";
        this.x -= this.speed;
        break;
      case "right":
        this.animation = "walkEast";
        this.x += this.speed;
        break;
      case "up":
        this.animation = "walkNorth";
        this.y -= this.speed;
        break;
      case "down":
        this.animation = "walkSouth";
        this.y += this.speed;
        break;
    }
    this.render();
  }

  sit() {
    this.animation = "sitting";
  }

  scratch() {
    this.animation = "scratching";
  }

  sleep() {
    this.animation = "sleeping";
  }

  eat() {
    this.animation = "eating";
  }

  meow() {
    console.log("Meow!");
  }

  update() {
    const animationCycle = this.spriteSheet.animationCycles[this.animation];
    if (this.currentFrame < animationCycle.start || this.currentFrame > animationCycle.end) {
      this.currentFrame = animationCycle.start;
    } else {
      this.currentFrame += 1;
    }
    if (this.currentFrame > animationCycle.end) {
      if (animationCycle.type === "single") {
        this.currentFrame = animationCycle.end;
      } else {
        this.currentFrame = animationCycle.start;
      }
    }
  }
}
