export class BaseSimulationObject {
  constructor(canvas, x, y, width, height) {
    this.objectId = null;
    this.canvas = canvas;
    this.x = x;
    this.y = y;
    this.width = width;
    this.height = height;
    this.visible = true;
    this.layer = 0;
    this.collision = false;
    this.collisions = [];
  }

  setId(id) {
    this.objectId = id;
  }

  setPosition(x, y) {
    this.x = x;
    this.y = y;
  }

  setSize(width, height) {
    this.width = width;
    this.height = height;
  }

  setVisibility(visible) {
    this.visible = visible;
  }

  show() {
    this.visible = true;
  }

  hide() {
    this.visible = false;
  }

  setLayer(layer) {
    this.layer = layer;
  }

  setCollision(collision) {
    this.collision = collision;
  }

  addCollisionObject(object) {
    this.collisions.push(object);
  }

  removeCollisionObject(object) {
    this.collisions = this.collisions.filter(obj => obj !== object);
  }

  render(context) {
    if (this.visible) {
      // Render the object on the canvas using the provided context
    }
  }
}

export class BaseDynamicObject extends BaseSimulationObject {
  constructor(canvas, x, y, width, height) {
    super(canvas, x, y, width, height);
    this.velocity = { x: 0, y: 0 };
    this.acceleration = { x: 0, y: 0 };
    this.maxSpeed = 2;
    this.orientation = 0;
  }

  update() {
    // Update the object's behavior and navigation logic
    this.x += this.velocity.x;
    this.y += this.velocity.y;
    // Add boundary checks
    if (this.x < 0) this.x = 0;
    if (this.x > this.canvas.width) this.x = this.canvas.width;
    if (this.y < 0) this.y = 0;
    if (this.y > this.canvas.height) this.y = this.canvas.height;
  }
}

export class BaseEnvironment extends BaseDynamicObject {
  constructor(canvas, x, y, width, height) {
    super(canvas, x, y, width, height);
    this.static_objects = [];
    this.dynamic_objects = [];
    this.conditions = {};
  }

  addStaticObject(object) {
    this.static_objects.push(object);
  }

  addDynamicObject(object) {
    this.dynamic_objects.push(object);
  }

  update() {
    this.dynamic_objects.forEach(object => object.update());
  }

  render(context) {
    this.static_objects.forEach(object => object.render(context));
    this.dynamic_objects.forEach(object => object.render(context));
  }
}

export class BaseAgent extends BaseDynamicObject {
  constructor(canvas, x, y, width, height) {
    super(canvas, x, y, width, height);
    this.aiEnabled = true;
    this.state = null;
    this.action = null;
    this.transition = null;
    this.reward = null;
  }

  enableAI() {
    this.aiEnabled = true;
  }

  disableAI() {
    this.aiEnabled = false;
  }

  update() {}

  chooseAction(state) {
    return Actions.MOVE_NORTH; // Simplified
  }

  learn(state, action, reward, nextState) {}
}

export class BaseState {
  constructor(name) {
    this.name = name;
  }

  enter(agent) {}

  execute(agent) {}

  exit(agent) {}
}

export class BaseAction {
  constructor(name) {
    this.name = name;
  }

  execute(agent) {}
}

export class BaseTransition {
  constructor(targetState) {
    this.targetState = targetState;
  }

  isTriggered(agent) {}
}

export class BaseReward {
  calculate(agent) {}
}

export class Environment extends BaseEnvironment {
  constructor(canvas, x, y, width, height) {
    super(canvas, x, y, width, height);

    this.conditions = {
      lightLevel: 100,
      noiseLevel: 50
    };
  }

  adjustLight(level) {
    this.conditions.lightLevel = level;
    this.notifyAgents('lightChange', level);
  }

  adjustNoise(level) {
    this.conditions.noiseLevel = level;
    this.notifyAgents('noiseChange', level);
  }

  notifyAgents(eventType, value) {
    console.log(`Environment event: ${eventType} adjusted to ${value}`);
  }
}

export class Simulation {
  constructor(canvas) {
    this.canvas = canvas;
    this.context = canvas.getContext("2d");
    this.environment = new Environment(canvas, 0, 0, canvas.width, canvas.height);
    this.agents = [];
  }

  addAgent(agent) {
    this.agents.push(agent);
  }

  update() {
    this.environment.update();
    this.agents.forEach(agent => agent.update());
  }

  render() {
    this.context.clearRect(0, 0, this.canvas.width, this.canvas.height);
    this.environment.render(this.context);
    this.agents.forEach(agent => agent.render(this.context));
  }
}
