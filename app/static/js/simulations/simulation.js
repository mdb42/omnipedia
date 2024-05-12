// Abstract base class for all simulation objects that require rendering on the canvas
export class BaseSimulationObject {
  // Common properties and methods for simulation objects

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
    this.visible = visible; // Show or hide the object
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
// Abstract class for dynamic simulation objects that require updates in addition to rendering
export class BaseDynamicObject extends BaseSimulationObject {
  // Common properties and methods for actors

  constructor(x, y, width, height) {
    super(x, y, width, height);
    this.velocity = { x: 0, y: 0 };
    this.acceleration = { x: 0, y: 0 };
    this.maxSpeed = 10;
    this.orientation = 0;
  }

  update() {
    // Update the actor's behavior and navigation logic
  }
}

// Abstract base class for the environment itself
export class BaseEnvironment extends BaseDynamicObject {
  // Common properties and methods for the environment
  constructor(canvas, x, y, width, height) {
    super(canvas, x, y, width, height);
    this.static_objects = [];
    this.dynamic_objects = [];
    this.conditions = {};
  }
}

// Abstract base class for agents operable with motivated controls from the user or AI
export class BaseAgent extends BaseDynamicObject {
  // Common properties and methods for agents

  constructor(x, y, width, height) {
    super(x, y, width, height);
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

  update() {
  }

  chooseAction(state) {
    // Choose an action based on the current policy
    // Initially, this could be random or follow a simple heuristic
    return Actions.MOVE_NORTH; // Simplified
  }

  learn(state, action, reward, nextState) {
    // Implement learning logic, e.g., Q-learning update
    // Q(s, a) = Q(s, a) + α [r + γ max Q(s', a') - Q(s, a)]
  }

  render(context) {
    super.render(context);
    // Render additional agent-specific details on the canvas using the provided context
  }
}

// Base states space for agents
// This could be a combination of the agent's position, internal states (like hunger or 
// energy levels), and visible environmental factors.
export class BaseState {
  // Base class for defining states of agents

  constructor(name) {
    this.name = name;
  }

  enter(agent) {
    // Logic to execute when entering the state
  }

  execute(agent) {
    // Logic to execute while in the state
  }

  exit(agent) {
    // Logic to execute when exiting the state
  }
}

// Base action space for agents
// Actions might include moving in different directions, interacting with objects, or
// changing internal states.
export class BaseAction {
  // Base class for defining actions of agents

  constructor(name) {
    this.name = name;
  }

  execute(agent) {
    // Logic to execute when performing the action
  }
}

// Base Transition Function for agents
// This function dictates how the agent transitions from one state to another. In a 
// simulation, this can be modeled probabilistically or deterministically based on 
// the rules you set.
export class BaseTransition {
  // Base class for defining transitions between states of agents

  constructor(targetState) {
    this.targetState = targetState;
  }

  isTriggered(agent) {
    // Logic to determine if the transition should be triggered
  }
}

// Base Reward Function for agents
// Define how rewards are assigned. In behavioral simulations, rewards might be given
// for achieving certain states, like finding food.
export class BaseReward {
  // Base class for defining rewards for agents

  calculate(agent) {
    // Logic to calculate the reward based on the agent's state and action
  }
}

export class Environment extends BaseEnvironment {
  constructor() {
      super();
      
      this.conditions = {
          lightLevel: 100,  // Example condition
          noiseLevel: 50    // Example condition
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
      // Placeholder for event notification logic
      console.log(`Environment event: ${eventType} adjusted to ${value}`);
  }
}

export class Simulation {
  constructor(canvas) {
      this.canvas = canvas;
      this.context = canvas.getContext("2d");
      this.environment = new Environment();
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
      this.environment.render(this.context);
      this.agents.forEach(agent => agent.render(this.context));
  }
}




