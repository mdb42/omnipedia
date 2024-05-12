// This file contains JavaScript code for classes managing animated sprite sheets

export class SpriteSheet {
  constructor(image, columns, rows, animationCycles) {    
    this.columns = columns;
    this.rows = rows;
    this.spriteWidth = image.width / columns;
    this.spriteHeight = image.height / rows;
    this.animationFrames = [];
    for (let j = 0; j < rows; j++) {
      for (let i = 0; i < columns; i++) {
        this.animationFrames.push({
          x: i * this.spriteWidth,
          y: j * this.spriteHeight,
        });
      }
    }
    this.animationCycles = animationCycles;  
  }
}

export class Sprite {
  constructor(x, y, spriteSheet) {
    this.x = x;
    this.y = y;
    this.spriteSheet = spriteSheet;
    this.currentFrame = 0;
    this.animation = "idle";
  }

  draw(ctx) {
    ctx.drawImage(
      this.spriteSheet.image,
      this.spriteSheet.animationFrames[this.currentFrame].x,
      this.spriteSheet.animationFrames[this.currentFrame].y,
      this.spriteSheet.spriteWidth,
      this.spriteSheet.spriteHeight,
      this.x - this.spriteSheet.spriteWidth / 2,
      this.y - this.spriteSheet.spriteHeight / 2,
      this.spriteSheet.spriteWidth,
      this.spriteSheet.spriteHeight
    );
  }

  animate(animation) {
    this.animation = animation;
    this.currentFrame = this.spriteSheet.animationCycles[animation].start;
  }

  update() {
    if (this.animation !== "idle") {
      this.currentFrame++;
      if (this.currentFrame > this.spriteSheet.animationCycles[this.animation].end) {
        if (this.spriteSheet.animationCycles[this.animation].type === "loop") {
          this.currentFrame = this.spriteSheet.animationCycles[this.animation].start;
        } else {
          this.animation = "idle";
          this.currentFrame = 0;
        }
      }
    }
  }
}
