import { BaseAgent } from "../simulations/simulation.js";

export class Creature extends BaseAgent {
  constructor(canvas, x, y) {
    super(canvas, x, y, 20, 20);
    this.canvas = canvas;
    this.context = canvas.getContext("2d");
    this.energy = 100;
    this.lifespan = 1000; // Set a lifespan for the creatures
    this.size = 20;
    this.target = null;
    this.moveRandomly();
  }

  moveRandomly() {
    this.velocity.x = (Math.random() - 0.5) * this.maxSpeed;
    this.velocity.y = (Math.random() - 0.5) * this.maxSpeed;
  }

  seekFood(foodItems) {
    if (foodItems.length > 0) {
      let closestFood = null;
      let closestDistance = Infinity;
      for (let food of foodItems) {
        const distance = Math.hypot(food.x - this.x, food.y - this.y);
        if (distance < closestDistance) {
          closestDistance = distance;
          closestFood = food;
        }
      }
      if (closestFood) {
        this.target = closestFood;
        const distance = Math.hypot(closestFood.x - this.x, closestFood.y - this.y);
        if (distance > this.size / 2) {
          this.velocity.x = (closestFood.x - this.x) / distance * this.maxSpeed;
          this.velocity.y = (closestFood.y - this.y) / distance * this.maxSpeed;
        } else {
          // Stop moving when close to the food
          this.velocity.x = 0;
          this.velocity.y = 0;
          this.energy += 20; // Gain energy when reaching food
          this.target = null; // Reset target
          return closestFood; // Indicate food consumed
        }
      }
    } else {
      this.moveRandomly(); // Fallback behavior
    }
    return null;
  }

  reproduce() {
    if (this.energy > 150) {
      this.energy -= 50;
      return new Creature(this.canvas, this.x, this.y);
    }
    return null;
  }

  update(foodItems) {
    const consumedFood = this.seekFood(foodItems);
    if (consumedFood) {
      const index = foodItems.indexOf(consumedFood);
      if (index > -1) {
        foodItems.splice(index, 1);
      }
    }

    this.energy -= 0.1;
    this.lifespan -= 1;

    // Check if the creature should die
    if (this.energy <= 0 || this.lifespan <= 0) {
      this.visible = false; // Hide the creature
      return { isDead: true, x: this.x, y: this.y };
    }

    // Update position
    this.x += this.velocity.x;
    this.y += this.velocity.y;

    // Keep the creature within the canvas bounds
    if (this.x < 0) {
      this.x = 0;
      this.moveRandomly();
    }
    if (this.x > this.canvas.width) {
      this.x = this.canvas.width;
      this.moveRandomly();
    }
    if (this.y < 0) {
      this.y = 0;
      this.moveRandomly();
    }
    if (this.y > this.canvas.height) {
      this.y = this.canvas.height;
      this.moveRandomly();
    }

    return { isDead: false };
  }

  render(context) {
    if (this.visible) {
      context.fillStyle = "green";
      context.beginPath();
      context.arc(this.x, this.y, this.size / 2, 0, Math.PI * 2);
      context.fill();
    }
  }
}
