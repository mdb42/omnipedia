import { Simulation } from "../simulations/simulation.js";
import { Creature } from "./creature.js";
import { Food } from "./food.js";

class ArtificialLife extends Simulation {
  constructor(canvas) {
    super(canvas);
    this.creatures = [];
    this.foodItems = [];

    for (let i = 0; i < 10; i++) {
      this.creatures.push(new Creature(canvas, Math.random() * canvas.width, Math.random() * canvas.height));
    }

    for (let i = 0; i < 20; i++) {
      this.foodItems.push(new Food(canvas, Math.random() * canvas.width, Math.random() * canvas.height));
    }

    this.framesPerSecond = 30;
    this.time = 0;
    this.deltaTime = 0;
    this.elapsedTime = 0;
    this.foodReplenishTimer = 0;
  }

  replenishFood() {
    const foodX = Math.random() * this.canvas.width;
    const foodY = Math.random() * this.canvas.height;
    this.foodItems.push(new Food(this.canvas, foodX, foodY));
  }

  update() {
    const now = Date.now();
    this.deltaTime = now - this.time;
    this.time = now;
    this.elapsedTime += this.deltaTime;
    this.foodReplenishTimer += this.deltaTime;

    if (this.elapsedTime > 1000 / this.framesPerSecond) {
      this.creatures.forEach((creature, index) => {
        const updateResult = creature.update(this.foodItems);
        if (updateResult.isDead) {
          // Turn dead creature into food
          this.foodItems.push(new Food(this.canvas, creature.x, creature.y));
          this.creatures.splice(index, 1);
        }
      });

      // Check for reproduction
      const newCreatures = [];
      this.creatures.forEach(creature => {
        const newCreature = creature.reproduce();
        if (newCreature) newCreatures.push(newCreature);
      });
      this.creatures.push(...newCreatures);

      // Replenish food at intervals
      if (this.foodReplenishTimer > 2000) { // Replenish food every 2 seconds
        this.replenishFood();
        this.foodReplenishTimer = 0;
      }

      this.elapsedTime = 0;
    }
  }

  render() {
    const context = this.canvas.getContext('2d');
    context.clearRect(0, 0, this.canvas.width, this.canvas.height);
    this.foodItems.forEach(food => food.render(context));
    this.creatures.forEach(creature => creature.render(context));
  }

  start() {
    const animate = () => {
      this.update();
      this.render();
      requestAnimationFrame(animate);
    };
    requestAnimationFrame(animate);
  }
}

export { ArtificialLife };
